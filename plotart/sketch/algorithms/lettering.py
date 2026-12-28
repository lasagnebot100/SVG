"""Letters as lines and points: a built-in single-line font, paths cut and sampled, lettering that grows tendrils.

line font    drawn for plotart on a small grid: one pen stroke per line, no font file needed, so it works in the browser
paths        length, position, pieces and even points along a line (what Geomerative does for Processing)
tendrils     curling shoots, an idea from Ricard Marxer's Caligraft, http://www.caligraft.com/ (written from scratch)
"""
from __future__ import annotations

import math
import unicodedata

from ..tools import chaikin, tool

# Every glyph: width, then strokes. Two characters are one point (base 36): x to the right, y down;
# 0 = top of the capitals, 4 = top of the small letters, c = base line, g = descender.
# "~" bends the stroke, "@" bends and closes it.
_BOWL = "@043464686c3c0c08"
_FONT = {
    "A": "8 0c408c 1979", "B": "7 0c00 ~003060663606 ~0636767c3c0c", "C": "8 ~83804000060c4c8c89",
    "D": "8 0c00 ~004080868c4c0c", "E": "7 70000c7c 0656", "F": "7 70000c 0656", "G": "8 ~83804000060c4c8c87 8747",
    "H": "8 000c 808c 0686", "I": "0 000c", "J": "5 ~50595c2c0c09", "K": "7 000c 7007 347c", "L": "6 000c6c",
    "M": "8 0c0048808c", "N": "8 0c008c80", "O": "8 @004080868c4c0c06", "P": "7 0c00 ~003070773707",
    "Q": "8 @004080868c4c0c06 598d", "R": "7 0c00 ~003070773707 377c", "S": "7 ~737030000636767c3c0c09",
    "T": "8 0080 404c", "U": "8 ~00080c4c8c8880", "V": "8 004c80", "W": "a 002c528ca0", "X": "8 008c 800c",
    "Y": "8 004680 464c", "Z": "8 00800c8c",
    "a": f"6 {_BOWL} 646c", "b": f"6 000c {_BOWL}", "c": "6 ~66643404080c3c6c6a", "d": f"6 606c {_BOWL}",
    "e": "6 ~086868643404080c3c6c6a", "f": "5 ~5020232c 0444",
    "g": f"6 {_BOWL} ~646c6g3g0g0e", "h": "6 000c ~08043464686c", "i": "0 040c 0001", "j": "2 ~242e2g0g 2021",
    "k": "5 000c 5409 275c", "l": "2 ~00090c2c", "m": "a 040c ~08042454585c ~585474a4a8ac",
    "n": "6 040c ~08043464686c", "o": f"6 {_BOWL}", "p": f"6 040g {_BOWL}", "q": f"6 646g {_BOWL}",
    "r": "4 040c ~08042444", "s": "5 ~565424040828585c2c0c0a", "t": "5 ~20292c5c 0454",
    "u": "6 ~04080c3c6c6864 646c", "v": "6 043c64", "w": "8 042c456c84", "x": "6 046c 640c", "y": "6 043a 640g",
    "z": "6 04640c6c", "ß": "6 ~0c030030505535 ~35656c3c2c",
    "0": "7 @003070767c3c0c06", "1": "4 03404c", "2": "7 ~03003070750c 0c7c", "3": "7 ~020030606636 ~36767c3c0c0a",
    "4": "7 5c500979", "5": "7 700005 ~0535757c3c0c0a", "6": "7 @053575787c3c0c08 ~60200408", "7": "7 00702c",
    "8": "7 @0030606366360603 @063676797c3c0c09", "9": "7 @0030707477370704 ~74785c1c",
    ".": "0 0b0c", ",": "1 1b0e", ":": "0 0506 0b0c", ";": "1 1516 1b0e", "!": "0 0008 0b0c", "?": "6 ~02003060663639 3b3c",
    "-": "4 0747", "–": "8 0787", "+": "6 0767 343a", "/": "6 600c", "(": "3 ~3003093c", ")": "3 ~0033390c",
    "'": "0 0003", "’": "0 0003", '"': "2 0003 2023", "=": "6 0565 0969", "&": "8 ~8c13105054070c4c87", "·": "0 0607",
    "_": "8 0c8c", "*": "6 313b 1559 5519", "#": "8 212b 616b 0484 0888", "@": "a @3454747779593937 ~7479a9a5a05000060c5c9c",
    "„": "3 1b0e 3b2e", "“": "3 1003 3023", "”": "3 1003 3023", "€": "8 ~83805010060c5c8c89 0555 0858",
    " ": "4", "\t": "g",
}


