"""Procedural harbour cities for line drawings (pure Python).

The site is cut again and again by straight lines: first the coast, then streets, then plots. That gives a tree
(binary space partitioning), and walking it from the far side to the near side draws everything in the right
order without any depth sorting: Fuchs, Kedem & Naylor 1980, https://doi.org/10.1145/965105.807481

Every part of a building is a flat polygon or a line with a role (wall, roof, window, shading …), so a sketch can
give each role its own pen, and the plotter export removes the hidden lines. The idea of an isometric harbour
city for pen plotters comes from Plotropolis (https://plotropolis.app); layout and code here are our own.
"""
from __future__ import annotations

import math
import random as _random
from typing import NamedTuple

from ..tools import tool

BUILDINGS = {"haus": 1.0, "block": 1.0, "hochhaus": 1.0, "turm": 0.35, "park": 0.35, "kirche": 0.05}
HARBOUR = {"lager": 1.0, "silo": 0.35, "kran": 0.6, "schiff": 1.0, "container": 1.0, "leuchtturm": 1.0}
STYLES = ("raster", "gewachsen", "stern")
SIGNS = ("HOTEL", "BAR", "KINO", "CAFÉ", "JAZZ", "HAFEN", "TAXI", "RADIO", "FISCH", "BAD")
FLOOR = 0.34                    # height of a storey; a street is about 1 wide


class CityPart(NamedTuple):
    """Ein Teil der Zeichnung: Art, Punkte auf der Leinwand, Helligkeit 0 … 1, geschlossen (Fläche) oder Linie."""
    kind: str
    points: list
    tone: float
    closed: bool


# ---------------------------------------------------------------------------- convex polygons
def _clip(poly, nx, ny, c):
    """The part of a convex polygon where nx·x + ny·y ≥ c."""
    out = []
    for i, (x1, y1) in enumerate(poly):
        x0, y0 = poly[i - 1]
        a, b = nx * x0 + ny * y0 - c, nx * x1 + ny * y1 - c
        if (a >= 0) != (b >= 0):
            t = a / (a - b)
            out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
        if b >= 0:
            out.append((x1, y1))
    return out if len(out) > 2 else []


def _area(poly):
    return sum(poly[i - 1][0] * p[1] - p[0] * poly[i - 1][1] for i, p in enumerate(poly)) / 2


def _inset(poly, d):
    """Move all sides of a convex polygon (positive area) inwards."""
    out = poly
    for i, (x1, y1) in enumerate(poly):
        x0, y0 = poly[i - 1]
        n = math.hypot(x1 - x0, y1 - y0)
        if n > 1e-9 and out:
            nx, ny = -(y1 - y0) / n, (x1 - x0) / n
            out = _clip(out, nx, ny, nx * x0 + ny * y0 + d)
    return out


def _center(poly):
    return sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)


def _frame(poly):
    """Direction of the longest side and the extent along and across it → (ux, uy, a0, a1, b0, b1)."""
    _, ux, uy = max((math.hypot(x - poly[i - 1][0], y - poly[i - 1][1]), x - poly[i - 1][0], y - poly[i - 1][1])
                    for i, (x, y) in enumerate(poly))
    n = math.hypot(ux, uy) or 1.0
    ux, uy = ux / n, uy / n
    along, across = [x * ux + y * uy for x, y in poly], [y * ux - x * uy for x, y in poly]
    return ux, uy, min(along), max(along), min(across), max(across)


def _rect_in(poly, inset=0.0, max_ratio=9.0):
    """A rectangle inside a convex polygon, as (ux, uy, cx, cy, half length, half width), or None."""
    ux, uy, a0, a1, b0, b1 = _frame(poly)
    cx, cy = _center(poly)
    ca, cb = cx * ux + cy * uy, cy * ux - cx * uy
    s = 1.0
    ha, hb = (a1 - a0) / 2 - inset, (b1 - b0) / 2 - inset
    if min(ha, hb) <= 0.05:
        return None
    ha = min(ha, hb * max_ratio)
    for i, (x1, y1) in enumerate(poly):                   # shrink until all four corners are inside
        x0, y0 = poly[i - 1]
        n = math.hypot(x1 - x0, y1 - y0)
        if n < 1e-9:
            continue
        nx, ny = -(y1 - y0) / n, (x1 - x0) / n
        room = nx * (cx - x0) + ny * (cy - y0) - inset
        need = abs(nx * ux + ny * uy) * ha + abs(ny * ux - nx * uy) * hb
        if need > 1e-9:
            s = min(s, room / need)
    if s * min(ha, hb) <= 0.12:
        return None
    return ux, uy, ca * ux - cb * uy, ca * uy + cb * ux, ha * s, hb * s


