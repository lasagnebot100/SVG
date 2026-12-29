"""The finished sheet: picture, border, bleed and caption, as pixels in bands or as shapes for a PDF."""
from __future__ import annotations

import math

import numpy as np

from ..sketch.color import Color, Gradient
from ..sketch.core import IDENTITY, Item, Sketch, mat_mul
from ..sketch.flatten import _scale_of, flatten
from . import PrintJobError
from .color import brighten
from .layout import Layout
from .raster import FloatRenderer, print_items

EDGES = {"auto": "Automatisch", "weiter": "Zeichnung läuft weiter", "zoom": "Bild leicht vergrößern", "mirror": "Rand spiegeln"}
MAX_PIXELS = 1_200_000_000


def runs_over(items: list[Item], width: float, height: float, bleed: float) -> bool:
    """Can the picture simply go on beyond the edge? Not if a shape ends exactly there: a thin light line would remain."""
    near = min(width, height) * 0.002
    for it in items:
        if it.kind == "background":
            if isinstance(it.data.get("paint", it.style.fill), Gradient):
                continue
            continue
        if it.kind == "image":
            return False
        m = it.matrix or IDENTITY
        pts = [p for sub, _ in flatten(Item(it.kind, it.data, it.style, m), width, height, tol=0.5) for p in sub]
        if not pts:
            continue
        pad = it.style.weight * _scale_of(m) / 2 if it.style.stroke is not None else 0
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
        if x1 < 0 or y1 < 0 or x0 > width or y0 > height:
            continue
        if -bleed <= x0 <= near or -bleed <= y0 <= near or width - near <= x1 <= width + bleed or height - near <= y1 <= height + bleed:
            return False
    return True


