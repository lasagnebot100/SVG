"""The sketch at print resolution, computed in floating point.

Colours, gradients, transparency and blend modes are computed with 32-bit floats, the edges of the shapes from the exact
area of every pixel (coverage.py). So a gradient has 65,536 steps in a 16-bit file instead of 256. The picture is computed in
horizontal bands, a print of 100 × 70 cm does not have to fit into memory.
"""
from __future__ import annotations

import io
import math
from dataclasses import replace
from itertools import groupby

import numpy as np
from PIL import Image

from ..sketch.color import Color, Gradient
from ..sketch.core import IDENTITY, Item, Sketch, mat_apply, mat_mul
from ..sketch.flatten import _scale_of, flatten
from .coverage import coverage, polygon_edges, stroke_edges


# ---------------------------------------------------------------------------- text as outlines
def outline_text(it: Item) -> Item | None:
    """A text item as an outline path, in the font it names (or the closest one on this computer)."""
    from ..sketch.data import DataError
    from ..sketch.fonts import get_font, text_paths
    st, d = it.style, it.data
    font = name = None
    bold, italic = "bold" in st.text_style, "italic" in st.text_style
    ends = ["-BoldItalic", "-BoldOblique", "bi", "-Bold", "bd"] if bold and italic else ["-Bold", "bd", "b"] if bold else \
        ["-Italic", "-Oblique", "i"] if italic else []
    families = [f.strip().strip("\"'") for f in st.text_font.split(",")]
    exact = _exact_fonts()
    keys = [f.lower().replace(" ", "") for f in families]
    for key in [k for f in keys for k in (f, *TWINS.get(f, ()))]:
        name = next((exact[key + e.lower()] for e in (*ends, "", "-regular") if key + e.lower() in exact), None)
        if name:
            break
    for cand in [c for c in (name, "sans-bold" if bold else "sans") if c] + [None]:
        try:
            font = get_font(cand)
            name = cand
            break
        except (DataError, OSError, KeyError, ValueError, IndexError):       # CFF fonts, broken files
            continue
    if font is None:
        return None
    k = st.text_size / font.units
    dy = {"top": font.ascent * k * 0.8, "center": (font.ascent + font.descent) * k / 2,
          "bottom": font.descent * k}.get(st.text_valign, 0.0)
    subs = [[("M", *p[0])] + [("L", *q) for q in p[1:]]
            for p in text_paths(d["s"], d["x"], d["y"] + dy, st.text_size, name, st.text_align, steps=8)]
    return Item("path", {"subpaths": subs, "closed": [True] * len(subs), "evenodd": False, "text": True}, st, it.matrix, it.layer) \
        if subs else None


# fonts with the same widths, on computers without the original
TWINS = {"helvetica": ("arial", "liberationsans", "dejavusans"), "arial": ("liberationsans", "dejavusans"),
         "sans-serif": ("arial", "liberationsans", "dejavusans"), "times": ("timesnewroman", "times", "liberationserif"),
         "timesnewroman": ("times", "liberationserif"), "georgia": ("liberationserif", "dejavuserif"),
         "serif": ("times", "liberationserif", "dejavuserif"), "courier": ("couriernew", "cour", "liberationmono"),
         "couriernew": ("cour", "liberationmono"), "monospace": ("consola", "cour", "liberationmono", "dejavusansmono")}


def _exact_fonts():
    from ..sketch.fonts import _font_index
    return _font_index()


def print_items(sk: Sketch) -> list[Item]:
    """Items of the sketch, texts as outlines, 3D faces with the same hairline as in the studio."""
    out, seam = [], max(sk.width, sk.height) / 1500
    for it in sk.items:
        if it.kind == "text":
            it = outline_text(it)
            if it is None:
                continue
        elif it.data.get("from3d") and isinstance(it.style.fill, Color) and it.style.fill.a >= 0.999 \
                and (it.style.stroke is None or it.style.weight <= 0):
            it = Item(it.kind, it.data, replace(it.style, stroke=it.style.fill, weight=seam, join="round"), it.matrix, it.layer)
        out.append(it)
    return out


# ---------------------------------------------------------------------------- blending
def _soft_light(b, s):
    d = np.where(b <= 0.25, ((16 * b - 12) * b + 4) * b, np.sqrt(b))
    return np.where(s <= 0.5, b - (1 - 2 * s) * b * (1 - b), b + (2 * s - 1) * (d - b))


def _hard_light(b, s):
    return np.where(s <= 0.5, 2 * s * b, 1 - 2 * (1 - s) * (1 - b))


