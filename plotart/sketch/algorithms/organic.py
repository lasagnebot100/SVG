"""3D & organic forms: isosurfaces, metaballs, growing surfaces, phyllotaxis.

isosurface()     "surface nets": one point per cell on the border, quads in between,
                 cf. https://0fps.net/2012/07/12/smooth-voxel-terrain-part-2/ (needs numpy)
metaballs()      balls that melt into each other, as a mesh (needs numpy)
SurfaceGrowth    a closed skin that keeps growing and has to fold; in the spirit of Andy Lomas'
                 Cellular Forms, https://research.gold.ac.uk/id/eprint/24732 (needs numpy)
phyllotaxis()    sunflower spirals, H. Vogel's formula, https://www.algorithmicbotany.org/papers/abop/abop-ch4.pdf
phyllotaxis3d()  the same on a solid of revolution; lathe() makes the solid itself (all pure Python)
"""
from __future__ import annotations

import math
import random as _random

from ..tools import tool

GOLDEN_ANGLE = 180 * (3 - math.sqrt(5))                      # 137.5077…°


def _numpy(name):
    try:
        import numpy as np
        return np
    except ImportError:
        raise ValueError(f"{name}() braucht numpy: pip install numpy") from None


# ---------------------------------------------------------------------------- isosurfaces
def _surface_nets(np, field, level, origin, cell):
    """Border between field > level and the rest → (vertices, quads), quads counter-clockwise seen from outside."""
    f = np.pad(np.asarray(field, float) - level, 1, constant_values=-1e12)   # closed at the walls
    full = f > 0
    shape = tuple(n - 1 for n in f.shape)
    total, count = np.zeros((*shape, 3)), np.zeros(shape)
    quads = []
    for axis in range(3):
        a = np.moveaxis(full, axis, 0)
        g = np.moveaxis(f, axis, 0)
        change = a[:-1] != a[1:]
        where = np.nonzero(change)
        g0, g1 = g[:-1][where], g[1:][where]
        t = g0 / (g0 - g1)
        o1, o2 = (axis + 1) % 3, (axis + 2) % 3
        base = np.empty((len(t), 3), dtype=np.intp)          # grid point where the edge starts
        others = [k for k in range(3) if k != axis]
        base[:, axis], base[:, others[0]], base[:, others[1]] = where
        spot = base.astype(float)
        spot[:, axis] += t
        ring = []
        for s1, s2 in ((0, 0), (-1, 0), (-1, -1), (0, -1)):  # the four cells around this edge
            c = base.copy()
            c[:, o1] += s1
            c[:, o2] += s2
            ring.append(c)
            np.add.at(total, tuple(c.T), spot)
            np.add.at(count, tuple(c.T), 1)
        ring = np.stack(ring, 1)
        leaving = np.moveaxis(full, axis, 0)[:-1][where]     # inside → outside along the axis
        ring[~leaving] = ring[~leaving][:, ::-1]
        quads.append(ring)
    quads = np.concatenate(quads)
    used = count > 0
    number = np.cumsum(used.ravel()).reshape(shape) - 1
    verts = total[used] / count[used][:, None] - 1
    verts = verts * cell + np.asarray(origin)
    faces = number[quads[..., 0], quads[..., 1], quads[..., 2]]
    return [tuple(v) for v in verts.tolist()], faces.tolist()


@tool("3D")
def isosurface(f, size=400, detail=32, level=0.0):
    """Fläche aus einer Formel: überall, wo f(x, y, z) größer als level ist, ist Material → (punkte, flächen) für mesh().

    punkte, flächen = isosurface(lambda x, y, z: 150 ** 2 - x * x - y * y - z * z); mesh(punkte, flächen, True)
    size: Kantenlänge des Würfels um den Ursprung oder (breite, höhe, tiefe), detail: Zellen je Kante.
    f bekommt numpy-Felder; für Sinus und Wurzel daher np.sin und np.sqrt verwenden (braucht numpy).
    """
    np = _numpy("isosurface")
    w, h, d = (float(size),) * 3 if isinstance(size, (int, float)) else map(float, size)
    detail = int(detail)
    if min(w, h, d) <= 0 or detail < 2:
        raise ValueError("isosurface(): size muss größer als 0 sein, detail mindestens 2")
    cell = max(w, h, d) / detail
    n = [max(2, round(v / cell) + 1) for v in (w, h, d)]
    origin = [-(k - 1) * cell / 2 for k in n]
    x, y, z = np.meshgrid(*(o + np.arange(k) * cell for o, k in zip(origin, n)), indexing="ij")
    try:
        field = np.broadcast_to(np.asarray(f(x, y, z), dtype=float), x.shape)
    except TypeError:                                        # a formula with math.sin & co.: point by point
        field = np.vectorize(f, otypes=[float])(x, y, z)
    return _surface_nets(np, field, float(level), origin, cell)


