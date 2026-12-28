"""Ornament: tilings, star patterns, wallpaper groups, Chladni figures. Pure Python.

tiling()        regular and Archimedean tilings, the Spectre monotile, Penrose rhombs and other quasicrystals
                Spectre: Smith, Myers, Kaplan & Goodman-Strauss 2023, https://arxiv.org/abs/2305.17743
star_pattern()  Islamic star patterns with Hankin's method, https://cs.uwaterloo.ca/~csk/other/starpatterns/
wallpaper_matrices()  the 17 plane symmetry groups (general positions as in the International Tables)
chladni()       nodal lines of a vibrating square plate; ChladniSand lets grains wander there
"""
from __future__ import annotations

import math
import random as _random

from ..tools import tool

CAT = "Muster"
R3 = math.sqrt(3)


class Tile(list):
    """A polygon: list of (x, y) with .kind (0, 1, …) and .center."""

    def __init__(self, points, kind=0):
        super().__init__(points)
        self.kind = kind

    @property
    def center(self):
        n = len(self)
        return (sum(p[0] for p in self) / n, sum(p[1] for p in self) / n)


# ---------------------------------------------------------------------------- tilings
def _ngon(n, x, y, start):
    """Regular n-gon with edge length 1; start = direction of the first corner in degrees."""
    r = 0.5 / math.sin(math.pi / n)
    a0 = math.radians(start)
    return [(x + r * math.cos(a0 + math.tau * i / n), y + r * math.sin(a0 + math.tau * i / n)) for i in range(n)]


def _archimedean():
    """name → (lattice vector a, lattice vector b, polygons of one cell as (kind, points)); edge length 1."""
    def hexagonal(length, cell):
        up, down = (length / 2, length * R3 / 6), (length, length * R3 / 3)
        return (length, 0.0), (length / 2, length * R3 / 2), cell(up, down, length)

    def squares(length):                                    # between neighbouring big polygons
        out = []
        for a in (0, 60, 120):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            out.append((1, _ngon(4, c * length / 2, s * length / 2, a + 45)))
        return out

    e = 1 + math.sqrt(2)
    return {
        "quadrate": ((1.0, 0.0), (0.0, 1.0), [(0, _ngon(4, 0, 0, 45))]),
        "dreiecke": hexagonal(1.0, lambda u, d, _: [(0, _ngon(3, *u, 90)), (1, _ngon(3, *d, 30))]),
        "sechsecke": hexagonal(R3, lambda u, d, _: [(0, _ngon(6, 0, 0, 30))]),
        "4.8.8": ((e, 0.0), (0.0, e), [(0, _ngon(8, 0, 0, 22.5)), (1, _ngon(4, e / 2, e / 2, 0))]),
        "3.6.3.6": hexagonal(2.0, lambda u, d, _: [(0, _ngon(6, 0, 0, 0)), (1, _ngon(3, *u, 30)),
                                                   (2, _ngon(3, *d, 90))]),
        "3.12.12": hexagonal(2 + R3, lambda u, d, _: [(0, _ngon(12, 0, 0, 15)), (1, _ngon(3, *u, 30)),
                                                      (2, _ngon(3, *d, 90))]),
        "4.6.12": hexagonal(3 + R3, lambda u, d, length: [(0, _ngon(12, 0, 0, 15)), *squares(length),
                                                          (2, _ngon(6, *u, 0)), (2, _ngon(6, *d, 0))]),
        "3.4.6.4": hexagonal(1 + R3, lambda u, d, length: [(0, _ngon(6, 0, 0, 30)), *squares(length),
                                                           (2, _ngon(3, *u, 90)), (2, _ngon(3, *d, 30))]),
    }


TILINGS = (*_archimedean(), "spectre", "penrose")


