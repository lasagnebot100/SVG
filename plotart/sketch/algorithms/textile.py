"""Woven, stitched and laid patterns (pure Python).

weave()         drawdown of a weave: which thread lies on top at every crossing
thread_colors() colour order of a warp or weft, e.g. a tartan sett
sashiko()       traditional Japanese stitch patterns as lines
dashes()        cuts any line into stitches
brick_layout()  running bond, herringbone and basket weave

Asanoha is the triangular tiling with every triangle joined to its centre, shippo are overlapping circles, seigaiha
are arcs hidden behind the rows in front of them, hitomezashi flips every stitch line at random.
"""
from __future__ import annotations

import math
import random as _random

from ..tools import tool

WEAVES = ("leinwand", "koeper", "fischgrat", "korb", "atlas")


@tool("Muster")
def weave(cols, rows, pattern="leinwand"):
    """Gewebebindung → rows Listen mit cols Werten: True, wo der senkrechte Faden (Kette) oben liegt.

    pattern: "leinwand", "koeper", "fischgrat", "korb", "atlas" oder eine eigene Vorlage wie ["XX..", ".XX."],
    die sich wiederholt (X = Kette oben).
    """
    cols, rows = int(cols), int(rows)
    if isinstance(pattern, str):
        rules = {"leinwand": lambda x, y: (x + y) % 2 == 0,
                 "koeper": lambda x, y: (x - y) % 4 < 2,
                 "fischgrat": lambda x, y: ((x % 16 if x % 16 < 8 else 15 - x % 16) - y) % 4 < 2,
                 "korb": lambda x, y: (x // 2 + y // 2) % 2 == 0,
                 "atlas": lambda x, y: (x - 2 * y) % 5 != 0}
        if pattern not in rules:
            raise ValueError(f"weave(): pattern ist eine Vorlage oder eines von {', '.join(WEAVES)}")
        up = rules[pattern]
    else:
        plan = [[c in ("X", "x", 1, True) for c in row] for row in pattern]
        if not plan or not all(plan):
            raise ValueError("weave(): Die eigene Vorlage braucht mindestens eine Zeile mit Zeichen")

        def up(x, y):
            row = plan[y % len(plan)]
            return row[x % len(row)]
    return [[up(x, y) for x in range(cols)] for y in range(rows)]


@tool("Muster")
def thread_colors(sett, n, mirror=True):
    """Farbe jedes Fadens aus einer Farbfolge → Liste mit n Farben, z. B. thread_colors([("navy", 8), ("gold", 2)], 90).

    mirror=True spiegelt die Folge an ihren beiden Enden, wie bei Schottenkaros.
    """
    sett = [(c, int(k)) for c, k in sett if int(k) > 0]
    if not sett:
        raise ValueError("thread_colors(): sett braucht mindestens ein Paar (farbe, fäden)")
    order = sett + (sett[-2:0:-1] if mirror else [])         # the first and last stripe are the pivots
    line = [c for c, k in order for _ in range(k)]
    return [line[i % len(line)] for i in range(int(n))]


@tool("Muster", needs_rng=True)
def sashiko(pattern="hanfblatt", w=800, h=800, size=80, rng=None):
    """Japanisches Stickmuster als Linien → [[(x, y), …], …] innerhalb von w × h; Stiche macht dashes().

    pattern: "hanfblatt" (Asanoha), "muenzen" (Shippo), "wellen" (Seigaiha) oder "zufall" (Hitomezashi, fertige Stiche).
    """
    if min(w, h, size) <= 0:
        raise ValueError("sashiko(): w, h und size müssen größer als 0 sein")
    rng = rng or _random.Random(1)
    raw = []
    if pattern == "hanfblatt":
        tall = size * math.sqrt(3) / 2
        for j in range(int(h / tall) + 2):
            for i in range(-1, int(w / size) + 2):
                a = ((i + j % 2 / 2) * size, j * tall)
                b, c = (a[0] + size, a[1]), (a[0] + size / 2, a[1] + tall)
                d = (c[0] + size, c[1])
                raw += [[a, b], [a, c], [b, c]]
                for tri in ((a, b, c), (b, d, c)):
                    mid = (sum(p[0] for p in tri) / 3, sum(p[1] for p in tri) / 3)
                    raw += [[p, mid] for p in tri]
    elif pattern == "muenzen":
        r = size / math.sqrt(2)
        for j in range(-1, int(h / size) + 3):
            for i in range(-1, int(w / size) + 3):
                raw.append(_arc(i * size, j * size, r, 0, math.tau, 48))
    elif pattern == "wellen":
        r = size / 2
        for j in range(int(2 * h / r) + 4):
            for i in range(-1, int(w / size) + 2):
                cx, cy = (i + j % 2 / 2) * size, j * r / 2
                front = ((cx - r, cy + r / 2), (cx + r, cy + r / 2), (cx, cy + r))
                for ring in (1.0, 0.75, 0.5, 0.25):
                    run = []
                    for p in _arc(cx, cy, r * ring, math.pi, math.tau, 40):
                        if all(math.dist(p, f) >= r - 1e-9 for f in front):
                            run.append(p)
                        elif run:
                            raw.append(run)
                            run = []
                    raw.append(run)
    elif pattern == "zufall":
        for x in range(int(w / size) + 1):
            for y in range(rng.randrange(2), int(h / size) + 1, 2):
                raw.append([(x * size, y * size), (x * size, (y + 1) * size)])
        for y in range(int(h / size) + 1):
            for x in range(rng.randrange(2), int(w / size) + 1, 2):
                raw.append([(x * size, y * size), ((x + 1) * size, y * size)])
    else:
        raise ValueError('sashiko(): pattern ist "hanfblatt", "muenzen", "wellen" oder "zufall"')
    return [part for line in raw if len(line) > 1 for part in clip_line(line, w, h)]


def _arc(cx, cy, r, a, b, n):
    return [(cx + r * math.cos(a + (b - a) * k / n), cy + r * math.sin(a + (b - a) * k / n)) for k in range(n + 1)]


def clip_line(points, w, h):
    """The parts of a polyline inside the rectangle 0 … w, 0 … h (Liang-Barsky per segment)."""
    out, run = [], []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        dx, dy, lo, hi = x1 - x0, y1 - y0, 0.0, 1.0
        for p, q in ((-dx, x0), (dx, w - x0), (-dy, y0), (dy, h - y0)):
            if abs(p) < 1e-12:
                if q < 0:
                    lo = 2.0
            elif p < 0:
                lo = max(lo, q / p)
            else:
                hi = min(hi, q / p)
        if lo >= hi:
            if run:
                out.append(run)
            run = []
            continue
        if lo > 0 and run:
            out.append(run)
            run = []
        run = run or [(x0 + dx * lo, y0 + dy * lo)]
        run.append((x0 + dx * hi, y0 + dy * hi))
        if hi < 1:
            out.append(run)
            run = []
    return out + ([run] if run else [])


@tool("Werkzeuge")
def dashes(points, dash=10, gap=6, offset=0.0):
    """Zerlegt eine Linie in Striche oder Stiche → [[(x, y), …], …]; offset verschiebt sie entlang der Linie."""
    if dash <= 0 or gap < 0:
        raise ValueError("dashes(): dash muss größer als 0 sein, gap mindestens 0")
    period = dash + gap
    pos, out, run = offset % period, [], []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        long, done = math.hypot(x1 - x0, y1 - y0), 0.0
        while long - done > 1e-9:
            on = pos < dash - 1e-9
            step = min(long - done, (dash if on else period) - pos)
            if on:
                a, b = done / long, (done + step) / long
                run = run or [(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a)]
                run.append((x0 + (x1 - x0) * b, y0 + (y1 - y0) * b))
            done += step
            pos += step
            if on and pos >= dash - 1e-9 and gap > 0:
                out.append(run)
                run = []
            if pos >= period - 1e-9:
                pos = 0.0
    return out + ([run] if run else [])


@tool("Muster")
def brick_layout(w, h, long=80, short=40, pattern="laeufer"):
    """Lückenloser Verband aus Ziegeln oder Dielen → Liste von (x, y, breite, höhe).

    pattern: "laeufer" (halb versetzt), "fischgrat" oder "korb"; bei den letzten beiden wird long auf ein
    Vielfaches von short gerundet. Die Steine am Rand ragen über w × h hinaus.
    """
    if min(w, h, long, short) <= 0:
        raise ValueError("brick_layout(): alle Maße müssen größer als 0 sein")
    k, s = max(1, round(long / short)), short
    cols, rows = math.ceil(w / s), math.ceil(h / s)
    if pattern == "laeufer":
        return [((i - j % 2 / 2) * long, j * s, long, s) for j in range(rows) for i in range(math.ceil(w / long) + j % 2)]
    if pattern == "fischgrat":
        flat = [(x, y, k, 1) for y in range(rows) for x in range(y % (2 * k) - 2 * k, cols, 2 * k) if x + k > 0]
        up = [(x, y, 1, k) for x in range(cols) for y in range((x + 1) % (2 * k) - 2 * k, rows, 2 * k) if y + k > 0]
        cells = flat + up
    elif pattern == "korb":
        cells = [(a * k + (i if (a + b) % 2 else 0), b * k + (0 if (a + b) % 2 else i),
                  1 if (a + b) % 2 else k, k if (a + b) % 2 else 1)
                 for a in range(math.ceil(cols / k)) for b in range(math.ceil(rows / k)) for i in range(k)]
    else:
        raise ValueError('brick_layout(): pattern ist "laeufer", "fischgrat" oder "korb"')
    return [(x * s, y * s, a * s, b * s) for x, y, a, b in cells]