def _glyph(ch):
    """Width and strokes of a character in grid units."""
    base, *marks = unicodedata.normalize("NFD", ch) if ch not in _FONT else (ch,)
    spec = (_FONT.get(base) or "7 @00707c0c").split()       # an unknown character becomes a rounded box
    width, strokes = int(spec[0], 36), []
    for s in spec[1:]:
        kind, s = (s[0], s[1:]) if s[0] in "~@" else ("", s)
        pts = [(int(s[i], 36), int(s[i + 1], 36)) for i in range(0, len(s), 2)]
        if kind:
            pts = chaikin(pts, 3, closed=kind == "@")
            if kind == "@" and pts[0] != pts[-1]:
                pts.append(pts[0])
        strokes.append([(float(x), float(y)) for x, y in pts])
    top, mid = (1.0 if base.islower() else -2.5), width / 2
    if marks and base == "i":
        strokes = strokes[:1]
    for m in marks:
        strokes += {"\u0308": [[(mid - 1.8, top), (mid - 1.8, top + 0.8)], [(mid + 1.8, top), (mid + 1.8, top + 0.8)]],
                    "\u0301": [[(mid - 0.8, top + 1.2), (mid + 1.2, top - 0.6)]],
                    "\u0300": [[(mid + 0.8, top + 1.2), (mid - 1.2, top - 0.6)]],
                    "\u0302": [[(mid - 1.6, top + 1.2), (mid, top - 0.4), (mid + 1.6, top + 1.2)]]}.get(m, [])
    return width, strokes


@tool("Werkzeuge")
def line_text(s, x, y, size=40, align="left", spacing=1.0, line_height=1.5):
    """Text in einer eingebauten Linienschrift → Liste offener Linienzüge, ein Strich je Linie.

    Ideal für Plotter und Gravur und auch im Browser verfügbar, weil keine Schriftdatei nötig ist.
    (x, y): Grundlinie, align: "left", "center", "right", spacing: Abstand der Buchstaben, \\n: neue Zeile.
    """
    if size <= 0:
        raise ValueError("line_text(): size muss größer als 0 sein")
    k, gap, out = size * 0.72 / 12, 2.8 * spacing, []
    for row, line in enumerate(str(s).split("\n")):
        glyphs = [_glyph(ch) for ch in unicodedata.normalize("NFC", line)]
        width = sum(w + gap for w, _ in glyphs) - (gap if glyphs else 0)
        cx = -width / 2 if align == "center" else -width if align == "right" else 0.0
        base = y + row * size * line_height
        for w, strokes in glyphs:
            out += [[(x + (cx + px) * k, base + (py - 12) * k) for px, py in st] for st in strokes]
            cx += w + gap
    return out


# ---------------------------------------------------------------------------- paths
def _measure(points, closed):
    pts = [(float(p[0]), float(p[1])) for p in points]
    if closed and pts and pts[0] != pts[-1]:
        pts.append(pts[0])
    pts = [p for i, p in enumerate(pts) if not i or p != pts[i - 1]]
    if not pts:
        raise ValueError("Der Pfad hat keine Punkte")
    dist = [0.0]
    for a, b in zip(pts, pts[1:]):
        dist.append(dist[-1] + math.dist(a, b))
    return pts, dist