@tool("3D")
def metaballs(balls, cell=12.0, blend=2.0):
    """Metaballs: Kugeln, die bei Berührung verschmelzen → (punkte, flächen) für mesh() (braucht numpy).

    balls: Liste von (x, y, z, radius). cell: Feinheit (kleiner = glatter), blend: ab wann sie sich
    anziehen (1.2 = erst bei Berührung, 3 = schon von Weitem).
    """
    np = _numpy("metaballs")
    balls = [tuple(map(float, b)) for b in balls]
    cell, blend = float(cell), float(blend)
    if any(len(b) != 4 or b[3] <= 0 for b in balls):
        raise ValueError("metaballs(): Jede Kugel ist (x, y, z, radius) mit radius größer als 0")
    if cell <= 0 or blend <= 1:
        raise ValueError("metaballs(): cell muss größer als 0 sein, blend größer als 1")
    if not balls:
        return [], []
    low = [min(b[k] - b[3] * blend for b in balls) for k in range(3)]
    n = [math.ceil((max(b[k] + b[3] * blend for b in balls) - low[k]) / cell) + 1 for k in range(3)]
    if n[0] * n[1] * n[2] > 6_000_000:
        raise ValueError("metaballs(): cell ist für diese Ausdehnung zu klein")
    field = np.zeros(n)
    for x, y, z, r in balls:
        reach, part, axes = r * blend, [], []
        for k, c in enumerate((x, y, z)):                    # only the cells this ball can reach
            a = max(0, math.floor((c - reach - low[k]) / cell))
            b = min(n[k], math.ceil((c + reach - low[k]) / cell) + 1)
            part.append(slice(a, b))
            axes.append((low[k] + np.arange(a, b) * cell - c) ** 2)
        d2 = axes[0][:, None, None] + axes[1][None, :, None] + axes[2][None, None, :]
        field[tuple(part)] += np.maximum(0, 1 - d2 / reach ** 2) ** 3
    # with this level a ball on its own has exactly its radius
    return _surface_nets(np, field, (1 - 1 / blend ** 2) ** 3, low, cell)


# ---------------------------------------------------------------------------- growing surface
def _pairs3(np, p, r):
    """All pairs i < j closer than r → (i, j, vector from i to j, distance)."""
    cell = np.floor((p - p.min(axis=0)) / r).astype(np.int64)
    size = cell.max(axis=0) + 3
    code = (cell[:, 0] * size[1] + cell[:, 1]) * size[2] + cell[:, 2]
    order = np.argsort(code, kind="stable")
    ranked = code[order]
    who = np.arange(len(p))
    out_i, out_j = [], []
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            # three neighbouring cells along z lie next to each other in the sorted list
            near = code + (ox * size[1] + oy) * size[2]
            first = np.searchsorted(ranked, near - 1, "left")
            count = np.searchsorted(ranked, near + 1, "right") - first
            total = int(count.sum())
            if total:
                skip = np.repeat(np.cumsum(count) - count, count)
                out_i.append(np.repeat(who, count))
                out_j.append(order[np.repeat(first, count) + np.arange(total) - skip])
    i, j = np.concatenate(out_i), np.concatenate(out_j)
    keep = i < j
    i, j = i[keep], j[keep]
    v = p[j] - p[i]
    d = np.sqrt((v * v).sum(axis=1))
    keep = d < r
    return i[keep], j[keep], v[keep], d[keep]


