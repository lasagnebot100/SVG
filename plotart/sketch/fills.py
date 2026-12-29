"""Fill areas with pen strokes: hatching, cross-hatching, spiral, contours, dots – pure Python.

fill_paths(rings, style, spacing) returns polylines. Rings follow the even-odd rule, holes stay empty.
Only "konturen" needs shapely.
"""
from __future__ import annotations

import math
import random

from .geometry2d import hatch_lines, offset, rings_of

STYLES = {"schraffur": "parallele Linien", "kreuz": "Kreuzschraffur", "spirale": "eine Spirale um die Mitte",
          "konturen": "der Umriss, immer weiter nach innen versetzt (braucht shapely)", "punkte": "einzelne Punkte"}


def _edges(rings):
    return [(r[i], r[(i + 1) % len(r)]) for r in rings for i in range(len(r))]


class _Inside:
    """Point in polygon (even-odd) and cuts with lines; edges are sorted into horizontal bands."""

    def __init__(self, rings):
        self.edges = _edges(rings)
        ys = [p[1] for r in rings for p in r]
        self.y0, self.y1 = min(ys), max(ys)
        self.n = max(1, min(400, len(self.edges) // 4))
        self.h = (self.y1 - self.y0) / self.n or 1.0
        self.bands = [[] for _ in range(self.n)]
        for e in self.edges:
            a, b = sorted((e[0][1], e[1][1]))
            for k in range(self.band(a), self.band(b) + 1):
                self.bands[k].append(e)

    def band(self, y):
        return max(0, min(self.n - 1, int((y - self.y0) / self.h)))

    def __call__(self, x, y) -> bool:
        if not self.y0 <= y <= self.y1:
            return False
        c = False
        for (ax, ay), (bx, by) in self.bands[self.band(y)]:
            if (ay <= y) != (by <= y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
                c = not c
        return c

    def cuts(self, a, b):
        """Parameters 0 … 1 at which the segment a→b crosses the outline."""
        out = []
        dx, dy = b[0] - a[0], b[1] - a[1]
        k0, k1 = sorted((self.band(a[1]), self.band(b[1])))
        near = self.bands[k0] if k0 == k1 else {e: 1 for k in range(k0, k1 + 1) for e in self.bands[k]}
        for (cx, cy), (ex, ey) in near:
            fx, fy = ex - cx, ey - cy
            det = dx * fy - dy * fx
            if abs(det) < 1e-12:
                continue
            t = ((cx - a[0]) * fy - (cy - a[1]) * fx) / det
            u = ((cx - a[0]) * dy - (cy - a[1]) * dx) / det
            if 0 < t < 1 and 0 <= u < 1:
                out.append(t)
        return sorted(out)


def clip_inside(path, rings, outside: bool = False) -> list:
    """The parts of a polyline that lie inside the rings (or outside). rings may be a prepared _Inside."""
    test, out, cur = rings if isinstance(rings, _Inside) else _Inside(rings), [], []
    for a, b in zip(path, path[1:]):
        marks = [0.0, *test.cuts(a, b), 1.0]
        for t0, t1 in zip(marks, marks[1:]):
            if t1 - t0 < 1e-9:
                continue
            p, q = ((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (t0, t1))
            if test((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) != outside:
                if not cur:
                    cur = [p]
                cur.append(q)
            elif cur:
                out.append(cur)
                cur = []
    if cur:
        out.append(cur)
    return out


def step_inside(p, q, d):
    """From p towards q by d, at most half the way."""
    n = math.dist(p, q)
    k = min(0.5, d / n) if n else 0.0
    return p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k


def passable(test, tip, before, start, after, slack) -> bool:
    """May the pen go from tip straight to start? Both lie on the outline, so the way is judged a little further inside:
    a link that runs along the edge, or leaves the shape by less than slack, is fine."""
    a, b = step_inside(tip, before, slack), step_inside(start, after, slack)
    return not test.cuts(a, b) and test((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def _joined(lines, rings, spacing, angle):
    """Hatch lines of neighbouring rows become zigzag strokes wherever the way between them stays inside.

    Every row may consist of many pieces (holes, several shapes); each piece goes on with the closest stroke.
    """
    if not lines:
        return []
    test, reach = _Inside(rings), 6 * spacing
    c, s = math.cos(angle), math.sin(angle)

    def slot(p):
        return math.floor((p[0] * c + p[1] * s) / reach)

    rows, last = [], None
    for a, b in lines:
        v = a[1] * c - a[0] * s
        if last is None or abs(v - last) > spacing / 2:
            rows.append([])
            last = v
        rows[-1].append((a, b))
    done, active, before = [], [], None
    for row in rows:
        v = row[0][0][1] * c - row[0][0][0] * s
        if before is not None and abs(v - before) > 1.5 * spacing:         # an empty row lies between
            done += active
            active = []
        before = v
        tips: dict[int, list[int]] = {}
        for i, stroke in enumerate(active):
            tips.setdefault(slot(stroke[-1]), []).append(i)
        links = sorted((math.dist(active[i][-1], piece[end]), i, j, end) for j, piece in enumerate(row) for end in (0, 1)
                       for k in (-1, 0, 1) for i in tips.get(slot(piece[end]) + k, ()))
        used, took = set(), {}
        for d, i, j, end in links:
            if d > reach:
                break
            start = row[j][end]
            if i in used or j in took or not passable(test, active[i][-1], active[i][-2], start, row[j][1 - end], spacing / 4):
                continue
            used.add(i)
            took[j] = active[i]
            active[i] += [start, row[j][1 - end]]
        done += [stroke for i, stroke in enumerate(active) if i not in used]
        active = [took.get(j) or [a, b] for j, (a, b) in enumerate(row)]
    return done + active


def _inset(lines, d):
    """Shorten strokes at both ends, so that the ink does not run over the edge."""
    out = []
    for a, b in lines:
        n = math.dist(a, b)
        if n > 2 * d + 1e-9:
            ux, uy = (b[0] - a[0]) / n * d, (b[1] - a[1]) / n * d
            out.append(((a[0] + ux, a[1] + uy), (b[0] - ux, b[1] - uy)))
    return out


def fill_paths(rings, style: str = "schraffur", spacing: float = 1.0, angle: float = 45.0, inset: float = 0.0,
               seed: int = 1) -> list:
    """Polylines that fill the area. angle in degrees; inset: distance to the edge (half a pen width)."""
    if style not in STYLES:
        raise ValueError(f"Unbekannte Füllung {style!r}. Möglich: {', '.join(STYLES)}")
    if not spacing > 0:
        raise ValueError("Der Abstand der Fülllinien muss größer als 0 sein")
    rings = [[(float(x), float(y)) for x, y in r] for r in rings if len(r) >= 3]
    if not rings:
        return []
    xs, ys = [p[0] for r in rings for p in r], [p[1] for r in rings for p in r]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    if (x1 - x0) * (y1 - y0) / spacing ** 2 > 4e6:
        raise ValueError(f"Der Abstand {spacing:g} mm ist für diese Fläche zu eng")
    if style in ("schraffur", "kreuz"):
        out = []
        for a in ((angle,) if style == "schraffur" else (angle, angle + 90)):
            lines = _inset(hatch_lines(rings, spacing, math.radians(a)), inset)
            out += _joined(lines, rings, spacing, math.radians(a))
        return out
    if style == "spirale":
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        reach = max(math.dist((cx, cy), p) for r in rings for p in r)
        path, th = [], 0.0
        while (r := spacing * th / math.tau) <= reach + spacing:
            path.append((cx + r * math.cos(th), cy + r * math.sin(th)))
            th += min(0.5, math.sqrt(0.4 / max(r, 0.4)) * 0.6)
        return clip_inside(path, rings)
    if style == "konturen":
        shape, out, d = rings, [], max(inset, spacing / 2)
        while True:
            geom = offset(shape, -d)
            parts = [pts for pts, closed in rings_of(geom) if closed and len(pts) >= 3]
            if not parts:
                return out
            out += [p + [p[0]] for p in parts]
            shape, d = geom, spacing
    return [[p, (p[0] + 0.05, p[1])] for p in _dots(rings, spacing, (x0, y0, x1, y1), inset, seed)]


def _dots(rings, spacing, box, inset, seed):
    """Evenly irregular points: a shifted grid of triangles, every point moved a little."""
    rng, test = random.Random(seed), _Inside(rings)
    x0, y0, x1, y1 = box
    out, row, y = [], 0, y0 + spacing / 2
    while y < y1:
        x = x0 + (spacing / 2 if row % 2 else 0)
        while x < x1:
            p = (x + rng.uniform(-0.28, 0.28) * spacing, y + rng.uniform(-0.28, 0.28) * spacing)
            if test(*p) and (inset <= 0 or all(test(p[0] + a, p[1] + b) for a, b in
                                               ((inset, 0), (-inset, 0), (0, inset), (0, -inset)))):
                out.append(p)
            x += spacing
        y += spacing * 0.866
        row += 1
    return out


def spacing_for(color, pen_width: float) -> float | None:
    """Distance of the strokes so that an area looks about as dark as its colour; None = leave paper white."""
    lum = (0.2126 * color.r + 0.7152 * color.g + 0.0722 * color.b) / 255
    dark = (1 - lum) * color.a
    if dark < 0.04:
        return None
    return pen_width / min(1.0, max(0.08, dark))