def _locate(pts, dist, d):
    """Point and direction at distance d from the start."""
    if len(pts) < 2:
        return (*pts[0], 0.0)
    lo, hi = 0, len(dist) - 2
    while lo < hi:
        m = (lo + hi + 1) // 2
        lo, hi = (m, hi) if dist[m] <= d else (lo, m - 1)
    (ax, ay), (bx, by) = pts[lo], pts[lo + 1]
    t = (d - dist[lo]) / (dist[lo + 1] - dist[lo])
    return ax + (bx - ax) * t, ay + (by - ay) * t, math.atan2(by - ay, bx - ax)


@tool("Werkzeuge")
def path_length(points, closed=False):
    """Länge einer Linie aus Punkten; closed=True zählt den Weg zurück zum Anfang mit."""
    return _measure(points, closed)[1][-1]


@tool("Werkzeuge")
def path_at(points, t, closed=False):
    """Stelle auf einer Linie → (x, y, Richtung); t = 0 … 1 nach Länge, z. B. für Dinge, die einem Pfad folgen."""
    pts, dist = _measure(points, closed)
    return _locate(pts, dist, (t % 1.0 if closed else min(max(t, 0.0), 1.0)) * dist[-1])


@tool("Werkzeuge")
def path_part(points, a, b, closed=False):
    """Stück einer Linie von a bis b (0 … 1 nach Länge) → Punkte. path_part(linie, 0, t) zeichnet sie nach und nach."""
    pts, dist = _measure(points, closed)
    a, b = (min(max(v, 0.0), 1.0) * dist[-1] for v in (min(a, b), max(a, b)))
    if b - a <= 1e-12:
        return []
    inner = [p for p, d in zip(pts, dist) if a < d < b]
    return [_locate(pts, dist, a)[:2], *inner, _locate(pts, dist, b)[:2]]


@tool("Werkzeuge")
def path_points(points, spacing=None, count=None, closed=False):
    """Gleichmäßig verteilte Punkte auf einer Linie → Liste (x, y, Richtung). spacing: Abstand oder count: Anzahl."""
    pts, dist = _measure(points, closed)
    total = dist[-1]
    if count is None:
        if not spacing or spacing <= 0:
            raise ValueError("path_points(): spacing (Abstand) oder count (Anzahl) angeben")
        count = max(1, round(total / spacing)) + (not closed)
    count = max(1, int(count))
    if total == 0:
        return [(*pts[0], 0.0)]
    step = total / (count if closed else max(1, count - 1))
    return [_locate(pts, dist, min(i * step, total)) for i in range(count)]


@tool("Wachstum", needs_rng=True)
def tendrils(points, length=60, curl=1.0, branches=2, spread=0.5, rng=None):
    """Lässt aus Punkten (x, y, Richtung) eingerollte Ranken wachsen → Liste (linie, stufe).

    points: z. B. von text_points() oder path_points(). length: Länge der ersten Ranken, curl: wie stark sie sich
    einrollen, branches: Zahl der Verzweigungs-Stufen, spread: Streuung. stufe 0 = Haupttrieb, höher = feiner.
    """
    if length <= 0:
        raise ValueError("tendrils(): length muss größer als 0 sein")
    out = []
    todo = [(p[0], p[1], (p[2] if len(p) > 2 else 0.0) - math.pi / 2, length * rng.uniform(0.5, 1.2), 0,
             rng.choice((-1, 1))) for p in points]
    while todo:
        x, y, a, size, level, side = todo.pop()
        a += rng.gauss(0, spread)
        n, line = max(6, int(size / 2)), [(x, y)]
        h, turn, wobble = size / n, side * curl * rng.uniform(0.7, 1.4), rng.uniform(0, math.tau)
        for i in range(n):
            u = (i + 1) / n                                  # tighter and tighter towards the tip, like a fern
            a += (turn * (0.4 + 9 * u ** 3) + 0.5 * spread * math.sin(wobble + 5 * u)) / n * 1.6
            x, y = x + math.cos(a) * h, y + math.sin(a) * h
            line.append((x, y))
            if level < branches and i > 1 and u < 0.75 and rng.random() < 2.2 / n:
                todo.append((x, y, a - side * 0.7, size * rng.uniform(0.4, 0.65), level + 1, -side))
        out.append((line, level))
    return out[::-1]