@tool("Wachstum", needs_rng=True)
class SurfaceGrowth:
    """Wachsender 3D-Körper: Die Haut bekommt laufend neue Zellen, hat zu wenig Platz und faltet sich (braucht numpy).

    k = SurfaceGrowth(radius=60, spacing=10); k.grow(3000); mesh(*k.mesh, True)
    style: "falten" (überall gleich, wie Hirnkoralle) oder "knospen" (Spitzen wachsen schneller)
    spacing: Abstand der Zellen, growth: Anteil neuer Zellen je Schritt, stiffness: glättet (0 … 1).
    k.points, k.faces, k.height (Abstand jeder Zelle vom Mittelpunkt, 0 … 1, zum Einfärben)
    """

    def __init__(self, radius=60.0, spacing=10.0, style="falten", growth=0.02, stiffness=0.6, rng=None):
        self._np = np = _numpy("SurfaceGrowth")
        if style not in ("falten", "knospen"):
            raise ValueError('SurfaceGrowth(): style ist "falten" oder "knospen"')
        self.radius, self.spacing, self.style = float(radius), float(spacing), style
        if self.radius <= 0 or self.spacing <= 0:
            raise ValueError("SurfaceGrowth(): radius und spacing müssen größer als 0 sein")
        self.growth, self.stiffness = float(growth), float(stiffness)
        self._gen = np.random.default_rng((rng or _random.Random(1)).getrandbits(64))
        # half-edges: _next[(a, b)] = c for every triangle a, b, c
        g = (1 + math.sqrt(5)) / 2
        points = [(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g),
                  (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)]
        faces = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2),
                 (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11),
                 (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        points = [tuple(v / math.hypot(*p) for v in p) for p in points]
        while self.radius * 1.05 / math.sqrt(len(faces) / 20) > self.spacing * 1.4 and len(points) < 20000:
            middle, finer = {}, []

            def between(a, b):
                key = (min(a, b), max(a, b))
                if key not in middle:
                    m = [(u + v) / 2 for u, v in zip(points[a], points[b])]
                    points.append(tuple(v / math.hypot(*m) for v in m))
                    middle[key] = len(points) - 1
                return middle[key]
            for a, b, c in faces:
                ab, bc, ca = between(a, b), between(b, c), between(c, a)
                finer += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
            faces = finer
        self.points = np.array(points) * self.radius
        self.points += self._gen.normal(0, self.spacing * 0.05, self.points.shape)
        self._next: dict = {}
        self._degree = [0] * len(points)
        for t in faces:
            self._put(*t)
        for a, _b in self._next:
            self._degree[a] += 1

    def __len__(self):
        return len(self.points)

    def _put(self, a, b, c):
        self._next[a, b], self._next[b, c], self._next[c, a] = c, a, b

    def _split(self, a, b, new):
        """New cell in the middle of the edge a–b, then swap edges so that every cell keeps about six neighbours."""
        nx, deg = self._next, self._degree
        c, d = nx.pop((a, b)), nx.pop((b, a))
        self._put(a, new, c)
        self._put(new, b, c)
        self._put(b, new, d)
        self._put(new, a, d)
        deg.append(4)
        deg[c] += 1
        deg[d] += 1
        for p, q in ((a, c), (c, b), (b, d), (d, a)):
            r, s = nx[p, q], nx[q, p]
            if (r, s) in nx or deg[p] <= 4 or deg[q] <= 4:
                continue
            now = (deg[p] - 6) ** 2 + (deg[q] - 6) ** 2 + (deg[r] - 6) ** 2 + (deg[s] - 6) ** 2
            then = (deg[p] - 7) ** 2 + (deg[q] - 7) ** 2 + (deg[r] - 5) ** 2 + (deg[s] - 5) ** 2
            if then < now:
                del nx[p, q], nx[q, p]
                self._put(r, p, s)
                self._put(s, q, r)
                deg[p] -= 1
                deg[q] -= 1
                deg[r] += 1
                deg[s] += 1

    def _edges(self):
        e = self._np.array(list(self._next), dtype=self._np.intp)
        return e[e[:, 0] < e[:, 1]]

    @property
    def faces(self):
        """Dreiecke als Liste von (a, b, c)."""
        return [(a, b, c) for (a, b), c in self._next.items() if a < b and a < c]

    @property
    def mesh(self):
        """(punkte, flächen) für mesh()."""
        return [tuple(p) for p in self.points.tolist()], self.faces

    @property
    def height(self):
        """Abstand jeder Zelle vom Mittelpunkt, 0 (innen) … 1 (außen)."""
        np = self._np
        d = np.linalg.norm(self.points - self.points.mean(axis=0), axis=1)
        return ((d - d.min()) / max(1e-9, d.max() - d.min())).tolist()

    def step(self, n=1, limit=None):
        """n Schritte wachsen; limit: höchste Zahl der Zellen."""
        np = self._np
        for _ in range(int(n)):
            edges = self._edges()
            count = len(self.points)
            room = max(0, count * self.growth) if limit is None else min(count * self.growth, max(0, limit - count))
            new = int(room) + (self._gen.random() < room % 1)
            if new:
                v = self.points[edges[:, 0]] - self.points[edges[:, 1]]
                weight = np.sqrt((v * v).sum(axis=1)) ** 2
                if self.style == "knospen":                  # outer cells get most of the food
                    d = np.linalg.norm(self.points - self.points.mean(axis=0), axis=1)
                    d = (d - d.min()) / max(1e-9, d.max() - d.min())
                    weight = weight * (0.01 + (d[edges[:, 0]] + d[edges[:, 1]]) / 2) ** 3
                pick = self._gen.choice(len(edges), min(new, len(edges)), replace=False, p=weight / weight.sum())
                fresh = []
                for a, b in edges[pick].tolist():
                    if (a, b) in self._next:                 # may have been swapped away a moment ago
                        self._split(a, b, count + len(fresh))
                        fresh.append((self.points[a] + self.points[b]) / 2)
                if fresh:
                    self.points = np.concatenate([self.points, fresh])
                    edges = self._edges()
            self._move(edges)
        return self

    def grow(self, cells=2000, settle=20):
        """Wachsen, bis die Haut aus so vielen Zellen besteht, dann zur Ruhe kommen lassen."""
        cells = int(cells)
        while len(self.points) < cells and self.growth > 0:
            self.step(1, cells)
        for _ in range(int(settle)):
            self._move(self._edges())
        return self

    def _move(self, edges):
        np, p, s = self._np, self.points, self.spacing
        n = len(p)
        a, b = edges[:, 0], edges[:, 1]
        v = p[b] - p[a]
        d = np.sqrt((v * v).sum(axis=1)) + 1e-9
        pull = v * ((d - s) / d * 0.25)[:, None]             # springs along the edges
        i, j, w, e = _pairs3(np, p, s * 2.2)                 # everything nearby pushes away
        push = w * (((1 - e / (s * 2.2)) ** 2) * s * 0.25 / (e + 1e-9))[:, None]
        move = np.empty_like(p)
        degree = np.bincount(a, minlength=n) + np.bincount(b, minlength=n)
        for k in range(3):
            move[:, k] = (np.bincount(a, pull[:, k], n) - np.bincount(b, pull[:, k], n)
                          - np.bincount(i, push[:, k], n) + np.bincount(j, push[:, k], n))
            mean = (np.bincount(a, p[b, k], n) + np.bincount(b, p[a, k], n)) / degree
            move[:, k] += (mean - p[:, k]) * self.stiffness
        far = np.sqrt((move * move).sum(axis=1)) + 1e-9
        self.points = p + move * np.minimum(1, s * 0.3 / far)[:, None]


# ---------------------------------------------------------------------------- phyllotaxis
@tool("Mathe-Kunst")
def phyllotaxis(n, spacing=10.0, angle=GOLDEN_ANGLE, start=0):
    """Blattspirale wie in der Sonnenblume: n Punkte im goldenen Winkel → Liste von (x, y) um den Ursprung.

    angle: Winkel zwischen zwei Blättern in Grad; schon 137.3 oder 137.6 ergibt sichtbare Speichen.
    """
    a = math.radians(angle)
    return [(spacing * math.sqrt(i) * math.cos(i * a), spacing * math.sqrt(i) * math.sin(i * a))
            for i in range(int(start), int(start) + int(n))]


PROFILES = {
    "kugel": lambda t: (math.sin(math.pi * t), -math.cos(math.pi * t)),
    "halbkugel": lambda t: (math.sin(math.pi / 2 * t), -math.cos(math.pi / 2 * t)),
    "kegel": lambda t: (0.6 * t, 2 * t - 1),
    "zylinder": lambda t: (0.5, 2 * t - 1),
    "zapfen": lambda t: (0.62 * math.sin(math.pi * t ** 0.75) ** 0.7 if 0 < t < 1 else 0.0, 2 * t - 1),
}


def _profile(profile, name):
    f = PROFILES.get(profile) if isinstance(profile, str) else profile
    if not callable(f):
        raise ValueError(f"{name}(): Unbekanntes Profil {profile!r}. Möglich: {', '.join(PROFILES)}")
    return f


@tool("3D")
def lathe(profile, size=200.0, detail=32, steps=24):
    """Drehkörper wie von der Töpferscheibe (Vase, Zapfen) → (punkte, flächen) für mesh().

    profile: "kugel", "halbkugel", "kegel", "zylinder", "zapfen" oder eine Funktion t (0 oben … 1 unten) →
    (radius, höhe), jeweils mal size. Offene Enden werden verschlossen.
    """
    f = _profile(profile, "lathe")
    detail, steps = int(detail), int(steps)
    if detail < 3 or steps < 1:
        raise ValueError("lathe(): detail muss mindestens 3 sein, steps mindestens 1")
    verts, rings = [], []
    for i in range(steps + 1):
        r, h = f(i / steps)
        r, h = abs(r) * size, h * size
        if r < 1e-6 * abs(size):                             # the tip is a single point
            rings.append([len(verts)] * detail)
            verts.append((0.0, h, 0.0))
        else:
            rings.append(list(range(len(verts), len(verts) + detail)))
            verts += [(r * math.cos(math.tau * k / detail), h, r * math.sin(math.tau * k / detail))
                      for k in range(detail)]
    faces = []
    for a, b in zip(rings, rings[1:]):
        for k in range(detail):
            q = [a[k], b[k], b[(k + 1) % detail], a[(k + 1) % detail]]
            q = [v for i, v in enumerate(q) if v != q[i - 1]]
            if len(q) > 2:
                faces.append(q)
    if rings[0][0] != rings[0][1]:
        faces.append(rings[0][:])
    if rings[-1][0] != rings[-1][1]:
        faces.append(rings[-1][::-1])
    return verts, faces


@tool("Mathe-Kunst")
def phyllotaxis3d(n, size=200.0, profile="kugel", angle=GOLDEN_ANGLE):
    """Blattspirale auf einem Drehkörper (Kaktus, Zapfen) → Liste von (x, y, z, drehung, neigung).

    Die Punkte liegen überall gleich dicht, von oben nach unten. Ausrichten: translate(x, y, z); rotate_y(drehung);
    rotate_z(neigung) – danach zeigt die x-Achse von der Oberfläche weg.
    profile: "kugel", "halbkugel", "kegel", "zylinder", "zapfen" oder eine Funktion t (0 … 1) → (radius, höhe).
    """
    f = _profile(profile, "phyllotaxis3d")
    n = int(n)
    if n < 1:
        return []
    fine = 600
    line = [tuple(map(float, f(i / fine))) for i in range(fine + 1)]
    area = [0.0]                                             # surface between the top and every step
    for (r0, h0), (r1, h1) in zip(line, line[1:]):
        area.append(area[-1] + (abs(r0) + abs(r1)) / 2 * math.hypot(r1 - r0, h1 - h0))
    if area[-1] <= 0:
        raise ValueError("phyllotaxis3d(): Das Profil hat keine Oberfläche")
    out, k, turn = [], 0, math.radians(angle)
    for i in range(n):
        want = (i + 0.5) / n * area[-1]
        while area[k + 1] < want:
            k += 1
        t = (want - area[k]) / (area[k + 1] - area[k])
        (r0, h0), (r1, h1) = line[k], line[k + 1]
        r, h = r0 + (r1 - r0) * t, h0 + (h1 - h0) * t
        a = i * turn
        # the outward normal of the profile is (dh, -dr)
        out.append((r * math.cos(a) * size, h * size, r * math.sin(a) * size, -a, math.atan2(-(r1 - r0), h1 - h0)))
    return out
