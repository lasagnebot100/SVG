"""Paper, border, passepartout and caption of a print. All sizes in mm, y downwards."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

from ..core import PAPER_SIZES
from ..sketch.color import Color
from ..sketch.core import IDENTITY, Item, Sketch, Style
from . import PrintJobError

# common formats for photo and art paper, in addition to the ones of the plotter
PAPERS: dict[str, tuple[float, float]] = {
    **{k: PAPER_SIZES[k] for k in ("A6", "A5", "A4", "A3")}, "A3+": (329, 483), "A2": (420, 594), "A1": (594, 841), "A0": (841, 1189),
    "13 × 18 cm": (130, 180), "18 × 24 cm": (180, 240), "20 × 30 cm": (200, 300), "24 × 30 cm": (240, 300),
    "30 × 30 cm": (300, 300), "30 × 40 cm": (300, 400), "40 × 50 cm": (400, 500), "50 × 50 cm": (500, 500),
    "40 × 60 cm": (400, 600), "50 × 70 cm": (500, 700), "60 × 80 cm": (600, 800), "70 × 100 cm": (700, 1000),
}
FRAMES = [PAPERS[k] for k in PAPERS if k.endswith("cm")] + [(210, 297), (297, 420), (420, 594), (594, 841), (800, 1000), (1000, 1400)]
MATS = {"kein": "Ohne", "knapp": "Knapp am Bild", "luftig": "Mit Papierrand"}
CAPTIONS = {"keine": "Nichts", "bleistift": "Platz für Bleistift", "gedruckt": "Klein gedruckt"}
OVERLAP = 3.0                              # so far the passepartout covers the picture ("knapp")
AIR, AIR_BELOW = 10.0, 20.0                # visible paper around the picture ("luftig")


@dataclass
class Layout:
    page_w: float
    page_h: float
    x: float                               # picture
    y: float
    w: float
    h: float
    bleed: float = 0.0
    paper: str = ""
    mat: dict | None = None                # {"frame": (w, h), "opening": (x, y, w, h) on the sheet}

    @property
    def full(self) -> bool:
        """The picture goes to the edge of the paper."""
        return self.w >= self.page_w - 0.01 and self.h >= self.page_h - 0.01

    @property
    def border(self) -> float:
        return min(self.x, self.y, self.page_w - self.x - self.w, self.page_h - self.y - self.h)

    @property
    def below(self) -> float:
        return self.page_h - self.y - self.h

    def to_json(self) -> dict:
        return {"page": [round(self.page_w, 1), round(self.page_h, 1)], "picture": [round(v, 1) for v in (self.x, self.y, self.w, self.h)],
                "bleed": self.bleed, "border": round(self.border, 1), "full": self.full, "paper": self.paper, "mat": self.mat}


def paper_format(name: str) -> tuple[float, float]:
    """A name from the list or free centimetres such as "35 x 50"."""
    if name in PAPERS:
        return PAPERS[name]
    m = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*[x×*]\s*(\d+(?:[.,]\d+)?)\s*(?:cm)?\s*", name or "")
    if not m:
        raise PrintJobError(f"Papierformat „{name}“ ist unbekannt. Eigene Formate in cm angeben, z. B. 35 × 50.")
    return tuple(sorted(float(v.replace(",", ".")) * 10 for v in m.groups()))


def plan(sk: Sketch, width: float | None = None, paper: str = "motiv", border: float = 0.0, bleed: float = 0.0,
         mat: str = "kein", frame: str = "") -> Layout:
    """Where the picture sits on the sheet. paper="motiv": sheet as large as the picture plus border."""
    if not 0 <= border <= 500:
        raise PrintJobError("Der Rand muss zwischen 0 und 500 mm liegen")
    if not 0 <= bleed <= 30:
        raise PrintJobError("Der Beschnitt muss zwischen 0 und 30 mm liegen")
    if mat not in MATS:
        raise PrintJobError(f"Passepartout „{mat}“ gibt es nicht. Möglich: {', '.join(MATS)}")
    ratio = sk.height / sk.width
    if paper == "motiv":
        if not width and sk.unit != "mm":
            raise PrintJobError("Bitte die Bildbreite angeben. Diese Skizze ist in Pixeln angelegt und hat keine Größe in mm.")
        w = float(width or sk.width)
        page = w + 2 * border, w * ratio + 2 * border
    else:
        page = paper_format(paper)
        if sk.width > sk.height:
            page = page[1], page[0]
        most = min(page[0] - 2 * border, (page[1] - 2 * border) / ratio)
        if most <= 0:
            raise PrintJobError("Der Rand ist zu groß für dieses Papier")
        w = float(width) if width else most
        if w > most + 0.05:
            raise PrintJobError(f"Das Bild ist zu groß für dieses Papier: Bei {border:g} mm Rand passen höchstens "
                                f"{most:.0f} × {most * ratio:.0f} mm.")
    h = w * ratio
    if not (10 <= page[0] <= 5000 and 10 <= page[1] <= 5000 and w >= 5 and h >= 5):
        raise PrintJobError("Das Papier muss zwischen 1 cm und 5 m groß sein, das Bild mindestens 5 mm")
    free = page[1] - h
    # a picture exactly in the middle seems to sink: with enough paper it moves up a little
    top = max(border, free / 2 - (free * 0.04 if paper != "motiv" and free >= 40 else 0))
    out = Layout(page[0], page[1], (page[0] - w) / 2, top, w, h, bleed, paper)
    if mat != "kein":
        out.mat = _passepartout(out, mat, frame)
    return out


def _passepartout(lay: Layout, mat: str, frame: str) -> dict:
    if mat == "knapp":
        o = lay.x + OVERLAP, lay.y + OVERLAP, lay.w - 2 * OVERLAP, lay.h - 2 * OVERLAP
        if min(o[2:]) < 10:
            raise PrintJobError("Das Bild ist zu klein für ein Passepartout")
    else:
        o = lay.x - AIR, lay.y - AIR, lay.w + 2 * AIR, lay.h + AIR + AIR_BELOW
        spare = min(o[0], o[1], lay.page_w - o[0] - o[2], lay.page_h - o[1] - o[3])
        if spare < 5:
            raise PrintJobError("Für dieses Passepartout braucht das Blatt mehr Papier rund ums Bild: "
                                f"mindestens {AIR + 5:.0f} mm Rand, unten {AIR_BELOW + 5:.0f} mm.")
    if frame:
        f = paper_format(frame)
    else:                                                  # smallest usual frame that takes the sheet and leaves 4 cm of cardboard
        need = sorted((max(o[2] + 80, lay.page_w), max(o[3] + 80, lay.page_h)))
        fits = [f for f in FRAMES if f[0] >= need[0] and f[1] >= need[1]]
        f = min(fits, key=lambda f: f[0] * f[1]) if fits else tuple(math.ceil(v / 50) * 50 for v in need)
    if o[2] > o[3]:
        f = f[1], f[0]
    if f[0] < o[2] + 20 or f[1] < o[3] + 20:
        raise PrintJobError("Der Rahmen ist zu klein für dieses Bild")
    # a little more cardboard below than above, as framers do it
    side, rest = (f[0] - o[2]) / 2, f[1] - o[3]
    return {"kind": mat, "frame": [round(v, 1) for v in f], "opening": [round(v, 1) for v in o],
            "sides": round(side, 1), "top": round(rest * 0.47, 1), "bottom": round(rest * 0.53, 1)}


INK = Color(40, 40, 40)


def text_item(s: str, x: float, y: float, size: float, color: Color = INK, align: str = "left", bold: bool = False) -> Item | None:
    """Text as outlines, size in mm. Files for print never need a font this way."""
    from .raster import outline_text
    st = Style(fill=color, stroke=None, text_size=size, text_align=align, text_font="Helvetica, Arial, DejaVu Sans",
               text_style="bold" if bold else "normal")
    return outline_text(Item("text", {"s": s, "x": x, "y": y}, st, IDENTITY)) if s.strip() else None


def text_length(s: str, size: float) -> float:
    from ..sketch.data import DataError
    from ..sketch.fonts import text_width
    try:
        return text_width(s, size, "sans")
    except (DataError, OSError):
        return len(s) * size * 0.55


def shorten(s: str, size: float, room: float) -> str:
    if text_length(s, size) <= room:
        return s
    while s and text_length(s + "…", size) > room:
        s = s[:-1]
    return s.rstrip() + "…" if s else ""


def caption(lay: Layout, number: str, title: str, artist: str) -> list[Item]:
    """Below the picture as on classic prints: number left, title in the middle, name right."""
    size = max(2.2, min(4.0, lay.w / 90))
    y = lay.y + lay.h + min(max(size * 2, 6), lay.below - 3)
    side = max(text_length(t, size) for t in (number or " ", artist or " "))
    items = [text_item(number, lay.x, y, size),
             text_item(shorten(title, size, lay.w - 2 * side - 8), lay.x + lay.w / 2, y, size, align="center"),
             text_item(shorten(artist, size, lay.w * 0.45), lay.x + lay.w, y, size, align="right")]
    return [i for i in items if i]