class Sheet:
    def __init__(self, sk: Sketch, lay: Layout, edge: str = "auto", caption: list[Item] | None = None, brightness: float = 0.0):
        if edge not in EDGES:
            raise PrintJobError(f"Unbekannter Rand „{edge}“. Möglich: {', '.join(EDGES)}")
        if not -30 <= brightness <= 40:
            raise PrintJobError("Die Aufhellung muss zwischen -30 und 40 % liegen")
        self.sk, self.lay, self.caption, self.brightness = sk, lay, caption or [], brightness
        self.items = print_items(sk)
        self.canvas = (float(sk.width), float(sk.height))
        self.unit = lay.w / sk.width                       # mm per sketch unit
        W, H = self.canvas
        self.region = (0.0, 0.0, W, H)
        self.edge = "keiner"
        if lay.full and lay.bleed:
            b = lay.bleed / self.unit
            if edge == "auto":
                edge = "weiter" if runs_over(self.items, W, H, b) else "zoom"
            self.edge = edge
            if edge == "weiter":
                self.region = (-b, -b, W + b, H + b)
            elif edge == "zoom":                           # the whole picture just fills the bleed
                k = max((W + 2 * b) / W, (H + 2 * b) / H)
                w, h = (W + 2 * b) / k, (H + 2 * b) / k
                self.region = ((W - w) / 2, (H - h) / 2, (W + w) / 2, (H + h) / 2)
            elif min(W, H) < b:
                raise PrintJobError("Der Beschnitt ist größer als das Bild")
        elif lay.bleed:
            self.edge = "papier"

    # size of the file in mm, with bleed
    @property
    def total(self) -> tuple[float, float]:
        return self.lay.page_w + 2 * self.lay.bleed, self.lay.page_h + 2 * self.lay.bleed

    @property
    def art_box(self) -> tuple[float, float, float, float]:
        """Where the region lies in the file, in mm: x, y, w, h."""
        lay = self.lay
        if self.edge in ("weiter", "zoom"):
            return 0.0, 0.0, *self.total
        return lay.x + lay.bleed, lay.y + lay.bleed, lay.w, lay.h

    @property
    def magnification(self) -> float:
        """mm on paper per sketch unit."""
        return self.art_box[2] / (self.region[2] - self.region[0])

    def pixels(self, dpi: float) -> tuple[int, int]:
        w, h = (max(1, round(v * dpi / 25.4)) for v in self.total)
        if w * h > MAX_PIXELS:
            raise PrintJobError(f"Das wären {w * h / 1e6:.0f} Millionen Bildpunkte. Bitte eine kleinere Auflösung wählen, "
                                f"für große Formate reichen 150 bis 200 dpi.")
        return w, h

    def bands(self, dpi: float, rows: int = 128, area=None, art_only: bool = False):
        """(y, float32 rows × width × 3) from top to bottom. area: only this part of the sheet, x0, y0, x1, y1 in pixels."""
        W, H = self.pixels(dpi)
        ax0, ay0, ax1, ay1 = area or (0, 0, W, H)
        w, k = ax1 - ax0, dpi / 25.4
        x, y, aw, ah = self.art_box
        left, top = round(x * k), round(y * k)
        art_w, art_h = max(1, min(W - left, round(aw * k))), max(1, min(H - top, round(ah * k)))
        rx0, ry0, rx1, ry1 = self.region
        ux, uy = (rx1 - rx0) / art_w, (ry1 - ry0) / art_h
        # only the visible part of the picture
        cx0, cx1 = max(ax0, left), min(ax1, left + art_w)
        art = None
        if self.edge == "mirror":
            cx0, cx1 = left, left + art_w
        if cx1 > cx0:
            art = FloatRenderer(self.items, self.canvas, (rx0 + (cx0 - left) * ux, ry0, rx0 + (cx1 - left) * ux, ry1), (cx1 - cx0, art_h))
        text = FloatRenderer(self.caption, self.total, (ax0 / k - self.lay.bleed, -self.lay.bleed, ax1 / k - self.lay.bleed,
                                                        H / k - self.lay.bleed), (w, H)) if self.caption and not art_only else None

        def art_rows(a, b):
            return brighten(art.band(a - top, b - top), self.brightness)
        for y0 in range(ay0, ay1, rows):
            y1 = min(ay1, y0 + rows)
            out = np.ones((y1 - y0, w, 3), np.float32)
            if self.edge == "mirror":
                full = np.empty((y1 - y0, W, 3), np.float32)
                src = np.arange(y0, y1)
                src = np.where(src < top, 2 * top - 1 - src, src)
                src = np.where(src >= top + art_h, 2 * (top + art_h) - 1 - src, src)
                lo, hi = int(src.min()), int(src.max()) + 1
                full[:, left:left + art_w] = art_rows(lo, hi)[src - lo]
                r = left + art_w
                full[:, :left] = full[:, left:2 * left][:, ::-1]
                full[:, r:] = full[:, 2 * r - W:r][:, ::-1]
                out = full[:, ax0:ax1].copy()
            elif art is not None:
                a, b = max(y0, top), min(y1, top + art_h)
                if b > a:
                    out[a - y0:b - y0, cx0 - ax0:cx1 - ax0] = art_rows(a, b)
            if text is not None:
                text.band(y0, y1, out)
            yield y0, out

    def image(self, dpi: float, area=None):
        """The sheet (or a part) as one float array."""
        return np.concatenate([a for _, a in self.bands(dpi, area=area)])

    def shapes(self):
        """For a PDF: (items, matrix to mm on the file, clip x, y, w, h in mm, brightness)."""
        x, y, w, h = self.art_box
        rx0, ry0, rx1, ry1 = self.region
        sx, sy = w / (rx1 - rx0), h / (ry1 - ry0)
        yield self.items, (sx, 0, 0, sy, x - rx0 * sx, y - ry0 * sy), (x, y, w, h), self.brightness
        if self.caption:
            b = self.lay.bleed
            yield self.caption, (1, 0, 0, 1, b, b), (0, 0, *self.total), 0

    def why_not_vector(self, transparency: bool = True) -> str | None:
        """Reason why this picture has to go into the PDF as pixels, or None."""
        if self.edge == "mirror":
            return "der Rand wird gespiegelt"
        if len(self.items) > 60_000:
            return "sehr viele Formen"
        for it in self.items:
            st = it.style
            if it.kind != "background" and st.blend not in ("normal", "blend", "", None):
                return "Mischmodus"
            if it.layer is not None and not it.layer.plain:
                return "Ebenen, die sich mischen"
            paints = [it.data.get("paint", st.fill)] if it.kind == "background" else \
                [] if it.kind == "image" else [st.fill, st.stroke if st.weight > 0 else None]
            if isinstance(st.stroke, Gradient) and st.weight > 0 and it.kind not in ("background", "image"):
                return "Verlauf in Linien"
            for p in paints:
                if isinstance(p, Gradient) and any(c.a < 0.999 for _, c in p.stops):
                    return "durchsichtiger Verlauf"
                if not transparency and isinstance(p, Color) and 0 < p.a < 0.999:
                    return "Transparenz"
            if it.kind == "image" and not transparency:
                return "Bilder mit möglicher Transparenz"
            m = it.matrix or IDENTITY
            if it.kind == "image" and not it.data["smooth"]:
                return "gerasterte Bilder ohne Glättung"
            if st.stroke is not None and st.weight > 0 and it.kind not in ("background", "image") and \
                    not math.isclose(math.hypot(m[0], m[1]), math.hypot(m[2], m[3]), rel_tol=0.02):
                pass                                        # drawn with the mean width, same as in the raster picture
        return None


def device_shape(it: Item, m, canvas):
    """Outline of an item in the target unit of the matrix (points of a PDF), fine enough for every printer."""
    mm = mat_mul(m, it.matrix or IDENTITY)
    return flatten(Item(it.kind, it.data, it.style, mm), *canvas, tol=0.02), mm