def _periodic(name, w, h, size):
    a, b, cell = _archimedean()[name]
    det = a[0] * b[1] - a[1] * b[0]
    corners = [(x / size, y / size) for x in (0, w) for y in (0, h)]
    us = [(x * b[1] - y * b[0]) / det for x, y in corners]
    vs = [(y * a[0] - x * a[1]) / det for x, y in corners]
    out = []
    for j in range(math.floor(min(vs)) - 2, math.ceil(max(vs)) + 3):
        for i in range(math.floor(min(us)) - 2, math.ceil(max(us)) + 3):
            ox, oy = i * a[0] + j * b[0], i * a[1] + j * b[1]
            for kind, pts in cell:
                out.append(Tile([((x + ox) * size, (y + oy) * size) for x, y in pts], kind))
    return out


def _mul(m, n):
    a, b, c, d, e, f = m                                     # x' = a·x + b·y + c, y' = d·x + e·y + f
    g, h, i, j, k, q = n
    return (a * g + b * j, a * h + b * k, a * i + b * q + c, d * g + e * j, d * h + e * k, d * i + e * q + f)


def _at(m, p):
    return (m[0] * p[0] + m[1] * p[1] + m[2], m[3] * p[0] + m[4] * p[1] + m[5])


def _turn(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return (c, -s, 0.0, s, c, 0.0)


_H = R3 / 2
_SPECTRE = [(0, 0), (1, 0), (1.5, -_H), (1.5 + _H, 0.5 - _H), (1.5 + _H, 1.5 - _H), (2.5 + _H, 1.5 - _H),
            (3 + _H, 1.5), (3, 2), (3 - _H, 1.5), (2.5 - _H, 1.5 + _H), (1.5 - _H, 1.5 + _H), (0.5 - _H, 1.5 + _H),
            (-_H, 1.5), (0, 1)]
_SUPER = {                                                   # substitution: the eight children of every metatile
    "G": "PD_TSXFG", "D": "XDXFSPFG", "T": "YDPFSPFG", "L": "YDXFSPFG", "X": "YDPFSYFG",
    "P": "YDXFSYFG", "S": "XDXFSPLG", "F": "YDYFSPFG", "Y": "YDYFSYFG"}


def _covers(tiles, w, h):
    """True if no outer edge of the patch crosses the canvas (inner edges belong to two tiles)."""
    seen = {}
    for t in tiles:
        for p, q in zip(t, t[1:] + t[:1]):
            key = (round((p[0] + q[0]) * 50), round((p[1] + q[1]) * 50))
            if key in seen:
                seen[key] = None
            else:
                seen[key] = (p, q)
    outer = [e for e in seen.values() if e]
    return bool(tiles) and not any(max(p[0], q[0]) > 0 and min(p[0], q[0]) < w and max(p[1], q[1]) > 0
                                   and min(p[1], q[1]) < h for p, q in outer)


def _spectre(w, h, size):
    """Substitute until the patch covers the canvas, then expand only the parts that touch it."""
    quad = [_SPECTRE[i] for i in (3, 5, 7, 11)]
    levels = []                                              # per level: placement of the eight children, radius
    reach = 5.0                                              # radius around the local origin that holds everything
    need = math.hypot(w, h) / size / 2 + 5
    while len(levels) < 16:
        places, angle = [(1.0, 0.0, 0.0, 0.0, 1.0, 0.0)], 0
        for turn, a, b in ((60, 3, 1), (0, 2, 0), (60, 3, 1), (60, 3, 1), (0, 2, 0), (60, 3, 1), (-120, 3, 3)):
            angle += turn
            rot = _turn(angle)
            p, q = _at(places[-1], quad[a]), _at(rot, quad[b])
            places.append((rot[0], rot[1], p[0] - q[0], rot[3], rot[4], p[1] - q[1]))
        places = [_mul((-1.0, 0.0, 0.0, 0.0, 1.0, 0.0), m) for m in places]
        reach += max(math.hypot(m[2], m[5]) for m in places)
        levels.append((places, reach))
        quad = [_at(places[6], quad[2]), _at(places[5], quad[1]), _at(places[3], quad[2]), _at(places[0], quad[1])]
        if math.dist(quad[0], quad[2]) > 4 * need:
            # look at the middle of the patch; its outline is ragged, so check that no gap is visible
            middle = (sum(p[0] for p in quad) / 4, sum(p[1] for p in quad) / 4)
            tiles = _expand_spectres(levels, middle, need, w, h, size)
            if _covers(tiles, w, h):
                return tiles
    raise ValueError("tiling(): size ist für diese Fläche zu klein")


def _expand_spectres(levels, middle, need, w, h, size):
    mx, my = middle
    out = []

    def expand(label, m, level):
        r = levels[level][1] if level >= 0 else 5.0
        if math.hypot(m[2] - mx, m[5] - my) > need + r:
            return
        if level >= 0:
            for child, place in zip(_SUPER[label], levels[level][0]):
                if child != "_":
                    expand(child, _mul(m, place), level - 1)
            return
        parts = [(m, 0)]
        if label == "G":                                     # the "mystic": two spectres, one turned by 30°
            c30 = _turn(30)
            parts = [(m, 1), (_mul(m, (c30[0], c30[1], _SPECTRE[8][0], c30[3], c30[4], _SPECTRE[8][1])), 2)]
        for t, kind in parts:
            out.append(Tile([((x - mx) * size + w / 2, (y - my) * size + h / 2)
                             for x, y in (_at(t, p) for p in _SPECTRE)], kind))

    expand("D", (1.0, 0.0, 0.0, 0.0, 1.0, 0.0), len(levels) - 1)
    return out


def _quasi(w, h, size, n, rng):
    """de Bruijn's multigrid: every crossing of two grid lines becomes one rhomb."""
    axes = [(math.cos(math.tau * k / n), math.sin(math.tau * k / n)) for k in range(n)] if n % 2 else \
           [(math.cos(math.pi * k / n), math.sin(math.pi * k / n)) for k in range(n)]
    shift = [rng.uniform(0.05, 0.95) for _ in range(n)]
    if n % 2:                                                # offsets adding up to 0 give the true Penrose tiling
        mean = sum(shift) / n
        shift = [s - mean for s in shift]
    scale = n / 2 * size                                     # grid coordinates → canvas
    reach = math.hypot(w, h) / 2 / scale + n / 2
    top = math.ceil(reach + 1)
    out = []
    for r in range(n):
        for s in range(r + 1, n):
            (ax, ay), (bx, by) = axes[r], axes[s]
            det = ax * by - ay * bx
            if abs(det) < 1e-9:
                continue
            kind = min(s - r, n - s + r) - 1
            for kr in range(-top, top + 1):
                for ks in range(-top, top + 1):
                    u, v = kr - shift[r], ks - shift[s]
                    x, y = (u * by - v * ay) / det, (v * ax - u * bx) / det
                    if x * x + y * y > reach * reach:
                        continue
                    k = [math.ceil(x * cx + y * cy + o) for (cx, cy), o in zip(axes, shift)]
                    k[r], k[s] = kr, ks
                    px = sum(m * cx for m, (cx, _) in zip(k, axes))
                    py = sum(m * cy for m, (_, cy) in zip(k, axes))
                    out.append(Tile([(w / 2 + size * qx, h / 2 + size * qy) for qx, qy in
                                     ((px, py), (px + ax, py + ay), (px + ax + bx, py + ay + by), (px + bx, py + by))],
                                    kind))
    return out


@tool(CAT, needs_rng=True)
def tiling(name, w, h, size=40, symmetry=5, rng=None):
    """Parkettierung über w × h → Liste von Vielecken, .kind = Sorte, .center = Mitte; size = Kantenlänge.

    Regelmäßig: "quadrate", "dreiecke", "sechsecke", "4.8.8", "3.6.3.6", "3.12.12", "4.6.12", "3.4.6.4".
    Ohne Wiederholung: "spectre" (eine einzige Kachel) und "penrose" (Rauten; symmetry 5, 7, 8 … gibt Quasikristalle).
    """
    w, h, size = float(w), float(h), float(size)
    if min(w, h, size) <= 0:
        raise ValueError("tiling(): w, h und size müssen größer als 0 sein")
    if name == "spectre":
        tiles = _spectre(w, h, size)
    elif name == "penrose":
        if not 4 <= int(symmetry) <= 15:
            raise ValueError("tiling(): symmetry liegt zwischen 4 und 15")
        tiles = _quasi(w, h, size, int(symmetry), rng or _random.Random(1))
    elif name in TILINGS:
        tiles = _periodic(name, w, h, size)
    else:
        raise ValueError(f"tiling(): Unbekannte Parkettierung {name!r}. Möglich: {', '.join(TILINGS)}")
    return [t for t in tiles if max(p[0] for p in t) > 0 and min(p[0] for p in t) < w
            and max(p[1] for p in t) > 0 and min(p[1] for p in t) < h]


# ---------------------------------------------------------------------------- star patterns
@tool(CAT)
def star_pattern(tiles, angle=60.0):
    """Islamisches Sternmuster (Hankin): zeichnet in jedes Vieleck einen Stern → Liste von Vielecken.

    star_pattern(tiling("4.8.8", width, height, 60), 65); angle: Winkel der Linien an den Kanten in Grad
    (kleiner = stumpfe, größer = spitze Sterne). tiles: beliebige konvexe Vielecke, z. B. auch voronoi_cells().
    """
    if not 0 < angle < 90:
        raise ValueError("star_pattern(): angle liegt zwischen 0 und 90 Grad")
    a = math.radians(angle)
    out = []
    for tile in tiles:
        pts = [tuple(p[:2]) for p in tile]
        n = len(pts)
        if n < 3:
            continue
        turn = 1 if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1])) > 0 else -1
        cx, cy = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
        mids, dirs = [], []
        for p, q in zip(pts, pts[1:] + pts[:1]):
            length = math.dist(p, q) or 1.0
            mids.append(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2))
            dirs.append(((q[0] - p[0]) / length, (q[1] - p[1]) / length))
        star = []
        for i in range(n):
            j = (i + 1) % n
            (mx, my), (nx, ny), (ux, uy), (vx, vy) = mids[i], mids[j], dirs[i], dirs[j]
            # ray from this midpoint towards the next corner, and from the next midpoint back towards it
            c, s = math.cos(a), math.sin(a) * turn
            px, py = ux * c - uy * s, ux * s + uy * c
            qx, qy = -vx * c - vy * s, vx * s - vy * c
            det = px * qy - py * qx
            star.append((mx, my))
            t = ((nx - mx) * qy - (ny - my) * qx) / det if abs(det) > 1e-9 else -1
            inner = (mx + px * t, my + py * t)
            limit = 2 * max(math.dist(p, (cx, cy)) for p in pts)
            if t <= 0 or t > limit:                          # rays miss each other in a very irregular polygon
                kx, ky = pts[j]
                inner = (kx + (cx - kx) * 0.5, ky + (cy - ky) * 0.5)
            star.append(inner)
        out.append(Tile(star, getattr(tile, "kind", n)))
    return out


