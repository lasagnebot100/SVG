"""What belongs to a valuable print: a proof with brightness steps, the certificate and the list of the edition."""
from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path

import numpy as np

from ..sketch.color import Color
from ..sketch.core import IDENTITY, Item, Sketch, Style
from . import PrintJobError
from .compose import Sheet
from .layout import Layout, plan, shorten, text_item, text_length
from .raster import FloatRenderer

A4 = (210.0, 297.0)
STEPS = (0, 5, 10, 15, 20)               # brightness in percent
SOFT = Color(110, 110, 110)


def fingerprint(source: str, seed: int, params: dict | None) -> str:
    """SHA-256 of code, seed and sliders: proves which picture was meant, the sketch itself stays private."""
    raw = json.dumps({"source": source.replace("\r\n", "\n"), "seed": seed, "params": params or {}}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _rect(x, y, w, h, fill=None, stroke=None, weight=0.0) -> Item:
    return Item("rect", {"x": x, "y": y, "w": w, "h": h, "r": 0}, Style(fill=fill, stroke=stroke, weight=weight), IDENTITY)


# ---------------------------------------------------------------------------- proof
class ProofSheet:
    """A4 with the whole picture, details in original size, brightness steps, grey wedge and colour patches."""

    def __init__(self, sheet: Sheet, title: str = ""):
        self.sheet, self.title = sheet, title
        self.lay = Layout(*A4, 0, 0, *A4)
        self.total = A4
        self.canvas = A4
        self.caption: list[Item] = []

    def pixels(self, dpi: float) -> tuple[int, int]:
        return round(A4[0] * dpi / 25.4), round(A4[1] * dpi / 25.4)

    def why_not_vector(self, transparency: bool = True) -> str:
        return "Probedruck"

    def shapes(self):
        yield [], IDENTITY, (0, 0, *A4), 0

    def _details(self, w_mm: float, h_mm: float) -> list[tuple[float, float]]:
        """Two places of the picture worth a close look: the one with most detail and the darkest one."""
        lay = self.sheet.lay
        dpi = 25.4 * 240 / max(lay.w, lay.h)
        k = dpi / 25.4
        x, y = round((lay.x + lay.bleed) * k), round((lay.y + lay.bleed) * k)
        small = self.sheet.image(dpi, (x, y, x + max(2, int(lay.w * k)), y + max(2, int(lay.h * k)))).mean(-1)
        bw, bh = max(1, min(small.shape[1], round(w_mm * k))), max(1, min(small.shape[0], round(h_mm * k)))

        def mean(a):                                       # mean of every window, over a summed table
            s = np.pad(a.astype(np.float64), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
            return (s[bh:, bw:] - s[:-bh, bw:] - s[bh:, :-bw] + s[:-bh, :-bw]) / (bw * bh)
        light = mean(small)
        detail = mean(small ** 2) - light ** 2
        first = np.unravel_index(np.argmax(detail), detail.shape)
        dark = light + 0.0
        rows, cols = np.ogrid[:dark.shape[0], :dark.shape[1]]
        dark[(np.abs(rows - first[0]) < bh * 0.7) & (np.abs(cols - first[1]) < bw * 0.7)] = 9   # not the same place twice
        second = np.unravel_index(np.argmin(dark), dark.shape)
        return [(lay.x + lay.bleed + c / k, lay.y + lay.bleed + r / k) for r, c in (first, second)]

    def image(self, dpi: float) -> np.ndarray:
        from .color import brighten
        W, H = self.pixels(dpi)
        k = dpi / 25.4
        page = np.ones((H, W, 3), np.float32)
        items: list[Item] = []

        def put(a, x, y):
            c, r = round(x * k), round(y * k)
            a = a[:H - r, :W - c]
            page[r:r + a.shape[0], c:c + a.shape[1]] = a

        def label(s, x, y, size=2.6, color=SOFT, **kw):
            items.append(text_item(s, x, y, size, color, **kw))
        lay = self.sheet.lay
        label(shorten("Probedruck" + (f": {self.title}" if self.title else ""), 4.6, 180), 15, 19, 4.6, Color(20, 20, 20), bold=True)
        # overview
        f = min(80 / lay.page_w, 88 / lay.page_h)
        ow, oh, b = lay.page_w * f, lay.page_h * f, lay.bleed
        small_dpi = dpi * f
        sw, sh = self.sheet.pixels(small_dpi)
        cut = round(b * small_dpi / 25.4)
        put(self.sheet.image(small_dpi, (cut, cut, sw - cut, sh - cut)), 15, 27)
        items.append(_rect(15, 27, ow, oh, stroke=Color(190, 190, 190), weight=0.1))
        label("Ganzes Blatt, verkleinert", 15, 27 + oh + 4.5)
        # details in original size
        dw, dh = min(88.0, lay.w), min(41.0, lay.h)
        for i, (x, y) in enumerate(self._details(dw, dh)):
            c, r = round(x * k), round(y * k)
            put(self.sheet.image(dpi, (c, r, c + round(dw * k), r + round(dh * k))), 107, 27 + i * 47)
            if i == 1 or dh < 40:
                label("Ausschnitte in Originalgröße", 107, 27 + i * 47 + dh + 4.5)
        # brightness steps of the darker detail
        c, r = round(x * k), round(y * k)
        sw_mm, sh_mm = min(33.0, lay.w), min(48.0, lay.h)
        W2, H2 = self.sheet.pixels(dpi)
        c, r = max(0, min(c, W2 - round(sw_mm * k))), max(0, min(r, H2 - round(sh_mm * k)))
        part = self.sheet.image(dpi, (c, r, c + round(sw_mm * k), r + round(sh_mm * k)))
        for i, p in enumerate(STEPS):
            put(brighten(part, p), 15 + i * 36.75, 136)
            label("wie eingestellt" if not p else f"{p} % heller", 15 + i * 36.75, 136 + sh_mm + 4.5)
        # grey wedge: which dark steps can still be told apart?
        n = 16
        ramp = np.repeat(np.linspace(0, 1, round(180 * k), dtype=np.float32)[None, :, None], round(12 * k), 0)
        put(np.repeat(ramp, 3, 2), 15, 197)
        label("Grauverlauf: Er muss ohne Streifen und ohne Farbstich laufen.", 15, 213.5)
        for i in range(n):
            v = i * 4.0
            items.append(_rect(15 + i * 11.25, 219, 11.25, 13, Color(v, v, v)))
            label(f"{i * 4}", 15 + i * 11.25 + 5.6, 236.5, 2.2, align="center")
        label("Schatten: Ab welchem Feld unterscheidest du die Stufen? Alles darunter läuft im Bild zu.", 15, 242)
        # colours of the picture
        for i, col in enumerate(self._colours(16)):
            items.append(_rect(15 + i * 11.25, 248, 11.25, 13, Color(*col)))
        label("Hauptfarben des Bildes", 15, 265.5)
        label("Bei Tageslicht oder einer Lampe mit 5000 Kelvin ansehen, erst nach dem Trocknen (etwa eine Stunde, besser über Nacht).", 15, 277)
        label("100 mm", 15, 287)
        items.append(_rect(28, 285.7, 100, 0.25, Color(60, 60, 60)))
        label("Diese Linie nachmessen: Stimmt sie, wurde nicht skaliert.", 131, 287)
        return FloatRenderer([i for i in items if i], A4, (0, 0, *A4), (W, H)).band(0, H, page)

    def _colours(self, n: int) -> list[tuple]:
        from PIL import Image
        from .raster import to_int
        lay = self.sheet.lay
        dpi = 25.4 * 200 / max(lay.w, lay.h)
        k = dpi / 25.4
        x, y = round((lay.x + lay.bleed) * k), round((lay.y + lay.bleed) * k)
        im = Image.fromarray(to_int(self.sheet.image(dpi, (x, y, x + max(2, int(lay.w * k)), y + max(2, int(lay.h * k))))))
        pal = im.quantize(n, Image.Quantize.MEDIANCUT)
        table = pal.getpalette()
        used = sorted(pal.getcolors(), reverse=True)
        return [tuple(table[i * 3:i * 3 + 3]) for _, i in used]

    def bands(self, dpi: float, rows: int = 128, area=None, art_only: bool = False):
        a = self.image(dpi)
        for y in range(0, a.shape[0], rows):
            yield y, a[y:y + rows]


# ---------------------------------------------------------------------------- certificate
def certificate(info: dict, png: bytes | None = None, picture: tuple[float, float] = (1, 1)) -> Sheet:
    """A4 upright. info: title, artist, year, technique, paper, picture, sheet, number, size, fingerprint, seed."""
    sk = Sketch(1)
    sk.size(*A4, unit="mm")
    items: list[Item] = []
    ink = Color(25, 25, 25)

    def text(s, x, y, size, color=ink, **kw):
        it = text_item(s, x, y, size, color, **kw)
        if it:
            items.append(it)
    items.append(Item("background", {"paint": Color(255, 255, 255)}, Style(), None))
    if png:
        f = min(170 / picture[0], 92 / picture[1])
        w, h = picture[0] * f, picture[1] * f
        items.append(Item("image", {"png": png, "x": 105 - w / 2, "y": 24, "w": w, "h": h, "smooth": True}, Style(), IDENTITY))
        y = 24 + h + 20
    else:
        y = 60
    text("Echtheitszertifikat", 105, y, 8.5, bold=True, align="center")
    y += 17
    rows = [("Titel", info.get("title")), ("Von", info.get("artist")), ("Jahr", info.get("year")), ("Technik", info.get("technique")),
            ("Papier", info.get("paper")), ("Bild", info.get("picture")), ("Blatt", info.get("sheet")), ("Exemplar", info.get("number"))]
    for name, value in rows:
        if not value and name in ("Papier", "Von"):
            items.append(_rect(65, y + 0.8, 115, 0.12, SOFT))          # to be filled in by hand
        elif not value:
            continue
        text(name, 30, y, 3.6, SOFT)
        text(shorten(str(value or ""), 3.9, 115), 65, y, 3.9)
        y += 7.6
    y += 3
    if info.get("size"):
        s = "Dieser Druck ist ein Einzelstück." if info["size"] == 1 else \
            f"Die Auflage ist auf {info['size']} Exemplare begrenzt" + (f", dazu {info['ap']} Künstlerexemplare (E. A.)." if info.get("ap") else ".")
        text(s, 30, y, 3.6)
        y += 6
    text(f"Aus Code entstanden, Startwert {info.get('seed')}. Fingerabdruck von Code und Einstellungen (SHA-256):", 30, y, 2.9, SOFT)
    text(info.get("fingerprint", ""), 30, y + 4.8, 2.5, SOFT)
    base = max(262, y + 28)
    for x, w, s in ((30, 65, "Ort, Datum"), (115, 65, "Unterschrift")):
        items.append(_rect(x, base, w, 0.15, ink))
        text(s, x, base + 5, 2.9, SOFT)
    sk.items = items
    return Sheet(sk, plan(sk))


# ---------------------------------------------------------------------------- edition
def parse_number(s: str) -> tuple[int | None, int | None]:
    """"3/25" → (3, 25), "25" → (None, 25), "" → (None, None)."""
    s = (s or "").replace(" ", "")
    if not s:
        return None, None
    n, slash, total = s.partition("/")
    try:
        n, total = (int(n), int(total)) if slash else (None, int(n))
    except ValueError:
        raise PrintJobError("Das Exemplar bitte als „3/25“ angeben, oder nur die Auflage, z. B. „25“") from None
    if not 1 <= total <= 1000 or (n is not None and not 1 <= n <= total):
        raise PrintJobError("Die Auflage muss zwischen 1 und 1000 liegen und die Nummer dazu passen")
    return n, total


def write_register(path: str | Path, title: str, total: int, ap: int, mark: str) -> bool:
    """List of all copies for Excel, to note buyers. An existing list is never overwritten, it may already be filled in."""
    path = Path(path)
    if path.exists():
        return False
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", lineterminator="\r\n")
    w.writerow(["Exemplar", "Titel", "Status", "Gedruckt am", "Papier", "Verkauft am", "An", "Preis", "Zertifikat", "Fingerabdruck"])
    title = "'" + title if title[:1] in "=+-@\t" else title               # Excel would take it for a formula
    # not "3/25": Excel would turn it into a date
    names = [f"{i} von {total}" for i in range(1, total + 1)] + [f"E. A. {i} von {ap}" for i in range(1, ap + 1)]
    for n in names:
        w.writerow([n, title, "", "", "", "", "", "", "", mark])
    path.write_text(buf.getvalue(), encoding="utf-8-sig", newline="")
    return True


__all__ = ["ProofSheet", "certificate", "fingerprint", "parse_number", "text_length", "write_register"]
