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


def clip_inside(path, rings) -> list:
    """The parts of a polyline that lie inside the rings."""
    test, out, cur = _Inside(rings), [], []
    for a, b in zip(path, path[1:]):
        marks = [0.0, *test.cuts(a, b), 1.0]
        for t0, t1 in zip(marks, marks[1:]):
            if t1 - t0 < 1e-9:
                continue
            p, q = ((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (t0, t1))
            if test((p[0] + q[0]) / 2, (p[1] + q[1]) / 2):
                if not cur:
                    cur = [p]
                cur.append(q)
            elif cur:
                out.append(cur)
                cur = []
    if cur:
        out.append(cur)
    return out


def _joined(lines, rings, spacing):
    """Neighbouring hatch lines become one zigzag stroke if the way between them stays inside."""
    if not lines:
        return []
    test, out = _Inside(rings), []
    cur = [*lines[0]]
    for a, b in lines[1:]:
        gap = math.dist(cur[-1], a)
        if gap <= 2.5 * spacing and not test.cuts(cur[-1], a) \
                and test((cur[-1][0] + a[0]) / 2, (cur[-1][1] + a[1]) / 2):
            cur += [a, b]
        else:
            out.append(cur)
            cur = [a, b]
    return out + [cur]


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
            out += _joined(lines, rings, spacing)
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