# ---------------------------------------------------------------------------- wallpaper groups
_P3 = "x,y -y,x-y y-x,-x"
_P3M1, _P31M = "-y,-x y-x,y x,x-y", "y,x x-y,-y -x,y-x"
_P4 = "x,y -x,-y -y,x y,-x"
_GROUPS = {                                                  # lattice, general positions, centred?
    "p1": ("schief", "x,y", False), "p2": ("schief", "x,y -x,-y", False),
    "pm": ("rechteck", "x,y -x,y", False), "pg": ("rechteck", "x,y -x,y+1/2", False),
    "cm": ("rechteck", "x,y -x,y", True), "pmm": ("rechteck", "x,y -x,-y -x,y x,-y", False),
    "pmg": ("rechteck", "x,y -x,-y -x+1/2,y x+1/2,-y", False),
    "pgg": ("rechteck", "x,y -x,-y -x+1/2,y+1/2 x+1/2,-y+1/2", False),
    "cmm": ("rechteck", "x,y -x,-y -x,y x,-y", True),
    "p4": ("quadrat", _P4, False), "p4m": ("quadrat", _P4 + " -x,y x,-y y,x -y,-x", False),
    "p4g": ("quadrat", _P4 + " -x+1/2,y+1/2 x+1/2,-y+1/2 y+1/2,x+1/2 -y+1/2,-x+1/2", False),
    "p3": ("sechseck", _P3, False), "p3m1": ("sechseck", _P3 + " " + _P3M1, False),
    "p31m": ("sechseck", _P3 + " " + _P31M, False),
    "p6": ("sechseck", _P3 + " -x,-y y,y-x x-y,x", False),
    "p6m": ("sechseck", _P3 + " -x,-y y,y-x x-y,x " + _P3M1 + " " + _P31M, False),
}
WALLPAPER_GROUPS = tuple(_GROUPS)
_LATTICE = {"schief": ((1.0, 0.0), (0.3, 0.9)), "rechteck": ((1.0, 0.0), (0.0, 0.8)),
            "quadrat": ((1.0, 0.0), (0.0, 1.0)), "sechseck": ((1.0, 0.0), (-0.5, R3 / 2))}


