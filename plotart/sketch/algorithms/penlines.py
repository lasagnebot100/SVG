"""Line styles for pen drawings (pure Python): everything comes back as polylines, one pen stroke each.

line_band()      parallel lines that follow a path like a wide ribbon, with true arcs in the bends
loop_path()      a random closed way through all fields of a grid
cloth_lines()    parallel lines pushed together into folds, like draped cloth
bow_hatch()      curved hatching inside a shape, joined to one long zigzag
multi_truchet()  Truchet arcs in tiles of several sizes; the line distance is the same everywhere
nest_polygon()   a convex polygon again and again inside itself
clip_lines()     cuts lines at a shape: keep the inside or the outside

multi_truchet() uses the idea of multi-scale Truchet patterns (Christopher Carlson, Bridges 2018), drawn with
lines: in every tile two quarter discs of full tile size lie over each other. All of them meet the edge of a
tile at the same places, so lines go on from tile to tile, whatever the turn or the size.
"""
from __future__ import annotations

import math
import random as _random

from ...noise import Perlin
from ..fills import _Inside, clip_inside, passable, step_inside
from ..geometry2d import _rings_any
from ..tools import _clip_halfplane, tool
from .patterns import join_paths


# ---------------------------------------------------------------------------- ribbons
@tool("Stiftlinien")
def line_band(points, width, lines=12, radius=None, closed=False, detail=6.0):
    """Band aus parallelen Linien entlang eines Wegs → Liste von Linien, von links nach rechts.

    points: Ecken des Wegs. width: Abstand der äußersten Linien. radius: Rundung der Mittellinie in den Ecken,
    ohne Angabe width / 2: Dann drehen sich die Linien um einen Punkt. closed=True schließt das Band.
    Eine Kehre braucht zwei Ecken im Abstand width. detail: Winkel in Grad je Kurvenstück.
    """
    lines, r0 = int(lines), width / 2 if radius is None else float(radius)
    if lines < 1 or width < 0 or r0 < 0 or detail <= 0:
        raise ValueError("line_band(): lines mindestens 1, width und radius nicht negativ, detail größer als 0")
    pts = []
    for p in points:
        if not pts or math.dist(pts[-1], p) > 1e-9:
            pts.append((float(p[0]), float(p[1])))
    if closed and len(pts) > 1 and math.dist(pts[0], pts[-1]) < 1e-9:
        pts.pop()
    if len(pts) < (3 if closed else 2):
        raise ValueError("line_band(): Der Weg braucht mindestens zwei Punkte, geschlossen drei")
    n = len(pts)
    legs = [(pts[i], pts[(i + 1) % n]) for i in range(n if closed else n - 1)]
    dirs = [((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)) for a, b in legs]
    long = [math.dist(a, b) for a, b in legs]
    corners = []                                              # (corner, direction before, after, turn, radius)
    for i in range(0 if closed else 1, n if closed else n - 1):
        d, e = dirs[i - 1], dirs[i % len(dirs)]
        turn = math.atan2(d[0] * e[1] - d[1] * e[0], d[0] * e[0] + d[1] * e[1])
        if abs(turn) > math.pi - 1e-6:
            raise ValueError("line_band(): Der Weg kehrt in einem Punkt um. Eine Kehre braucht zwei Ecken")
        if abs(turn) < 1e-9:
            continue
        # a bend may use half of a leg, or all of it at the open ends
        room = min(long[i - 1] * (1 if not closed and i == 1 else 0.5), long[i % len(long)] * (1 if not closed and i == n - 2 else 0.5))
        corners.append((pts[i], d, e, turn, min(r0, room / math.tan(abs(turn) / 2))))
    out = []
    for k in range(lines):
        o = 0.0 if lines == 1 else width * (k / (lines - 1) - 0.5)
        path = [] if closed else [(pts[0][0] - dirs[0][1] * o, pts[0][1] + dirs[0][0] * o)]
        for (x, y), d, e, turn, r in corners:
            side = 1 if turn > 0 else -1
            own, half = r - side * o, turn / 2
            if own <= 1e-9:                                   # inside of a tight bend: the lines simply meet
                mx, my = -d[1] - e[1], d[0] + e[0]
                f = o / math.cos(half) / math.hypot(mx, my)
                path.append((x + mx * f, y + my * f))
                continue
            back = r * math.tan(abs(half))
            cx, cy = x - d[0] * back - d[1] * r * side, y - d[1] * back + d[0] * r * side
            a0 = math.atan2(-d[0] * side, d[1] * side)
            steps = max(2, math.ceil(abs(math.degrees(turn)) / detail))
            path += [(cx + own * math.cos(a0 + turn * j / steps), cy + own * math.sin(a0 + turn * j / steps))
                     for j in range(steps + 1)]
        if closed:
            path.append(path[0])
        else:
            path.append((pts[-1][0] - dirs[-1][1] * o, pts[-1][1] + dirs[-1][0] * o))
        out.append(path)
    return out