BLEND = {
    "multiply": lambda b, s: b * s, "screen": lambda b, s: b + s - b * s,
    "darken": np.minimum, "lighten": np.maximum, "difference": lambda b, s: np.abs(b - s),
    "exclusion": lambda b, s: b + s - 2 * b * s, "hard-light": _hard_light, "overlay": lambda b, s: _hard_light(s, b),
    "soft-light": _soft_light,
    "color-dodge": lambda b, s: np.where(b <= 0, 0, np.where(s >= 1, 1, np.minimum(1, b / np.maximum(1 - s, 1e-6)))),
    "color-burn": lambda b, s: np.where(b >= 1, 1, np.where(s <= 0, 0, 1 - np.minimum(1, (1 - b) / np.maximum(s, 1e-6)))),
}


def _invert(m):
    a, b, c, d, e, f = m
    det = a * d - b * c
    if abs(det) < 1e-12:
        return None
    return d / det, -b / det, -c / det, a / det, (c * f - d * e) / det, (b * e - a * f) / det


def gradient_values(g: Gradient, m, xs, ys):
    """RGB (0–1) and alpha of a gradient at device positions (xs, ys); m: user units → device."""
    inv = _invert(m)
    if inv is None:
        c = g.average()
        return np.full((*xs.shape, 3), [c.r / 255, c.g / 255, c.b / 255], np.float32), np.full(xs.shape, c.a, np.float32)
    ux, uy = inv[0] * xs + inv[2] * ys + inv[4], inv[1] * xs + inv[3] * ys + inv[5]
    if g.kind == "linear":
        x1, y1, x2, y2 = g.coords
        t = ((ux - x1) * (x2 - x1) + (uy - y1) * (y2 - y1)) / max((x2 - x1) ** 2 + (y2 - y1) ** 2, 1e-12)
    else:
        cx, cy, r = g.coords
        t = np.hypot(ux - cx, uy - cy) / max(r, 1e-9)
    offs = [o for o, _ in g.stops]
    rgb = np.stack([np.interp(t, offs, [getattr(c, ch) / 255 for _, c in g.stops]) for ch in "rgb"], -1)
    return rgb.astype(np.float32), np.interp(t, offs, [c.a for _, c in g.stops]).astype(np.float32)


# ---------------------------------------------------------------------------- renderer
class _Shape:
    """One item, flattened once in device pixels."""
    __slots__ = ("item", "subs", "box", "width", "m", "fill_edges", "line_edges")

    def __init__(self, item, subs, box, width, m):
        self.fill_edges = self.line_edges = None
        self.item, self.subs, self.box, self.width, self.m = item, subs, box, width, m