def _operation(text):
    """"-x+1/2,y" → linear part and shift, by evaluating it at three points."""
    def value(term, x, y):
        total, sign, i = 0.0, 1, 0
        while i < len(term):
            ch = term[i]
            if ch in "+-":
                sign = 1 if ch == "+" else -1
                i += 1
            elif term.startswith("1/2", i):
                total += sign * 0.5
                i += 3
            else:
                total += sign * (x if ch == "x" else y)
                i += 1
        return total
    fx, fy = text.split(",")
    tx, ty = value(fx, 0, 0), value(fy, 0, 0)
    return (value(fx, 1, 0) - tx, value(fx, 0, 1) - tx, tx, value(fy, 1, 0) - ty, value(fy, 0, 1) - ty, ty)


@tool(CAT)
def wallpaper_matrices(group, w, h, size=160):
    """Alle Kopien einer der 17 Wandmuster-Gruppen auf w × h → Matrizen (a, b, c, d, e, f) wie bei SVG.

    Einfacher geht es mit wallpaper(motiv, gruppe, size). size = Kantenlänge der Grundzelle.
    Gruppen: p1 p2 pm pg cm pmm pmg pgg cmm p4 p4m p4g p3 p3m1 p31m p6 p6m
    """
    if group not in _GROUPS:
        raise ValueError(f"Unbekannte Wandmuster-Gruppe {group!r}. Möglich: {', '.join(_GROUPS)}")
    size = float(size)
    if size <= 0 or w <= 0 or h <= 0:
        raise ValueError("wallpaper(): size, w und h müssen größer als 0 sein")
    lattice, ops, centred = _GROUPS[group]
    (ax, ay), (bx, by) = _LATTICE[lattice]
    det = ax * by - ay * bx
    base = (ax, bx, 0.0, ay, by, 0.0)
    back = (by / det, -bx / det, 0.0, -ay / det, ax / det, 0.0)
    ops = [_operation(t) for t in ops.split()]
    if centred:
        ops += [(a, b, c + 0.5, d, e, f + 0.5) for a, b, c, d, e, f in ops]
    ops = [_mul(_mul(base, op), back) for op in ops]
    corners = [_at(back, (x / size, y / size)) for x in (0, w) for y in (0, h)]
    out = []
    for j in range(math.floor(min(c[1] for c in corners)) - 1, math.ceil(max(c[1] for c in corners)) + 2):
        for i in range(math.floor(min(c[0] for c in corners)) - 1, math.ceil(max(c[0] for c in corners)) + 2):
            ox, oy = i * ax + j * bx, i * ay + j * by
            for a, b, c, d, e, f in ops:
                out.append((a, d, b, e, (c + ox) * size, (f + oy) * size))
    return out