def _corners(rect, da=0.0, db=0.0, ha=None, hb=None):
    """Corners of a rectangle, shifted along (da) and across (db) its own axes."""
    ux, uy, cx, cy, a, b = rect
    a, b = a if ha is None else ha, b if hb is None else hb
    return [(cx + (da + p * a) * ux - (db + q * b) * uy, cy + (da + p * a) * uy + (db + q * b) * ux)
            for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def _ngon(x, y, r, n, turn=0.0):
    return [(x + r * math.cos(turn + math.tau * k / n), y + r * math.sin(turn + math.tau * k / n)) for k in range(n)]


# ---------------------------------------------------------------------------- city
@tool("Muster", needs_rng=True)
class City:
    """Erfundene Hafenstadt aus Straßen, Häusern, Türmen und Schiffen, gemacht für Linien und Stiftplotter.

    stadt = City(size=34, style="raster", height=9, harbour=0.3)
    for teil in stadt.view(width, height, angle=PI / 4): fill("white"); polygon(teil.points) (Linien: teil.closed ist False)

    style: "raster", "gewachsen" (schiefe Gassen) oder "stern" (Alleen zur Mitte). height: höchste Häuser,
    harbour: Anteil Wasser 0 … 0.6, density: wie viele Grundstücke bebaut sind,
    traffic: Autos, Laternen und Bäume in den Straßen. buildings = {"turm": 2, "park": 0}
    ändert die Häufigkeit von: haus, block, hochhaus, turm, park, kirche, lager, silo, kran, schiff, container, leuchtturm.
    teil.kind: "wasser", "welle", "boden", "strasse", "park", "wand", "dach", "fenster", "schatten", "ziegel", "baum",
    "neon", "schiff", "auto", "detail". Die Teile kommen von hinten nach vorne.
    """

    def __init__(self, size=34, style="raster", height=9.0, harbour=0.3, density=0.92, buildings=None, neon=0.3, traffic=0.5,
                 rng=None):
        rng = self.rng = rng or _random.Random(1)
        if style not in STYLES:
            raise ValueError(f"City(): style ist {', '.join(STYLES)}")
        if not 8 <= size <= 120 or not 0 <= harbour <= 0.6:
            raise ValueError("City(): size liegt zwischen 8 und 120, harbour zwischen 0 und 0.6")
        self.size, self.style, self.height = float(size), style, max(0.5, float(height))
        self.density, self.neon, self.traffic = float(density), float(neon), max(0.0, float(traffic))
        self.types = {**BUILDINGS, **HARBOUR}
        for name, v in (buildings or {}).items():
            if name not in self.types:
                raise ValueError(f"City(): Gebäude „{name}“ gibt es nicht. Möglich: {', '.join(self.types)}")
            self.types[name] = max(0.0, float(v))
        s = self.size
        self.coast = s * (1 - harbour)
        self.center = (s * rng.uniform(0.35, 0.65), self.coast * rng.uniform(0.35, 0.6))
        self.solids: list = []                            # one entry per building: (kind, faces and lines in 3D)
        self.streets: list = []                           # (x0, y0, x1, y1, width)
        site = [(0, 0), (s, 0), (s, s), (0, s)]
        self._ground = -0.55 if harbour > 0 else 0.0
        if harbour > 0:
            land = _clip(site, 0, -1, -self.coast)
            tree = ("schnitt", (0.0, 1.0), self._harbour(s), ("sockel", land, self._land(land)))
        else:
            tree = ("sockel", site, self._land(site))
        self.site, self.tree = site, tree

    # ------------------------------------------------------------ layout
    def _land(self, land):
        if self.style != "stern":
            return self._streets(_inset(land, 0.35), 0)
        cx, cy = self.center                              # avenues through one square
        cuts = [math.pi * (k + self.rng.uniform(-0.12, 0.12)) / 3 + 0.35 for k in range(3)]

        def star(poly, todo):
            if not todo:
                return self._streets(poly, 1)
            return self._cut(poly, -math.sin(todo[0]), math.cos(todo[0]), (cx, cy), 1.3, lambda p: star(p, todo[1:]))
        return star(_inset(land, 0.35), cuts)

    def _cut(self, poly, nx, ny, at, gap, then):
        """Cut along a line through a point; a street of width gap remains."""
        c = nx * at[0] + ny * at[1]
        front, back = _clip(poly, nx, ny, c + gap / 2), _clip(poly, -nx, -ny, -c + gap / 2)
        street = ()
        if gap > 0.4 and front and back:
            on = [p[0] * -ny + p[1] * nx for p in poly]
            base = at[0] * -ny + at[1] * nx
            lo, hi = min(on), max(on)
            ends = []
            for t in (lo, hi):                            # the part of the line inside the polygon
                ends.append((at[0] + (t - base) * -ny, at[1] + (t - base) * nx))
            inside = self._inside(ends, poly)
            if inside:
                self.streets.append((*inside[0], *inside[1], gap))
                road = _clip(_clip(poly, nx, ny, c - gap / 2), -nx, -ny, -c - gap / 2)
                street = ((nx, ny, c, gap, road, self._traffic(*inside, gap)),)
        if not front or not back:
            return then(front or back) if (front or back) else None
        return ("schnitt", (nx, ny), then(front), then(back), *street)

    def _traffic(self, p, q, gap):
        """Cars, lamps and trees along a street from p to q → [(x, y, index)]."""
        rng, long, out = self.rng, math.dist(p, q), []
        if not self.traffic or long < 2.5 or gap < 0.7:
            return out
        ux, uy = (q[0] - p[0]) / long, (q[1] - p[1]) / long

        def put(kind, along, across, *more):
            x, y = p[0] + ux * along - uy * across, p[1] + uy * along + ux * across
            self.solids.append((kind, [(kind, (x, y), (ux, uy, *more))]))
            out.append((x, y, len(self.solids) - 1))
        for side in (-1, 1):
            t = rng.uniform(0.5, 1.5)
            while t < long - 0.6:                         # driving on the right, now and then a van
                if rng.random() < 0.75 * self.traffic:
                    put("auto", t, side * gap * 0.2, side, rng.random() < 0.2)
                t += rng.uniform(0.75, 1.9)
            t = rng.uniform(0.6, 1.4)
            while t < long - 0.5:
                if rng.random() < self.traffic:
                    if rng.random() < 0.3:
                        put("laterne", t, side * gap * 0.46, side)
                    else:
                        put("strassenbaum", t, side * gap * 0.46, rng.uniform(0.15, 0.23))
                t += rng.uniform(1.0, 2.0)
        return out

    @staticmethod
    def _inside(ends, poly):
        (x0, y0), (x1, y1) = ends
        lo, hi = 0.0, 1.0
        for i, (bx, by) in enumerate(poly):
            ax, ay = poly[i - 1]
            nx, ny = -(by - ay), bx - ax
            p, q = nx * (x0 - ax) + ny * (y0 - ay), nx * (x1 - ax) + ny * (y1 - ay)
            if p < 0 and q < 0:
                return None
            if p < 0:
                lo = max(lo, p / (p - q))
            elif q < 0:
                hi = min(hi, p / (p - q))
        return [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t) for t in (lo, hi)] if hi > lo else None

    def _split(self, poly, skew=0.0, spread=0.12):
        """Cutting line across the longer direction → (nx, ny, point)."""
        ux, uy, a0, a1, b0, b1 = _frame(poly)
        t = 0.5 + self.rng.uniform(-spread, spread)
        a, b = a0 + (a1 - a0) * t, b0 + (b1 - b0) * t
        ca, cb = (a, (b0 + b1) / 2) if a1 - a0 >= b1 - b0 else ((a0 + a1) / 2, b)
        nx, ny = (ux, uy) if a1 - a0 >= b1 - b0 else (-uy, ux)
        w = self.rng.uniform(-skew, skew)
        nx, ny = nx * math.cos(w) - ny * math.sin(w), nx * math.sin(w) + ny * math.cos(w)
        return nx, ny, (ca * ux - cb * uy, ca * uy + cb * ux)

    def _streets(self, poly, depth):
        if not poly:
            return None
        if _area(poly) < 34 * self.rng.uniform(0.8, 1.3):
            return self._block(poly)
        skew = 0.3 if self.style == "gewachsen" else 0.0
        nx, ny, at = self._split(poly, skew, 0.18 if skew else 0.1)
        return self._cut(poly, nx, ny, at, (1.25, 1.0, 0.8)[min(depth, 2)], lambda p: self._streets(p, depth + 1))

    def _block(self, poly):
        rng = self.rng
        if rng.random() < 0.16 * self.types["park"] or _area(poly) < 3:
            return ("haus", self._add("park", poly)) if self.types["park"] else None
        large = rng.random() < 0.18 and self.types["hochhaus"] + self.types["turm"] > 0      # one tower on the whole block

        def plots(p):
            if not p:
                return None
            if _area(p) < (17 if large else 4.6) * rng.uniform(0.75, 1.4):
                return ("haus", self._plot(p))
            nx, ny, at = self._split(p, 0.12 if self.style == "gewachsen" else 0.0, 0.1)
            return self._cut(p, nx, ny, at, 0.14, plots)
        return ("gehweg", poly, plots(_inset(poly, 0.22)))

    def _choose(self, table):
        names = [n for n in table if self.types[n] * table[n] > 0]
        return self.rng.choices(names, [self.types[n] * table[n] for n in names])[0] if names else None

    def _plot(self, poly):
        rng = self.rng
        x, y = _center(poly)
        far = math.hypot(x - self.center[0], y - self.center[1]) / (0.55 * self.size)
        mid = math.exp(-2.2 * far * far)                  # 1 in the centre
        quay = self.coast < self.size and y > self.coast - 5.5
        around = sum(math.dist(poly[i - 1], p) for i, p in enumerate(poly))
        if rng.random() > self.density or 4 * math.pi * _area(poly) / around ** 2 < 0.5:      # too pointed for a house
            return self._add("park", poly)
        kind = self._choose({"lager": 2.2, "block": 0.5, "silo": 1.2} if quay else
                            {"haus": 1.5 * (1 - mid), "block": 1.0, "hochhaus": 1.6 * mid, "turm": 1.5 * mid ** 2, "kirche": 0.7})
        if kind is None:
            return self._add("park", poly)
        return self._add(kind, poly, self.height * (0.12 + mid * rng.uniform(0.45, 1.0)))

    def _harbour(self, s):
        """Piers and ships in front of the coast (y > coast)."""
        rng, c = self.rng, self.coast
        deep = s - c
        leaves = []                                       # strips along x: water, pier, water …
        x = rng.uniform(1.5, 3.5)
        while x < s - 3:
            w, long = rng.uniform(2.4, 3.6), deep * rng.uniform(0.5, 0.8)
            if x + w > s - 1:
                break
            leaves.append((x, x + w, long))
            x += w + rng.uniform(4.2, 6.5)
        strips, last = [], 0.0
        for a, b, long in leaves:
            strips += [("wasser", last, a, 0), ("pier", a, b, long)]
            last = b
        strips.append(("wasser", last, s, 0))
        lamp = len(leaves) and rng.randrange(len(leaves))
        piers = 0
        nodes = []
        for kind, a, b, long in strips:
            if kind == "pier":
                poly = [(a, c), (b, c), (b, c + long), (a, c + long)]
                things, y = [], c + 0.4
                while y < c + long - 1.0:
                    d = min(rng.uniform(1.8, 2.8), c + long - 0.3 - y)
                    cell = [(a + 0.25, y), (b - 0.25, y), (b - 0.25, y + d), (a + 0.25, y + d)]
                    if y + d > c + long - 1.4 and piers == lamp and self.types["leuchtturm"] > 0:
                        what = "leuchtturm"
                    else:
                        what = self._choose({"container": 1.5, "kran": 0.6, "lager": 0.35})
                    if what:
                        things.append(("haus", self._add(what, cell, 1.6)))
                    y += d + 0.25
                nodes.append((a, b, ("sockel", poly, self._row(things, (0.0, 1.0)))))
                piers += 1
            else:
                ships, y = [], c + 0.8
                while b - a > 2.2 and y < s - 3.5:
                    long = min(rng.uniform(4.5, 9.0), s - 0.6 - y)
                    if rng.random() < 0.8 * min(1.25, self.types["schiff"]):
                        w = min(rng.uniform(1.3, 1.9), b - a - 0.6)
                        x0 = a + 0.3 + rng.random() * max(0.0, b - a - 0.6 - w)
                        ships.append(("haus", self._add("schiff", [(x0, y), (x0 + w, y), (x0 + w, y + long), (x0, y + long)])))
                    y += long + 1.0
                nodes.append((a, b, self._row(ships, (0.0, 1.0))))
        return self._row([n for _, _, n in nodes], (1.0, 0.0))

    @staticmethod
    def _row(nodes, n):
        """Things next to each other in the direction n."""
        tree = None
        for node in nodes:
            if node is not None:
                tree = node if tree is None else ("schnitt", n, node, tree)
        return tree

    # ------------------------------------------------------------ buildings
    def _add(self, kind, poly, height=1.0):
        """Build something on a convex plot; returns its index."""
        self._parts = []
        getattr(self, "_build_" + kind)(poly, max(FLOOR * 1.6, height))
        self.solids.append((kind, self._parts))
        return len(self.solids) - 1

    def _face(self, kind, pts, detail=None):
        self._parts.append((kind, pts, detail))

    def _line(self, kind, *pts, wall=None):
        """wall: normal of the wall the line lies on, it is drawn only if that wall is visible."""
        self._parts.append((kind, list(pts), ("linie", wall)))

    def _prism(self, poly, z0, z1, windows=None, roof="dach", kind="wand"):
        for i, (x1, y1) in enumerate(poly):
            x0, y0 = poly[i - 1]
            self._face(kind, [(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], windows)
        if roof:
            self._face(roof, [(x, y, z1) for x, y in poly])

    def _roof_things(self, rect, z):
        rng = self.rng
        _, _, _, _, a, b = rect
        r = rng.random()
        if min(a, b) < 0.45:
            return
        if r < 0.45:                                      # lift housing
            self._prism(_corners(rect, a * rng.uniform(-0.4, 0.4), b * rng.uniform(-0.3, 0.3), a * 0.3, b * 0.35), z, z + 0.35)
        elif r < 0.7:                                     # water tank on legs
            x, y = _corners(rect, a * 0.3, b * 0.2, 0, 0)[0]
            t = min(a, b) * 0.32
            for px, py in _ngon(x, y, t * 0.8, 4, 0.4):
                self._line("detail", (px, py, z), (px, py, z + 0.3))
            self._ring(x, y, t, t, z + 0.3, z + 0.75, n=10)
            self._ring(x, y, t, 0.0, z + 0.75, z + 1.0, "dach", n=10)
        elif r < 0.85:
            for k in range(rng.randint(1, 3)):
                self._prism(_corners(rect, a * (-0.5 + 0.45 * k), 0, a * 0.14, b * 0.3), z, z + 0.18)

    def _build_haus(self, poly, h):
        rect = _rect_in(poly, 0.12, 2.2)
        if rect is None:
            return self._build_park(poly, h)
        z = FLOOR * self.rng.randint(2, 4)
        c = _corners(rect)
        self._prism(c, 0, z, ("fenster", 0.42, 0.5), roof=None)
        rise = min(rect[5], 1.1) * self.rng.uniform(0.6, 0.95)
        a, b = _corners(rect, hb=0)[0], _corners(rect, hb=0)[1]
        (p0, p1, p2, p3), ra, rb = [(*p, z) for p in c], (*a, z + rise), (*b, z + rise)
        self._face("dach", [p0, p1, rb, ra], ("ziegel",))
        self._face("dach", [p2, p3, ra, rb], ("ziegel",))
        self._face("wand", [p1, p2, rb])
        self._face("wand", [p3, p0, ra])
        if self.rng.random() < 0.6:                       # chimney
            s = self.rng.choice((-1, 1))
            self._prism(_corners(rect, rect[4] * 0.45, s * rect[5] * 0.35, 0.09, 0.09), z + rise * 0.4, z + rise + 0.22)

    def _build_block(self, poly, h):
        self._prism(poly, 0, h, self._facade())
        rect = _rect_in(poly, 0.2)
        if rect:
            self._roof_things(rect, h)

    def _facade(self):
        return self.rng.choice((("fenster", 0.42, 0.5), ("fenster", 0.55, 0.62), ("fenster", 0.34, 0.42), ("band",), ("rippen", 0.24)))

    def _build_hochhaus(self, poly, h):
        rng, z, look = self.rng, 0.0, self._facade()
        h = h * 1.15
        levels = rng.randint(1, 4)
        for k in range(levels):
            top = h * (1 - 0.55 ** (k + 1)) / (1 - 0.55 ** levels)
            top = max(z + FLOOR, round(top / FLOOR) * FLOOR)
            self._prism(poly, z, top, look)
            smaller = _inset(poly, math.sqrt(_area(poly)) * rng.uniform(0.08, 0.14))
            z = top
            if not smaller or _area(smaller) < 0.8:
                break
            poly = smaller
        rect = _rect_in(poly, 0.1)
        if rect:
            self._roof_things(rect, z)
        self._sign(poly, z)

    def _build_turm(self, poly, h):
        rng, z = self.rng, FLOOR * 2
        self._prism(poly, 0, z, ("band",))
        x, y = _center(poly)
        reach = min(abs(self._gap(poly, i, x, y)) for i in range(len(poly)))
        h = h * rng.uniform(1.3, 1.7)
        n = rng.choice((4, 6, 8, 16))
        shape = _ngon(x, y, reach * 0.92, n, math.pi / 4 if n == 4 else 0.2)
        look = rng.choice((("rippen", 0.2), ("band",), ("fenster", 0.34, 0.45)))
        self._prism(shape, z, h, look)
        crown = rng.random()
        if crown < 0.45:                                  # pointed top
            top = h + reach * rng.uniform(1.2, 2.4)
            for k in range(n):
                self._face("dach", [(*shape[k - 1], h), (*shape[k], h), (x, y, top)])
            self._line("detail", (x, y, top), (x, y, top + 0.8))
        else:
            small = _ngon(x, y, reach * 0.6, n, math.pi / 4 if n == 4 else 0.2)
            self._prism(small, h, h + 0.6)
            self._line("detail", (x, y, h + 0.6), (x, y, h + 2.4))
            for k in range(3):
                w, u = 0.16 - 0.04 * k, h + 1.2 + 0.35 * k
                self._line("detail", (x - w, y + w, u), (x + w, y - w, u))
        if n == 4:
            self._sign(shape, h)

    @staticmethod
    def _gap(poly, i, x, y):
        (x0, y0), (x1, y1) = poly[i - 1], poly[i]
        return ((x1 - x0) * (y - y0) - (y1 - y0) * (x - x0)) / (math.hypot(x1 - x0, y1 - y0) or 1.0)

    def _sign(self, poly, top):
        """Neon letters, one above the other, on the walls."""
        from ..strokefont import stroke_paths
        rng = self.rng
        if rng.random() > self.neon or top < 2.2:
            return
        word = rng.choice(SIGNS)
        size = min(0.62, (top - 0.7) / (len(word) * 1.25))
        for i, (x1, y1) in enumerate(poly):
            x0, y0 = poly[i - 1]
            wide = math.hypot(x1 - x0, y1 - y0)
            if wide < size * 1.6:
                continue
            ux, uy = (x1 - x0) / wide, (y1 - y0) / wide
            normal = (uy, -ux)

            def at(u, v, ux=ux, uy=uy, x0=x0, y0=y0, wide=wide):
                a = wide * 0.5 - u               # seen from outside, the wall runs from right to left
                return (x0 + ux * a, y0 + uy * a, v)
            w, z1 = size * 0.62, top - 0.18
            z0 = z1 - len(word) * size * 1.25 - 0.12
            self._parts.append(("wand", [at(w, z0), at(-w, z0), at(-w, z1), at(w, z1)], None))
            for k, letter in enumerate(word):
                base = z1 - 0.1 - (k + 0.92) * size * 1.25
                for path in stroke_paths(letter, 0, 0, size, "sans", "center"):
                    self._line("neon", *[at(px, base - py) for px, py in path], wall=normal)

    def _build_kirche(self, poly, h):
        rect = _rect_in(poly, 0.15, 2.0)
        if rect is None or rect[5] < 0.4:
            return self._build_haus(poly, h)
        ux, uy, cx, cy, a, b = rect
        z, rise = 1.3, b * 1.1
        body = (ux, uy, cx + ux * a * 0.25, cy + uy * a * 0.25, a * 0.75, b * 0.8)
        c = _corners(body)
        self._prism(c, 0, z, ("rippen", 0.4), roof=None)
        p, q = _corners(body, hb=0)[:2]
        lo = [(*v, z) for v in c]
        self._face("dach", [lo[0], lo[1], (*q, z + rise), (*p, z + rise)], ("ziegel",))
        self._face("dach", [lo[2], lo[3], (*p, z + rise), (*q, z + rise)], ("ziegel",))
        self._face("wand", [lo[1], lo[2], (*q, z + rise)])
        self._face("wand", [lo[3], lo[0], (*p, z + rise)])
        self.tower = _corners(rect, -a * 0.72, 0, min(a * 0.24, b * 0.5), min(a * 0.24, b * 0.5))
        x, y = _center(self.tower)
        self._parts.append(("turmspitze", self.tower, (x, y, 2.6, 4.4)))

    def _build_lager(self, poly, h):
        rect = _rect_in(poly, 0.12, 3.0)
        if rect is None:
            return self._build_park(poly, h)
        z, (_, _, _, _, a, b) = FLOOR * 3, rect
        self._prism(_corners(rect), 0, z, ("tore",), roof="dach")
        n = max(2, round(a / 0.55))                       # saw-tooth roof
        step = 2 * a / n
        teeth = []
        for k in range(n):
            u = -a + k * step
            p, q = _corners(rect, u, 0, 0, None)[1:3], _corners(rect, u + step, 0, 0, None)[1:3]
            teeth.append([(*p[0], z), (*p[1], z), (*q[0], z), (*q[1], z)])
        self._parts.append(("saegezahn", teeth, (rect[0], rect[1], 0.42)))

    def _build_silo(self, poly, h):
        rect = _rect_in(poly, 0.1, 3.5)
        if rect is None:
            return self._build_park(poly, h)
        _, _, _, _, a, b = rect
        r = min(a, b) * 0.95
        n = max(1, int(a / r))
        tops = 2.0 + self.rng.random() * 1.2
        tubes = [(*_corners(rect, -a + (2 * k + 1) * a / n, 0, 0, 0)[0], min(r, a / n) * 0.97, tops) for k in range(n)]
        self._parts.append(("rohre", tubes, (rect[0], rect[1])))

    def _build_park(self, poly, h):
        self._face("park", [(x, y, 0.0) for x, y in poly])
        inner = _inset(poly, 0.25)
        if not inner:
            return
        trees = []
        xs, ys = [p[0] for p in inner], [p[1] for p in inner]
        for _ in range(int(_area(poly) * 5)):
            x, y = self.rng.uniform(min(xs), max(xs)), self.rng.uniform(min(ys), max(ys))
            if all(self._gap(inner, i, x, y) > 0 for i in range(len(inner))) and \
                    all((x - a) ** 2 + (y - b) ** 2 > 0.3 for a, b, _ in trees):
                trees.append((x, y, self.rng.uniform(0.24, 0.42)))
        self._parts.append(("baeume", trees, None))

    def _build_container(self, poly, h):
        rect = _rect_in(poly, 0.05, 2.0)
        if rect is None:
            return
        _, _, _, _, a, b = rect
        n = max(1, int(b / 0.3))
        rows = [(_corners(rect, 0, (-1 + (2 * k + 1) / n) * b, a * 0.92, b / n * 0.9), self.rng.randint(1, 4)) for k in range(n)]
        self._parts.append(("stapel", rows, (-rect[1], rect[0])))

    def _build_kran(self, poly, h):
        x, y = _center(poly)
        r, top = 0.42, self.rng.uniform(3.0, 4.2)
        legs = _ngon(x, y, r, 4, math.pi / 4)
        for k in range(4):                                # lattice tower
            (ax, ay), (bx, by) = legs[k - 1], legs[k]
            self._line("detail", (ax, ay, 0), (ax, ay, top))
            m = 5
            for j in range(m):
                z0, z1 = top * j / m, top * (j + 1) / m
                self._line("detail", (ax, ay, z0) if j % 2 else (bx, by, z0), (bx, by, z1) if j % 2 else (ax, ay, z1))
        self._prism(_ngon(x, y, r * 1.5, 4, math.pi / 4), top, top + 0.45, ("fenster", 0.3, 0.45))
        w = self.rng.uniform(0, math.tau)
        ux, uy = math.cos(w), math.sin(w)
        tip, back = (x + ux * 3.6, y + uy * 3.6, top + 1.5), (x - ux * 1.2, y - uy * 1.2, top + 0.7)
        mast = (x, y, top + 1.7)
        for p, q in (((x, y, top + 0.45), mast), (mast, tip), (mast, back), ((x, y, top + 0.45), tip), ((x, y, top + 0.45), back)):
            self._line("detail", p, q)
        self._line("detail", tip, (tip[0], tip[1], top * 0.45))

    def _build_leuchtturm(self, poly, h):
        x, y = _center(poly)
        r, z = min(0.6, math.sqrt(_area(poly)) * 0.35), 0.0
        for k in range(5):
            self._ring(x, y, r * (1 - 0.1 * k), r * (0.9 - 0.1 * k), z, z + 0.62, "wand" if k % 2 else "dach")
            z += 0.62
        self._ring(x, y, r * 0.62, r * 0.62, z, z + 0.08, "wand", True)
        self._ring(x, y, r * 0.36, r * 0.36, z + 0.08, z + 0.45, "neon_flaeche")
        self._ring(x, y, r * 0.44, 0.0, z + 0.45, z + 0.8, "dach")

    def _ring(self, x, y, r0, r1, z0, z1, kind="wand", lid=False, n=14):
        a, b = _ngon(x, y, r0, n), _ngon(x, y, r1, n)
        self._parts.append(("kegel", [(*p, z0) for p in a], ([(*p, z1) for p in b], kind, lid)))

    def _build_schiff(self, poly, h):
        (x0, y0), _, (x1, y1), _ = poly
        rng, w, long = self.rng, x1 - x0, y1 - y0
        g, deck = self._ground, 0.12 + 0.05 * long / 4
        bow = min(long * 0.28, w * 1.1)
        xm = (x0 + x1) / 2
        hull = [(x0 + w * 0.1, y0), (x1 - w * 0.1, y0), (x1, y0 + long * 0.12), (x1, y1 - bow), (x1 - w * 0.2, y1 - bow * 0.35),
                (xm, y1), (x0 + w * 0.2, y1 - bow * 0.35), (x0, y1 - bow), (x0, y0 + long * 0.12)]
        self._prism(hull, g, deck, ("rumpf",), roof="deck", kind="schiff")
        bridge = [(x0 + w * 0.18, y0 + long * 0.1), (x1 - w * 0.18, y0 + long * 0.1), (x1 - w * 0.18, y0 + long * 0.26),
                  (x0 + w * 0.18, y0 + long * 0.26)]
        rows = []
        if rng.random() < 0.65:                           # freighter: containers behind the bridge
            y = y0 + long * 0.31
            while y + 0.75 < y1 - bow:
                rows.append(([(x0 + w * 0.12, y), (x1 - w * 0.12, y), (x1 - w * 0.12, y + 0.65), (x0 + w * 0.12, y + 0.65)],
                             rng.randint(1, 3)))
                y += 0.75
        else:                                             # passenger ship: long decks
            rows = None
        self._parts.append(("aufbau", bridge, (deck, rows, long, w, x0, y0, y1 - bow)))

    # ------------------------------------------------------------ drawing
    def view(self, width, height, angle=math.pi / 4, pitch=0.62, margin=0.06, light=-0.9, shading=1.0, detail=1.0,
             zoom=1.0, focus=None):
        """Alle Teile von hinten nach vorne als CityPart(kind, points, tone, closed), eingepasst in width × height.

        angle: Blickrichtung (0 … TAU), pitch: Höhe des Blicks (PI / 2 = Stadtplan von oben), margin: Rand.
        light: Richtung des Lichts, gemessen vom Betrachter. shading: Dichte der Schraffur (0 = keine), detail: Fenster.
        zoom: 1 = ganze Stadt, ab etwa 2.3 füllt sie das Blatt; focus: Punkt (x, y) der Stadt in der Bildmitte.
        """
        if zoom <= 0:
            raise ValueError("City.view(): zoom muss größer als 0 sein")
        return _View(self, float(width), float(height), angle, pitch, margin, light, shading, detail, zoom, focus).parts


class _View:
    def __init__(self, city, width, height, angle, pitch, margin, light, shading, detail, zoom=1.0, focus=None):
        self.city, self.parts = city, []
        self.rng = _random.Random(7)
        ca, sa = math.cos(angle), math.sin(angle)
        sp, cp = math.sin(pitch), math.cos(pitch)
        s = city.size / 2
        top = max((p[2] for _, faces in city.solids for f in faces if f[0] in ("wand", "dach", "detail") for p in f[1]), default=1)
        self.toward = (sa, ca)                            # horizontal direction to the viewer
        self.light = (math.sin(angle + light), math.cos(angle + light))
        self.density, self.detail = max(0.0, shading), max(0.0, detail)

        def flat(x, y, z):
            x, y = x - s, y - s
            return x * ca - y * sa, (x * sa + y * ca) * sp - z * cp
        pts = [flat(x, y, city._ground) for x, y in city.site]
        pts += [flat(*city.center, top)]
        x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
        y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
        k = min(width * (1 - 2 * margin) / (x1 - x0), height * (1 - 2 * margin) / (y1 - y0))
        ox, oy = width / 2 - k * (x0 + x1) / 2, height / 2 - k * (y0 + y1) / 2
        self.frame = None
        if zoom != 1 or focus:                            # a closer look; parts outside the picture are left out
            x, y = focus or (s, min(s * 1.05, city.coast * 0.9))
            k *= zoom
            a, b = flat(x, y, top * 0.12)
            ox, oy = width / 2 - k * a, height / 2 - k * b
            self.frame = (width, height)
        self.scale = k

        def project(p):
            a, b = flat(*p)
            return ox + k * a, oy + k * b
        self.project = project
        if city._ground < 0:
            self.face("wasser", [(x, y, city._ground) for x, y in city.site])
            self.waves()
        self.walk(city.tree)

    # ---- order
    def walk(self, node):
        if node is None:
            return
        kind = node[0]
        if kind == "schnitt":
            _, (nx, ny), front, back, *street = node
            near_first = nx * self.toward[0] + ny * self.toward[1] < 0
            if street:
                self.street_shadow(*street[0][:5])
            self.walk(front if near_first else back)
            if street:
                for _, _, i in sorted(street[0][5], key=lambda t: t[0] * self.toward[0] + t[1] * self.toward[1]):
                    self.walk(("haus", i))
            self.walk(back if near_first else front)
        elif kind == "sockel":
            _, poly, child = node
            g = self.city._ground
            if g < 0:
                for i, (x1, y1) in enumerate(poly):
                    x0, y0 = poly[i - 1]
                    self.face("wand", [(x0, y0, g), (x1, y1, g), (x1, y1, 0), (x0, y0, 0)])
            self.face("boden", [(x, y, 0) for x, y in poly])
            if child is not None and _area(poly) > self.city.size * self.city.coast * 0.5:
                self.lanes()
            self.walk(child)
        elif kind == "gehweg":
            self.face("boden", [(x, y, 0) for x, y in node[1]])
            self.walk(node[2])
        elif kind == "haus":
            for part in self.city.solids[node[1]][1]:
                self.part(*part)

    def street_shadow(self, nx, ny, c, gap, road):
        """The houses on the sunny side darken a part of the street."""
        sun = nx * self.light[0] + ny * self.light[1]
        if self.density <= 0 or abs(sun) < 0.15 or gap < 0.7 or len(road) < 3:
            return
        side = 1 if sun > 0 else -1
        reach = gap * min(0.85, 0.3 + 0.75 * abs(sun)) / abs(sun)
        on = [p[1] * nx - p[0] * ny for p in road]
        edge, step = c + side * gap / 2 * 0.98, 0.15 / self.density
        lo, hi = min(on) - gap, max(on) + gap
        for k in range(int((hi - lo) / step)):
            t = lo + k * step
            x, y = nx * edge - ny * t, ny * edge + nx * t
            cut = City._inside([(x, y), (x - self.light[0] * reach, y - self.light[1] * reach)], road)
            if cut and math.dist(*cut) > 0.05:
                self.line("schatten", *((*p, 0) for p in cut))

    def emit(self, kind, pts, tone=1.0, closed=True):
        if self.frame:
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            if max(xs) < 0 or max(ys) < 0 or min(xs) > self.frame[0] or min(ys) > self.frame[1]:
                return
        self.parts.append(CityPart(kind, pts, tone, closed))

    def line(self, kind, *pts):
        self.emit(kind, [self.project(p) for p in pts], 0.0, False)

    def lanes(self):
        for x0, y0, x1, y1, w in self.city.streets:
            if w < 0.9:
                continue
            long = math.hypot(x1 - x0, y1 - y0)
            for k in range(int(long / 0.9)):
                a, b = (k + 0.2) * 0.9 / long, (k + 0.65) * 0.9 / long
                self.line("strasse", (x0 + (x1 - x0) * a, y0 + (y1 - y0) * a, 0), (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b, 0))

    def waves(self):
        c, rng = self.city, self.rng
        z = c._ground
        ux, uy = self.toward[1], -self.toward[0]          # horizontal on the screen
        for _ in range(int((c.size - c.coast) * c.size * 0.55 * self.density)):
            x, y, r = rng.uniform(0.6, c.size - 0.6), rng.uniform(c.coast + 0.3, c.size - 0.4), rng.uniform(0.15, 0.55)
            pts = []
            for k in range(7):
                t = (k / 3 - 1) * r
                px, py = x + ux * t, y + uy * t
                if 0.1 < px < c.size - 0.1 and c.coast < py < c.size - 0.1:
                    pts.append((px, py, z + 0.035 * math.sin(k * 1.6)))
            if len(pts) > 3:
                self.line("welle", *pts)

    # ---- faces
    def tone(self, pts):
        """Brightness of a flat face, 0 … 1."""
        a, b, c = pts[0], pts[1], pts[2]
        u, v = [q - p for p, q in zip(a, b)], [q - p for p, q in zip(a, c)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        size = math.sqrt(sum(q * q for q in n)) or 1.0
        side = (n[0] * self.light[0] + n[1] * self.light[1]) / size
        return max(0.0, min(1.0, 0.42 + 0.4 * side + 0.5 * max(0.0, n[2] / size)))

    def face(self, kind, pts, detail=None):
        """A face with corners counter-clockwise seen from outside (y points down on the canvas)."""
        flat = [self.project(p) for p in pts]
        if _area(flat) <= 1e-4 * self.scale:                # turned away from the viewer
            return False
        tone = self.tone(pts)
        self.emit(kind, flat, tone)
        if kind in ("wand", "schiff", "dach", "deck") and len(pts) == 4:
            self.decorate(kind, pts, tone, detail)
        elif kind in ("wand", "dach") and len(pts) == 3 and tone < 0.45:
            self.shade_triangle(pts, tone)
        return True

    def decorate(self, kind, pts, tone, detail):
        a, b, c, d = pts
        wide = math.dist(a, b)
        tall = math.dist(b, c)
        if min(wide, tall) < 1e-6:
            return

        def at(u, v):
            return tuple((p + (q - p) * u) * (1 - v) + (s + (r - s) * u) * v for p, q, r, s in zip(a, b, c, d))
        name = detail[0] if detail else None
        # a wall seen almost edge-on gets fewer strokes, otherwise the pen would draw a black bar
        seen = max(0.02, min(1.0, abs(self.project(a)[0] - self.project(b)[0]) / (wide * self.scale) * 1.4))
        if kind != "dach" and self.density > 0 and tone < 0.45:      # shading: upright strokes
            gap = 0.13 / self.density * (0.65 + 1.6 * tone)
            n = int(wide * seen / gap)
            for k in range(1, n):
                self.line("schatten", at(k / n, 0), at(k / n, 1))
        if name == "ziegel" and self.density > 0:
            flat = min(1.0, 1.3 * _area([self.project(p) for p in pts]) / (wide * tall * self.scale ** 2))      # seen edge-on
            n = int(wide * flat / (0.16 / self.density * (0.7 + 1.1 * tone)))
            for k in range(1, n):
                self.line("ziegel", at(k / n, 0.04), at(k / n, 0.96))
        if self.detail <= 0 or name is None or (seen < 0.3 and kind != "dach"):
            return
        floors = max(1, int(round(tall / FLOOR)))
        if name == "fenster":
            step, part = detail[1] / self.detail, detail[2]
            n = int((wide - 0.1) / step)
            if n < 1:
                return
            left = (wide - n * step) / 2
            for f in range(floors):
                v0, v1 = (f + 0.28) / floors, (f + 0.8) / floors
                for k in range(n):
                    u0 = (left + (k + (1 - part) / 2) * step) / wide
                    u1 = u0 + part * step / wide
                    self.emit("fenster", [self.project(at(u, v)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))],
                              self.rng.random())
        elif name == "band":
            m = 0.07 / wide
            for f in range(floors):
                v0, v1 = (f + 0.35) / floors, (f + 0.8) / floors
                if wide > 0.3:
                    self.emit("fenster", [self.project(at(u, v)) for u, v in ((m, v0), (1 - m, v0), (1 - m, v1), (m, v1))],
                              self.rng.random())
        elif name == "rippen":
            n = max(1, int(wide / (detail[1] / self.detail)))
            for k in range(1, n):
                self.line("detail", at(k / n, 0.02), at(k / n, 0.97))
        elif name == "tore":
            n = max(1, int(wide / 0.8))
            for k in range(n):
                u0, u1 = (k + 0.2) / n, (k + 0.8) / n
                self.emit("fenster", [self.project(at(u, v)) for u, v in ((u0, 0), (u1, 0), (u1, 0.6), (u0, 0.6))], 0.1)
        elif name == "rumpf":
            self.line("detail", at(0, 0.72), at(1, 0.72))

    def shade_triangle(self, pts, tone):
        if self.density <= 0:
            return
        a, b, c = pts
        n = int(math.dist(a, b) / (0.13 / self.density * (0.65 + 1.6 * tone)))
        for k in range(1, n):
            t = k / n
            foot = tuple(p + (q - p) * t for p, q in zip(a, b))
            m = min(t, 1 - t) * 2                         # height of the triangle above this point
            mid = tuple((p + q) / 2 for p, q in zip(a, b))
            self.line("schatten", foot, tuple(f + (r - o) * m for f, r, o in zip(foot, c, mid)))

    def box(self, poly, z0, z1, look=None, roof="dach", kind="wand"):
        for i, (x1, y1) in enumerate(poly):
            x0, y0 = poly[i - 1]
            self.face(kind, [(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], look)
        self.face(roof, [(x, y, z1) for x, y in poly])

    def tube(self, low, high, kind="wand", lid=False):
        """Cylinder or cone, drawn as one outline plus shading instead of many edges."""
        n = len(low)
        seen = [i for i in range(n) if _area([self.project(p) for p in (low[i - 1], low[i], high[i], high[i - 1])]) > 1e-9]
        if not seen:
            return
        start = next((i for i in seen if (i - 1) % n not in seen), seen[0])
        run = [start]
        while (run[-1] + 1) % n in seen and len(run) < n:
            run.append((run[-1] + 1) % n)
        ring = [(run[0] - 1) % n] + run
        flat = [self.project(low[i]) for i in ring] + [self.project(high[i]) for i in reversed(ring)]
        role = "neon" if kind == "neon_flaeche" else kind
        self.emit(role, flat, 0.75)
        if self.density > 0 and kind != "neon_flaeche":
            for i in run[:-1]:
                j = (i + 1) % n
                t = self.tone([low[i], low[j], high[j]] if high[i] != high[j] or low[i] != low[j] else [low[i], low[j], high[i]])
                if t < 0.45:
                    self.line("schatten", low[i], high[i])
        if lid:
            self.face("dach", high)

    # ---- parts whose inner order depends on the direction of view
    def part(self, kind, pts, extra):
        if extra and extra[0] == "linie":
            wall = extra[1]
            if wall is None or wall[0] * self.toward[0] + wall[1] * self.toward[1] > 0.02:
                self.line(kind, *pts)
        elif kind == "kegel":
            high, role, lid = extra
            self.tube(pts, high, role, lid)
        elif kind == "turmspitze":
            x, y, z, top = extra
            self.box(pts, 0, z, ("rippen", 0.35))
            for i in range(4):
                self.face("dach", [(*pts[i - 1], z), (*pts[i], z), (x, y, top)])
            self.line("detail", (x, y, top), (x, y, top + 0.35))
        elif kind == "saegezahn":
            ux, uy, rise = extra
            for p0, p1, q0, q1 in (pts if ux * self.toward[0] + uy * self.toward[1] > 0 else pts[::-1]):
                t0, t1 = (q0[0], q0[1], q0[2] + rise), (q1[0], q1[1], q1[2] + rise)
                self.face("dach", [p1, p0, t0, t1])
                self.face("wand", [q0, q1, t1, t0], ("fenster", 0.4, 0.7))
                self.face("wand", [p0, q0, t0])
                self.face("wand", [q1, p1, t1])
        elif kind == "rohre":
            ux, uy = extra
            for x, y, r, top in (pts if ux * self.toward[0] + uy * self.toward[1] > 0 else pts[::-1]):
                a = _ngon(x, y, r, 18)
                self.tube([(*p, 0) for p in a], [(*p, top) for p in a])
                self.face("dach", [(*p, top) for p in a])
        elif kind == "baeume":
            for x, y, r in sorted(pts, key=lambda p: p[0] * self.toward[0] + p[1] * self.toward[1]):
                self.line("baum", (x, y, 0), (x, y, r))
                cx, cy = self.project((x, y, r * 1.9))
                k = r * self.scale
                wild = [1 + 0.1 * self.rng.uniform(-1, 1) for _ in range(12)]
                self.emit("baum", [(cx + k * w * math.cos(math.tau * i / 12), cy + k * w * math.sin(math.tau * i / 12))
                                   for i, w in enumerate(wild)], self.rng.uniform(0.5, 1.0))
        elif kind == "strassenbaum":
            self.part("baeume", [(*pts, extra[2])], None)
        elif kind == "laterne":
            (x, y), (ux, uy, side) = pts, extra
            self.line("detail", (x, y, 0), (x, y, 0.75), (x + uy * side * 0.2, y - ux * side * 0.2, 0.8))
        elif kind == "auto":
            (x, y), (ux, uy, side, van) = pts, extra
            ux, uy = ux * side, uy * side
            self.box(_corners((ux, uy, x, y, 0.27, 0.12)), 0, 0.3 if van else 0.13, None, "auto", "auto")
            if not van:
                self.box(_corners((ux, uy, x, y, 0.27, 0.12), -0.04, 0, 0.14, 0.1), 0.13, 0.23, None, "auto", "auto")
        elif kind == "stapel":
            nx, ny = extra
            for poly, n in (pts if nx * self.toward[0] + ny * self.toward[1] > 0 else pts[::-1]):
                for k in range(n):
                    self.box(poly, k * 0.42, (k + 1) * 0.42, ("rippen", 0.22), "dach")
        elif kind == "aufbau":
            deck, rows, long, w, x0, y0, end = extra
            x1 = x0 + w
            if rows is None:
                things = [([(x0 + w * (0.12 + 0.07 * k), y0 + long * (0.08 + 0.05 * k)), (x1 - w * (0.12 + 0.07 * k), y0 + long * (0.08 + 0.05 * k)),
                            (x1 - w * (0.12 + 0.07 * k), end - 0.12 * long * k), (x0 + w * (0.12 + 0.07 * k), end - 0.12 * long * k)],
                           deck + 0.34 * k, deck + 0.34 * (k + 1), ("fenster", 0.26, 0.5)) for k in range(3)]
                for poly, z0, z1, look in things:
                    self.box(poly, z0, z1, look)
                x, y = (x0 + x1) / 2, y0 + long * 0.45
                a, z = _ngon(x, y, w * 0.13, 12), deck + 1.02
                self.tube([(*p, z) for p in a], [(*p, z + 0.6) for p in a])
                self.face("dach", [(*p, z + 0.6) for p in a])
                return
            blocks = [(pts, 3, 0.36, ("fenster", 0.3, 0.5))] + [(poly, n, 0.32, ("rippen", 0.2)) for poly, n in rows]
            for poly, n, h, look in (blocks if self.toward[1] > 0 else blocks[::-1]):
                for k in range(n):
                    self.box(poly, deck + k * h, deck + (k + 1) * h, look)
        else:
            self.face(kind, pts, extra)