@tool("Stiftlinien", needs_rng=True)
def loop_path(cols, rows, rng=None):
    """Geschlossener Zufallsweg, der jedes Feld eines Rasters genau einmal besucht → Ecken [(spalte, zeile), …].

    cols und rows müssen gerade sein. Mit line_band(weg, 1, closed=True) wird daraus ein Schleifenband.
    """
    cols, rows = int(cols), int(rows)
    if cols < 2 or rows < 2 or cols % 2 or rows % 2:
        raise ValueError("loop_path(): cols und rows müssen gerade und mindestens 2 sein")
    rng = rng or _random.Random(1)
    # a random tree on a grid half as fine; the way once around it is the loop
    start = (rng.randrange(cols // 2), rng.randrange(rows // 2))
    tree, seen, stack = set(), {start}, [start]
    while stack:
        x, y = stack[-1]
        near = [(x + i, y + j) for i, j in ((1, 0), (0, 1), (-1, 0), (0, -1))
                if 0 <= x + i < cols // 2 and 0 <= y + j < rows // 2 and (x + i, y + j) not in seen]
        if not near:
            stack.pop()
            continue
        spot = rng.choice(near)
        tree |= {((x, y), spot), (spot, (x, y))}
        seen.add(spot)
        stack.append(spot)

    def follow(x, y):                                        # always keep the tree on the right-hand side
        cx, cy, right, low = x // 2, y // 2, x % 2, y % 2
        if not low:
            if right:
                return (x + 1, y) if ((cx, cy), (cx + 1, cy)) in tree else (x, y + 1)
            return (x, y - 1) if ((cx, cy), (cx, cy - 1)) in tree else (x + 1, y)
        if right:
            return (x, y + 1) if ((cx, cy), (cx, cy + 1)) in tree else (x - 1, y)
        return (x - 1, y) if ((cx, cy), (cx - 1, cy)) in tree else (x, y - 1)

    way = [(0, 0)]
    while (spot := follow(*way[-1])) != (0, 0):
        way.append(spot)
    n = len(way)
    return [p for i, p in enumerate(way) if (way[i - 1][0] + way[(i + 1) % n][0], way[i - 1][1] + way[(i + 1) % n][1])
            != (2 * p[0], 2 * p[1])]


# ---------------------------------------------------------------------------- cloth
@tool("Stiftlinien", needs_rng=True)
def cloth_lines(w, h, lines=120, depth=1.0, size=0.25, angle=-0.6, stretch=4.0, drift=0.0, cut=True, seed=None,
                step=None, rng=None):
    """Faltenwurf: waagrechte Linien, die sich zu Falten zusammenschieben → Liste von Linien in w × h.

    depth: Tiefe der Falten (ab etwa 1 schlagen sie übereinander), size: Breite einer Falte im Verhältnis zu h,
    angle: Richtung der Falten im Bogenmaß, stretch: wie lang sie im Verhältnis zur Breite sind.
    Mehrere Stifte: gleicher seed, drift je Stift ein wenig anders (z. B. 0, 0.05, 0.1), dann schillert der Stoff.
    cut=True schneidet am Rechteck ab, cut=False zeigt den welligen Saum. Für senkrechte Linien x und y tauschen.
    """
    lines = int(lines)
    if min(w, h, lines, size, stretch) <= 0:
        raise ValueError("cloth_lines(): w, h, lines, size und stretch müssen größer als 0 sein")
    noise = Perlin((rng or _random.Random(1)).randrange(2 ** 31) if seed is None else int(seed)).noise2
    fold, ca, sa = size * h, math.cos(angle), math.sin(angle)
    push, n = depth * fold * 0.55, max(2, math.ceil(w / (step or w / 260)))

    def shift(x, y):
        u, v = (x * ca + y * sa) / fold / stretch, (y * ca - x * sa) / fold
        v += 1.1 * noise(u * 0.9 + 31.7, v * 0.22 + 5.3)                   # folds bend and run into each other
        a = noise(u + 7.1, v + drift)
        b = noise(u * 1.9 + 53.2, v * 2.1 + 11.9 + drift)
        return push * (1.5 * a + 0.45 * b)

    gap, extra = h / lines, math.ceil(push * 1.6 * lines / h) if cut else 0
    out = []
    for r in range(-extra, lines + extra):
        y, row = (r + 0.5) * gap, []
        for i in range(n + 1):
            x = w * i / n
            row.append((x, y + shift(x, y)))
        out += _between(row, 0.0, h) if cut else [row]
    return out


def _between(row, y0, y1):
    """The parts of a line with y0 <= y <= y1."""
    out, cur = [], []
    for a, b in zip(row, row[1:]):
        t0, t1, dy = 0.0, 1.0, b[1] - a[1]
        if dy:
            lo, hi = sorted(((y0 - a[1]) / dy, (y1 - a[1]) / dy))
            t0, t1 = max(t0, lo), min(t1, hi)
        elif not y0 <= a[1] <= y1:
            t1 = -1.0
        if t0 >= t1:
            if cur:
                out.append(cur)
                cur = []
            continue
        if not cur:
            cur = [(a[0] + (b[0] - a[0]) * t0, a[1] + dy * t0)]
        cur.append((a[0] + (b[0] - a[0]) * t1, a[1] + dy * t1))
        if t1 < 1:
            out.append(cur)
            cur = []
    return out + [cur] if cur else out


# ---------------------------------------------------------------------------- curved hatching
@tool("Stiftlinien", needs_rng=True)
def bow_hatch(shape, spacing=4.0, bend=0.4, angle=0.0, join="zickzack", ragged=0.0, box=None, rng=None):
    """Bogenschraffur: füllt eine Form mit gebogenen Linien, die an den Enden verbunden sind.

    shape: Punktliste, Ringe (Löcher bleiben frei) oder Funktion (x, y) → wahr/falsch; dann ist box=(x0, y0, x1, y1) nötig.
    spacing: Abstand, eine Zahl oder (Anfang, Ende) für einen Verlauf quer zu den Linien.
    bend: Wölbung (0 = gerade, negativ = andere Seite), angle: Richtung im Bogenmaß.
    join: "zickzack" (spitze Enden), "kante" (jede Linie bis zum Rand, dann ein Stück am Rand entlang) oder "" (einzeln).
    ragged: lässt die Enden unregelmäßig überstehen (in Abständen). → Liste von Linien.
    """
    first, last = spacing if isinstance(spacing, (tuple, list)) else (spacing, spacing)
    if not (first > 0 and last > 0):
        raise ValueError("bow_hatch(): spacing muss größer als 0 sein")
    if join not in ("zickzack", "kante", "", None):
        raise ValueError('bow_hatch(): join ist "zickzack", "kante" oder "" (nicht verbinden)')
    rng = rng or _random.Random(1)
    if callable(shape):
        if box is None:
            raise ValueError("bow_hatch(): Bei einer Funktion ist box=(x0, y0, x1, y1) nötig")
        x0, y0, x1, y1 = box
        frame = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        outline = _Inside([frame])

        def pieces(path):
            return [q for part in clip_inside(path, outline) for q in _where(part, shape)]

        def free(tip, before, start, after):
            a, b = step_inside(tip, before, first / 4), step_inside(start, after, first / 4)
            return all(shape(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (0.25, 0.5, 0.75))
    else:
        rings = _rings_any(shape)
        if not rings:
            return []
        frame, outline = [p for r in rings for p in r], _Inside(rings)

        def pieces(path):
            return clip_inside(path, outline)

        def free(tip, before, start, after):
            return passable(outline, tip, before, start, after, first / 4)
    ca, sa = math.cos(angle), math.sin(angle)
    turned = [(x * ca + y * sa, y * ca - x * sa) for x, y in frame]
    u0, u1 = min(p[0] for p in turned), max(p[0] for p in turned)
    v0, v1 = min(p[1] for p in turned), max(p[1] for p in turned)
    mid, half = (u0 + u1) / 2, max((u1 - u0) / 2, 1e-9)
    n = max(2, min(400, math.ceil(2 * half / max(min(first, last), half / 60)))) if bend or callable(shape) else 1
    sag = [(mid + half * (2 * i / n - 1), -bend * half * (2 * i / n - 1) ** 2) for i in range(n + 1)]
    v, end = v0 - max(0.0, -bend * half), v1 + max(0.0, bend * half)
    done, active = [], []                                    # active: (stroke, tip at the far end?, points of its last line)
    v += first / 2
    while v < end:
        part = min(1.0, max(0.0, (v - v0) / (v1 - v0 or 1.0)))
        gap = first + (last - first) * part
        row = pieces([(u * ca - (v + s) * sa, u * sa + (v + s) * ca) for u, s in sag])
        if ragged:
            row = [_longer(p, ragged * gap * rng.random(), ragged * gap * rng.random()) for p in row]
        if not join:
            done += row
        else:
            links = sorted((math.dist(stroke[-1], piece[-1 if far else 0]), i, j)
                           for i, (stroke, far, _size) in enumerate(active) for j, piece in enumerate(row))
            took, used = {}, set()
            for d, i, j in links:
                reach = (4 + 2 * ragged) * gap
                if d > reach or i in used or j in took:
                    continue
                stroke, far, _size = active[i]
                if ragged or free(stroke[-1], stroke[-2], *(row[j][:-3:-1] if far else row[j][:2])):
                    took[j] = i
                    used.add(i)
            done += [s for i, (s, _far, _size) in enumerate(active) if i not in used]
            following = []
            for j, piece in enumerate(row):
                if j in took:
                    stroke, far, size = active[took[j]]
                    piece = piece[::-1] if far else piece
                    if join == "zickzack":                   # both lines end in one point, halfway between them
                        tip = ((stroke[-1][0] + piece[0][0]) / 2, (stroke[-1][1] + piece[0][1]) / 2)
                        stroke = stroke[:-size] + _lean(stroke[-size:][::-1], tip)[::-1]
                        following.append((stroke + _lean(piece, tip)[1:], not far, len(piece)))
                    else:
                        following.append((stroke + piece, not far, len(piece)))
                else:
                    following.append((piece, True, len(piece)))
            active = following
        v += gap
    return done + [s for s, _far, _size in active]


def _where(path, test):
    """The parts of a polyline at which test(x, y) is true; the ends are found by halving."""
    def edge(a, b):                                          # a inside, b outside
        for _ in range(12):
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            a, b = (m, b) if test(*m) else (a, m)
        return a

    out, cur, was = [], [], None
    for p in path:
        now = bool(test(*p))
        if now:
            if was is not None and not cur:
                cur = [edge(p, was)]
            cur.append(p)
        elif cur:
            out.append(cur + [edge(cur[-1], p)])
            cur = []
        was = p
    if cur:
        out.append(cur)
    return [q for q in out if len(q) > 1 and math.dist(q[0], q[-1]) > 1e-9]


def _lean(piece, tip):
    """Moves the first point to tip and the others less and less, so that the whole line leans towards it."""
    dx, dy, n = tip[0] - piece[0][0], tip[1] - piece[0][1], len(piece) - 1
    return [(x + dx * (1 - i / n), y + dy * (1 - i / n)) for i, (x, y) in enumerate(piece)]


def _longer(path, a, b):
    def beyond(p, q, d):                                     # from q through p, d further
        n = math.dist(p, q) or 1.0
        return p[0] + (p[0] - q[0]) / n * d, p[1] + (p[1] - q[1]) / n * d
    return [beyond(path[0], path[1], a), *path, beyond(path[-1], path[-2], b)]


# ---------------------------------------------------------------------------- Truchet in several sizes
@tool("Stiftlinien", needs_rng=True)
def multi_truchet(cols, rows, cell=160.0, levels=3, lines=4, split=0.5, caps=False, x0=0.0, y0=0.0, rng=None):
    """Truchet-Bögen in mehreren Größen, überall mit gleichem Linienabstand → Liste langer, verbundener Linien.

    cell: größte Kachel. levels: Zahl der Größen, jede halb so groß wie die vorige. lines: Linien je kleinster Kachel
    (gerade Zahl), der Abstand ist also cell / 2^(levels-1) / lines. split: Wahrscheinlichkeit, eine Kachel zu teilen,
    als Zahl oder Funktion (x, y) → 0 … 1. caps=True schließt den Rand mit Halbkreisen, wie eine Wolke.
    """
    cols, rows, levels, lines = int(cols), int(rows), int(levels), int(lines)
    if min(cols, rows, levels) < 1 or lines < 2 or lines % 2 or cell <= 0:
        raise ValueError("multi_truchet(): cols, rows, levels mindestens 1, lines gerade und mindestens 2")
    if levels > 8:
        raise ValueError("multi_truchet(): höchstens 8 Größen")
    rng = rng or _random.Random(1)
    big = 2 * lines * 2 ** (levels - 1)                      # everything in units of half a line distance
    unit, small = cell / big, 2 * lines
    out = []

    def arc(cx, cy, r, a, b):
        n = max(2, math.ceil((b - a) * math.sqrt(r) * 1.6))
        out.append([(cx + r * math.cos(a + (b - a) * i / n), cy + r * math.sin(a + (b - a) * i / n)) for i in range(n + 1)])

    def tile(x, y, s):
        if s > small:
            here = split(x0 + (x + s / 2) * unit, y0 + (y + s / 2) * unit) if callable(split) else split
            if rng.random() < here:
                for i in (0, 1):
                    for j in (0, 1):
                        tile(x + i * s // 2, y + j * s // 2, s // 2)
                return
        turn = rng.randrange(4)                              # which corner has the disc on top
        cx, cy = [(x, y), (x + s, y), (x + s, y + s), (x, y + s)][turn]
        ox, oy, a = 2 * x + s - cx, 2 * y + s - cy, turn * math.pi / 2
        for r in range(1, s, 2):
            arc(cx, cy, r, a, a + math.pi / 2)
            q = (r * r + s * s) / (2 * r * s) / math.sqrt(2)       # below: hidden where the upper disc lies
            b = a + math.pi
            if q >= 1:
                arc(ox, oy, r, b, b + math.pi / 2)
            else:
                hide = math.acos(q)
                arc(ox, oy, r, b, b + math.pi / 4 - hide)
                arc(ox, oy, r, b + math.pi / 4 + hide, b + math.pi / 2)
        if caps:
            for on_edge, mx, my, start in ((y == 0, x + s / 2, y, math.pi), (x + s == cols * big, x + s, y + s / 2, -math.pi / 2),
                                           (y + s == rows * big, x + s / 2, y + s, 0.0), (x == 0, x, y + s / 2, math.pi / 2)):
                if on_edge:
                    for r in range(1, s // 2, 2):
                        arc(mx, my, r, start, start + math.pi)

    for j in range(rows):
        for i in range(cols):
            tile(i * big, j * big, big)
    return [[(x0 + x * unit, y0 + y * unit) for x, y in p] for p in join_paths(out, 0.25)]


# ---------------------------------------------------------------------------- polygons in polygons
@tool("Stiftlinien")
def nest_polygon(poly, spacing, inset=0.0, rings=None, spiral=False):
    """Vieleck, das sich nach innen wiederholt → Liste geschlossener Linien (nur für Formen ohne einspringende Ecken).

    spacing: Abstand der Linien, inset: Abstand der ersten vom Rand, rings: höchstens so viele.
    spiral=True verbindet alles zu einem einzigen Strich. Für beliebige Formen: fill_lines(form, "konturen").
    """
    pts = [(float(x), float(y)) for x, y in poly]
    if len(pts) > 1 and math.dist(pts[0], pts[-1]) < 1e-9:
        pts.pop()
    if len(pts) < 3 or spacing <= 0 or inset < 0:
        raise ValueError("nest_polygon(): mindestens drei Punkte, spacing größer als 0, inset nicht negativ")
    n = len(pts)
    area = sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(n))
    if area < 0:
        pts.reverse()
    sides = []
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        d, e = math.hypot(bx - ax, by - ay), math.hypot(cx - bx, cy - by)
        if d < 1e-9:
            continue
        if (bx - ax) * (cy - by) - (by - ay) * (cx - bx) < -1e-6 * d * max(e, 1e-9):
            raise ValueError('nest_polygon(): Die Form hat einspringende Ecken. Dafür gibt es fill_lines(form, "konturen")')
        nx, ny = (by - ay) / d, (ax - bx) / d
        sides.append((nx, ny, nx * ax + ny * ay))
    out, k = [], 0
    while rings is None or k < rings:
        ring, d = pts, inset + k * spacing
        for nx, ny, c in sides:
            ring = _clip_halfplane(ring, nx, ny, c - d)
            if len(ring) < 3:
                break
        clean = [p for i, p in enumerate(ring) if math.dist(p, ring[i - 1]) > 1e-6]
        if len(clean) < 3:
            break
        out.append(clean + [clean[0]])
        k += 1
    return [[p for ring in out for p in ring]] if spiral and out else out


# ---------------------------------------------------------------------------- cutting
@tool("Stiftlinien")
def clip_lines(lines, shape, keep="innen"):
    """Schneidet Linien an einer Form ab → Linien. shape: Punktliste oder Ringe, keep: "innen" oder "aussen"."""
    if keep not in ("innen", "aussen"):
        raise ValueError('clip_lines(): keep ist "innen" oder "aussen"')
    rings = _rings_any(shape)
    if not rings:
        return [] if keep == "innen" else [list(p) for p in lines]
    test = _Inside(rings)
    return [q for p in lines for q in clip_inside(p, test, keep == "aussen")]