# ---------------------------------------------------------------------------- Chladni figures
def _modes(modes):
    out = []
    for m in modes if isinstance(modes[0], (tuple, list)) else [modes]:
        if len(m) not in (2, 3):
            raise ValueError("chladni(): Eine Schwingung ist (n, m) oder (n, m, Anteil)")
        out.append((float(m[0]), float(m[1]), float(m[2]) if len(m) == 3 else 1.0))
    if any(abs(n - m) < 1e-9 for n, m, _ in out) and len(out) == 1:
        raise ValueError("chladni(): n und m müssen verschieden sein, sonst schwingt die Platte nicht")
    return out


@tool(CAT)
def chladni(cols=200, rows=200, modes=(3, 5)):
    """Chladni-Klangfigur einer quadratischen Platte → Feld (−1 … 1); wo es 0 ist, bleibt der Sand liegen.

    modes: (n, m) oder eine Liste [(n, m, anteil), …]. Linien: contour_lines(chladni(200, 200, (3, 5)), 0)
    """
    cols, rows = int(cols), int(rows)
    if min(cols, rows) < 2:
        raise ValueError("chladni(): Das Feld muss mindestens 2 × 2 groß sein")
    field = [[0.0] * cols for _ in range(rows)]
    for n, m, part in _modes(modes):
        xn, xm = ([math.cos(k * math.pi * i / (cols - 1)) for i in range(cols)] for k in (n, m))
        for j, row in enumerate(field):
            yn, ym = (math.cos(k * math.pi * j / (rows - 1)) * part for k in (n, m))
            for i in range(cols):
                row[i] += xn[i] * ym - xm[i] * yn
    top = max(max(map(abs, row)) for row in field) or 1.0
    return [[v / top for v in row] for row in field]