class FloatRenderer:
    """region: part of the sketch in sketch units (x0, y0, x1, y1), it may go beyond the canvas. size: its size in pixels."""

    def __init__(self, items: list[Item], canvas: tuple[float, float], region, size: tuple[int, int]):
        x0, y0, x1, y1 = region
        self.W, self.H = size
        self.sx, self.sy = self.W / (x1 - x0), self.H / (y1 - y0)
        self.scale = math.sqrt(self.sx * self.sy)
        self.to_device = (self.sx, 0, 0, self.sy, -x0 * self.sx, -y0 * self.sy)
        self._pictures: dict[int, tuple] = {}
        self.shapes = []
        for it in items:
            shape = self._prepare(it, canvas)
            if shape is not None:
                self.shapes.append(shape)
        self._y0 = np.array([s.box[1] for s in self.shapes] or [0.0])
        self._y1 = np.array([s.box[3] for s in self.shapes] or [0.0])

    def _prepare(self, it, canvas):
        full = (0.0, 0.0, float(self.W), float(self.H))
        if it.kind == "background":
            return _Shape(it, None, full, 0, self.to_device)
        m = mat_mul(self.to_device, it.matrix or IDENTITY)
        if it.kind == "image":
            d = it.data
            pts = [mat_apply(m, d["x"] + u * d["w"], d["y"] + v * d["h"]) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]
            subs, width = None, 0
        else:
            subs = flatten(Item(it.kind, it.data, it.style, m), *canvas, tol=0.08)
            pts = [p for sub, _ in subs for p in sub]
            width = it.style.weight * _scale_of(m) if it.style.stroke is not None and it.style.weight > 0 else 0
        if not pts:
            return None
        pad = width * (2 if it.style.join == "miter" else 0.75) + 1
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        box = (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)
        if not all(map(math.isfinite, box)) or box[2] <= 0 or box[3] <= 0 or box[0] >= self.W or box[1] >= self.H:
            return None
        return _Shape(it, subs, box, width, m)

    def bands(self, rows: int = 256):
        for y in range(0, self.H, rows):
            yield y, self.band(y, min(self.H, y + rows))

    def band(self, y0: int, y1: int, base=None):
        """Rows y0…y1 as float32 (rows, W, 3), 0–1. base: what is below, white paper by default."""
        out = np.ones((y1 - y0, self.W, 3), np.float32) if base is None else base
        shapes = [self.shapes[i] for i in np.flatnonzero((self._y1 > y0) & (self._y0 < y1))] if self.shapes else []
        for layer, group in groupby(shapes, key=lambda s: s.item.layer):
            if layer is None or layer.plain:
                for s in group:
                    self._draw(out, s, y0, y1)
                continue
            top = np.zeros((y1 - y0, self.W, 4), np.float32)    # a layer that blends: on its own first, then as a whole
            for s in group:
                self._draw(top, s, y0, y1)
            self._mix(out, top[..., :3] / np.maximum(top[..., 3:], 1e-6), top[..., 3] * layer.opacity, layer.blend)
        return out

    def _draw(self, out, s, y0, y1):
        it, st = s.item, s.item.style
        x0, x1 = max(0, math.floor(s.box[0])), min(self.W, math.ceil(s.box[2]))
        t, b = max(y0, math.floor(s.box[1])), min(y1, math.ceil(s.box[3]))
        if x1 <= x0 or b <= t:
            return
        area = (x0, t, x1, b)
        target = out[t - y0:b - y0, x0:x1]
        if it.kind == "background":
            paint = it.data.get("paint", st.fill)
            if paint is not None:
                self._mix(target, *self._paint(paint, s.m, area), "normal")
            return
        if it.kind == "image":
            layer = self._picture(it, s, area)
            if layer is not None:
                self._mix(target, *layer, st.blend)
            return
        parts = []
        if st.fill is not None and any(len(p) >= 3 for p, _ in s.subs):
            parts.append((st.fill, self._fill_mask(s, area)))
        if s.width > 0:
            parts.append((st.stroke, self._stroke_mask(s, area)))
        if st.blend in ("normal", "blend", "", None) or len(parts) < 2:
            for paint, mask in parts:
                rgb, a = self._paint(paint, s.m, area)
                self._mix(target, rgb, a * mask, st.blend)
            return
        premult = np.zeros((*target.shape[:2], 3), np.float32)       # fill and outline blend together, like in SVG
        alpha = np.zeros(target.shape[:2], np.float32)
        for paint, mask in parts:
            rgb, a = self._paint(paint, s.m, area)
            a = a * mask
            premult = np.broadcast_to(rgb, premult.shape) * a[..., None] + premult * (1 - a[..., None])
            alpha = a + alpha * (1 - a)
        self._mix(target, premult / np.maximum(alpha, 1e-6)[..., None], alpha, st.blend)

    @staticmethod
    def _mix(target, rgb, alpha, blend):
        a = np.asarray(alpha, np.float32)
        a = a[..., None] if a.ndim else a
        if target.shape[2] == 4:                                 # inside a layer: premultiplied colours and alpha
            below, ab, rgb = target[..., :3], target[..., 3:].copy(), np.asarray(rgb, np.float32)
            if blend == "plus-lighter":
                np.minimum(1, below + rgb * a, out=below)
                np.minimum(1, ab + a, out=target[..., 3:])
                return
            fn = BLEND.get(blend)
            mixed = (1 - ab) * rgb + ab * fn(below / np.maximum(ab, 1e-6), rgb) if fn else rgb
            below += a * (mixed - below)
            target[..., 3:] = ab + a * (1 - ab)
            return
        if blend == "plus-lighter":
            np.minimum(1, target + rgb * a, out=target)
            return
        fn = BLEND.get(blend)
        target += a * ((fn(target, np.asarray(rgb, np.float32)) if fn else rgb) - target)

    @staticmethod
    def _paint(paint, m, area):
        if isinstance(paint, Gradient):
            ys, xs = np.mgrid[area[1]:area[3], area[0]:area[2]].astype(np.float64) + 0.5
            return gradient_values(paint, m, xs, ys)
        rgb = np.clip(np.array([paint.r, paint.g, paint.b], np.float32) / 255, 0, 1)
        return rgb, np.float32(max(0.0, min(1.0, paint.a)))

    # -------------------------------------------------------------- masks
    @staticmethod
    def _fill_mask(s, area):
        if s.fill_edges is None:
            s.fill_edges = polygon_edges([p for p, _ in s.subs])
        return coverage(s.fill_edges, area, bool(s.item.data.get("evenodd")))

    @staticmethod
    def _stroke_mask(s, area):
        if s.line_edges is None:
            st = s.item.style
            s.line_edges = stroke_edges(s.subs, s.width, st.cap, st.join)
        return coverage(s.line_edges, area)

    # -------------------------------------------------------------- pictures
    def _source(self, it):
        """The picture as premultiplied float channels, from a small cache."""
        key = id(it.data["png"])
        if key not in self._pictures:
            pic = Image.open(io.BytesIO(it.data["png"])).convert("RGBA")
            a = np.asarray(pic, np.float32) / 255
            opaque = bool((a[..., 3] >= 1).all())
            chans = [Image.fromarray(a[..., c] * (1 if opaque else a[..., 3])) for c in range(3)]
            if not opaque:
                chans.append(Image.fromarray(a[..., 3]))
            while len(self._pictures) >= 4:
                self._pictures.pop(next(iter(self._pictures)))
            self._pictures[key] = (it.data["png"], chans)
        return self._pictures[key][1]

    def _picture(self, it, s, area):
        d, m = it.data, s.m
        chans = self._source(it)
        iw, ih = chans[0].size
        w, h = area[2] - area[0], area[3] - area[1]
        place = mat_mul(m, (d["w"] / iw, 0, 0, d["h"] / ih, d["x"], d["y"]))        # picture pixels → device
        if abs(m[1]) < 1e-9 and abs(m[2]) < 1e-9 and place[0] > 0 and place[3] > 0:
            x0, y0 = round(place[4]), round(place[5])
            tw, th = max(1, round(place[4] + iw * place[0]) - x0), max(1, round(place[5] + ih * place[3]) - y0)
            fx, fy = tw / iw, th / ih
            how = Image.NEAREST if not d["smooth"] else Image.BICUBIC if fx > 1 else Image.LANCZOS
            pad = 0 if not d["smooth"] else math.ceil(4 * max(fx, fy, 1))
            l, t = max(area[0] - pad, x0), max(area[1] - pad, y0)                   # only the part of this band
            r, b = min(area[2] + pad, x0 + tw), min(area[3] + pad, y0 + th)
            if r <= l or b <= t:
                return None
            box = ((l - x0) / fx, (t - y0) / fy, min(iw, (r - x0) / fx), min(ih, (b - y0) / fy))
            arr = np.stack([np.asarray(c.resize((r - l, b - t), how, box=box)) for c in chans], -1)
            out = np.zeros((h, w, 4), np.float32)
            cl, ct, cr, cb = max(l, area[0]), max(t, area[1]), min(r, area[2]), min(b, area[3])
            if cr <= cl or cb <= ct:
                return None
            piece = arr[ct - t:cb - t, cl - l:cr - l]
            dst = out[ct - area[1]:cb - area[1], cl - area[0]:cr - area[0]]
            dst[..., :3] = piece[..., :3]
            dst[..., 3] = piece[..., 3] if arr.shape[2] == 4 else 1
        else:
            inv = _invert(mat_mul((2, 0, 0, 2, -2 * area[0], -2 * area[1]), place))   # twice the size, then averaged
            if inv is None:
                return None
            shrink = max(1, int(1 / max(_scale_of(place) * 2, 1e-6)))
            if shrink > 1 and min(iw, ih) >= shrink:
                chans = [Image.fromarray(np.asarray(c)[:ih // shrink * shrink, :iw // shrink * shrink]).reduce(shrink) for c in chans]
                inv = tuple(v / shrink for v in inv)
            a, b, c, dd, e, f = inv
            if len(chans) == 3:
                chans = [*chans, Image.new("F", chans[0].size, 1.0)]
            how = Image.BICUBIC if d["smooth"] else Image.NEAREST
            out = np.stack([np.asarray(ch.transform((w * 2, h * 2), Image.AFFINE, (a, c, e, b, dd, f), how).reduce(2))
                            for ch in chans], -1)
        alpha = np.clip(out[..., 3], 0, 1)
        return np.clip(out[..., :3] / np.maximum(alpha, 1e-6)[..., None], 0, 1), alpha


def to_int(a, bits: int = 8, rng=None):
    """0–1 → integers. With 8 bit, values between two steps are scattered (dithering), exact colours stay exact."""
    top = 65535 if bits == 16 else 255
    v = np.clip(np.nan_to_num(a), 0, 1) * np.float32(top)
    if bits == 16 or rng is None:
        return np.floor(v + 0.5).astype(np.uint16 if bits == 16 else np.uint8)
    near = np.floor(v + 0.5)
    noise = rng.random(v.shape[:2], np.float32)[..., None]
    return np.where(np.abs(v - near) < 0.02, near, np.floor(v + noise)).clip(0, top).astype(np.uint8)
