"""Single-line fonts (Hershey): letters as open strokes, drawn once by a pen – no outlines.

The font data is in hershey.json, with the acknowledgement that has to accompany it. It only covers ASCII;
umlauts, accents, ß, € and typographic marks are put together here.
"""
from __future__ import annotations

import json
import unicodedata
from functools import lru_cache
from pathlib import Path

CAP = 21.0               # height of a capital letter in font units
UNIT = 0.72 / CAP        # so that size means the same as in text_size(): capitals are about 0.72 × size

# marks, centred on x = 0; y = 0 is their lower edge, negative is up
MARKS = {
    "\u0308": ([[(x, 0), (x + 1, -1), (x, -2), (x - 1, -1), (x, 0)] for x in (-3.5, 3.5)]),           # ä
    "\u0301": ([[(-1.5, 0), (2, -4)]]), "\u0300": ([[(1.5, 0), (-2, -4)]]),                          # á à
    "\u0302": ([[(-3, 0), (0, -4), (3, 0)]]), "\u030c": ([[(-3, -4), (0, 0), (3, -4)]]),             # â č
    "\u0303": ([[(-4, -1), (-2, -3), (0, -2.4), (2, -1), (4, -3)]]),                                  # ñ
    "\u030a": ([[(0, 0), (1.8, -1), (1.8, -3), (0, -4), (-1.8, -3), (-1.8, -1), (0, 0)]]),            # å
    "\u0304": ([[(-3.5, -1.5), (3.5, -1.5)]]), "\u030b": ([[(-3, 0), (-1, -4)], [(1, 0), (3, -4)]]),   # ā ő
}
CEDILLA = [[(0, 0), (-0.5, 2), (1.5, 3), (1, 5), (-1.5, 5.5)]]
SHARP_S = (-9, 9, [[(-6, 0), (-6, -15), (-5, -18.5), (-3, -20.5), (0, -21), (3, -20), (4.5, -17.5), (4, -14.5),
                    (2, -12.5), (-1, -11.5), (2.5, -10.5), (5, -8.5), (6, -5.5), (5, -2), (2.5, 0), (-0.5, 0),
                    (-2, -1)]])
SAME = {"–": "-", "—": "-", "‐": "-", "−": "-", "‘": "'", "’": "'", "‚": ",", "“": '"', "”": '"', "\u00a0": " ",
        "\u202f": " ", "‹": "<", "›": ">", "´": "'"}
MORE = {"„": (-5, 5, [[(-2, -1), (-3, 3)], [(2, -1), (1, 3)]]), "·": (-5, 5, [[(0, -7), (0.3, -7)]]),
        "…": (-11, 11, [[(-7, -0.3), (-7, 0)], [(0, -0.3), (0, 0)], [(7, -0.3), (7, 0)]]),
        "»": (-8, 8, [[(-5, -11), (-1, -7), (-5, -3)], [(1, -11), (5, -7), (1, -3)]]),
        "«": (-8, 8, [[(-1, -11), (-5, -7), (-1, -3)], [(5, -11), (1, -7), (5, -3)]]),
        "×": (-10, 10, [[(-6, -13), (6, -1)], [(-6, -1), (6, -13)]]),
        "°": (-6, 6, [[(0, -15), (2.5, -16.5), (2.5, -19.5), (0, -21), (-2.5, -19.5), (-2.5, -16.5), (0, -15)]]),
        "€": (-11, 10, [[(8, -18), (5, -20.5), (1, -21), (-3, -19), (-5.5, -15), (-6, -10), (-5, -5), (-2, -1),
                         (2, 0), (5, -0.5), (8, -3)], [(-9, -12.5), (4, -12.5)], [(-9, -8.5), (3, -8.5)]])}

# the Greek font has its letters in alphabetical order at A … X and a … x
GREEK = "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ" + "αβγδεζηθικλμνξοπρστυφχψω"


@lru_cache(maxsize=1)
def _data() -> dict:
    return json.loads((Path(__file__).parent / "hershey.json").read_text(encoding="utf-8"))["fonts"]


def fonts() -> list[str]:
    return list(_data())


@lru_cache(maxsize=4096)
def glyph(font: str, ch: str):
    """(left, right, strokes) in font units; y = 0 is the baseline, up is negative."""
    if font not in _data():
        raise ValueError(f"Unbekannte Einstrich-Schrift {font!r}. Möglich: {', '.join(fonts())}")
    ch = SAME.get(ch, ch)
    if ch in GREEK:                                  # Greek letters work in every font
        font, ch = "griechisch", chr((65 if ch in GREEK[:24] else 97) + GREEK.index(ch) % 24)
    if 32 <= ord(ch) < 127:
        raw = _data()[font][ord(ch) - 32]
        strokes, cur = [], []
        for i in range(2, len(raw), 2):
            if raw[i:i + 2] == " R":
                strokes.append(cur)
                cur = []
            else:
                cur.append((ord(raw[i]) - 82, ord(raw[i + 1]) - 82 - 9))
        return ord(raw[0]) - 82, ord(raw[1]) - 82, [s for s in [*strokes, cur] if s]
    if ch == "ß":
        return SHARP_S
    if ch == "ẞ":
        return glyph(font, "S")
    if ch in MORE:
        return MORE[ch]
    parts = unicodedata.normalize("NFD", ch)
    if len(parts) == 2 and 32 < ord(parts[0]) < 127 and (parts[1] in MARKS or parts[1] == "\u0327"):
        left, right, strokes = glyph(font, parts[0])
        if parts[1] == "\u0327":
            return left, right, strokes + CEDILLA
        if parts[0] in "ij":                              # the mark replaces the dot
            strokes = [s for s in strokes if max(y for _, y in s) > -15]
        xs = [x for s in strokes for x, _ in s]
        cx, top = (min(xs) + max(xs)) / 2, min(y for s in strokes for _, y in s)
        return left, right, strokes + [[(x + cx, y + top - 2.5) for x, y in s] for s in MARKS[parts[1]]]
    return -8, 8, [[(-5, 0), (-5, -14), (5, -14), (5, 0), (-5, 0)]]      # unknown character: a box


def text_width(s: str, size: float, font: str = "sans", spacing: float = 0.0) -> float:
    """Width of the longest line."""
    k = size * UNIT
    return max(sum((g[1] - g[0]) * k + spacing for g in (glyph(font, c) for c in line)) - (spacing if line else 0)
               for line in str(s).split("\n"))


def stroke_paths(s: str, x: float, y: float, size: float, font: str = "sans", align: str = "left",
                 spacing: float = 0.0, leading: float = 1.35) -> list[list[tuple[float, float]]]:
    """Text as open polylines; (x, y) is the start of the baseline of the first line."""
    out, k = [], size * UNIT
    for n, line in enumerate(str(s).split("\n")):
        w = text_width(line, size, font, spacing)
        pen = x - (w / 2 if align == "center" else w if align == "right" else 0)
        base = y + n * size * leading
        for ch in line:
            left, right, strokes = glyph(font, ch)
            for st in strokes:
                pts = [(pen + (px - left) * k, base + py * k) for px, py in st]
                out.append(pts if len(pts) > 1 else [pts[0], (pts[0][0] + 0.2 * k, pts[0][1])])
            pen += (right - left) * k + spacing
    return out