@tool(CAT, needs_rng=True)
class ChladniSand:
    """Sand auf einer schwingenden Platte: Die Körner hüpfen, bis sie auf den ruhigen Linien liegen.

    s = ChladniSand(6000, width, height, (3, 5)); s.step(); for x, y in s.grains: …
    s.play((4, 7)) wechselt den Ton, der Sand ordnet sich neu. strength: wie stark die Platte rüttelt.
    """

    def __init__(self, n, width, height, modes=(3, 5), strength=1.0, rng=None):
        self.rng = rng or _random.Random(1)
        self.w, self.h, self.strength = float(width), float(height), float(strength)
        if int(n) < 1 or min(self.w, self.h) <= 0:
            raise ValueError("ChladniSand(): n und die Fläche müssen größer als 0 sein")
        self.grains = [(self.rng.uniform(0, self.w), self.rng.uniform(0, self.h)) for _ in range(int(n))]
        self.play(modes)

    def play(self, modes):
        """Neuer Ton: modes wie bei chladni()."""
        self.field = chladni(161, 161, modes)
        return self

    def step(self, n=1):
        """n-mal rütteln."""
        rnd, field, w, h = self.rng.random, self.field, self.w, self.h
        fx, fy, reach = 160 / w, 160 / h, 0.09 * self.strength * min(w, h)
        for _ in range(int(n)):
            moved = []
            for x, y in self.grains:
                kick = abs(field[int(y * fy)][int(x * fx)]) * reach
                x = min(w, max(0.0, x + (rnd() - 0.5) * kick))
                y = min(h, max(0.0, y + (rnd() - 0.5) * kick))
                moved.append((x, y))
            self.grains = moved
        return self
