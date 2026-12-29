"""Growth, clusters and skeletons: SmoothLife, Eden growth, percolation, medial axis.

SmoothLife      Conway's Life without a grid – Stephan Rafler 2011, https://arxiv.org/abs/1111.1567 (needs numpy)
EdenGrowth      a colony that grows at a random spot of its edge – Murray Eden 1961,
                https://projecteuclid.org/euclid.bsmsp/1200512888; every cell inherits a mutating trait
percolation()   clusters of open cells and the one that crosses the whole field,
                threshold ≈ 0.5927 on the square grid, https://en.wikipedia.org/wiki/Percolation_threshold
skeleton()      the middle line of a shape: Voronoi edges of its rim, pruned by the length of rim between the two
                nearest points (chord residual), Ogniewicz & Kübler 1995, https://doi.org/10.1016/0031-3203(94)00105-U
"""
from __future__ import annotations

import math
import random as _random

from ..tools import point_in_polygon, tool
from .patterns import delaunay


def _numpy(name):
    try:
        import numpy as np
        return np
    except ImportError:
        raise ValueError(f"{name}() braucht numpy: pip install numpy") from None


# ---------------------------------------------------------------------------- SmoothLife
# birth from, birth to, death from, death to, softness of the edge n, softness of the edge m, dt
_SMOOTH = {
    "gleiter": (0.278, 0.365, 0.267, 0.445, 0.028, 0.147, 1.0),
    "waben": (0.257, 0.336, 0.365, 0.549, 0.028, 0.147, 0.15),
    "labyrinth": (0.20, 0.30, 0.28, 0.46, 0.06, 0.147, 0.2),
}


@tool("Simulation", needs_rng=True)
class SmoothLife:
    """SmoothLife: das Game of Life ohne Kästchen, mit runden Zellen und Gleitern in alle Richtungen (braucht numpy).

    w = SmoothLife(256, 256, "gleiter"); w.step(); image(colorize(w.field(), pal), 0, 0, width, height)
    style: "gleiter", "waben", "labyrinth"; radius: Größe der Nachbarschaft in Zellen; cover: Anteil belebter Fläche
    am Start. Eigene Regel: birth=(von, bis), death=(von, bis), dt = Zeitschritt. w.paint(x, y) setzt neues Leben.
    """

    def __init__(self, cols, rows, style="gleiter", radius=12, cover=0.35, birth=None, death=None, dt=None, rng=None):
        self._np = np = _numpy("SmoothLife")
        rng = rng or _random.Random(1)
        if style not in _SMOOTH:
            raise ValueError(f"SmoothLife(): Unbekannter Stil {style!r}. Möglich: {', '.join(_SMOOTH)}")
        b1, b2, d1, d2, self._an, self._am, step = _SMOOTH[style]
        self.birth, self.death = tuple(birth or (b1, b2)), tuple(death or (d1, d2))
        self.dt = float(step if dt is None else dt)
        self.cols, self.rows, self.radius = int(cols), int(rows), float(radius)
        if self.radius < 3 or min(self.cols, self.rows) < 2 * self.radius:
            raise ValueError("SmoothLife(): radius muss mindestens 3 sein und zweimal in das Feld passen")
        if not 0 < self.dt <= 1:
            raise ValueError("SmoothLife(): dt muss zwischen 0 und 1 liegen")
        self._gen = np.random.default_rng(rng.getrandbits(64))
        y, x = np.ogrid[:self.rows, :self.cols]
        d = np.hypot(np.minimum(x, self.cols - x), np.minimum(y, self.rows - y))
        inner = np.clip(self.radius / 3 + 0.5 - d, 0, 1)
        outer = np.clip(self.radius + 0.5 - d, 0, 1) - inner
        self._inner, self._outer = (np.fft.rfft2(k / k.sum()) for k in (inner, outer))
        self.cells = np.zeros((self.rows, self.cols))
        spots = cover * self.cols * self.rows / (math.pi * (self.radius * 0.7) ** 2)
        for _ in range(max(1, round(spots))):
            self.paint(rng.uniform(0, self.cols), rng.uniform(0, self.rows))

    def paint(self, x, y, r=None):
        """Setzt an Zelle (x, y) eine runde Scheibe neues Leben (r = Radius in Zellen)."""
        np = self._np
        r = self.radius * 0.7 if r is None else float(r)
        n = math.ceil(r) + 1
        jj, ii = np.mgrid[-n:n + 1, -n:n + 1]
        disc = np.clip(r + 0.5 - np.hypot(ii, jj), 0, 1)
        rows, cols = (jj + int(round(y))) % self.rows, (ii + int(round(x))) % self.cols
        self.cells[rows, cols] = np.maximum(self.cells[rows, cols], disc)
        return self

    def step(self, n=1):
        """n Zeitschritte rechnen."""
        np = self._np

        def soft(v, edge, width):
            return 1 / (1 + np.exp(np.clip(-(v - edge) * 4 / width, -60, 60)))
        for _ in range(int(n)):
            f = np.fft.rfft2(self.cells)
            inner, outer = (np.fft.irfft2(f * k, s=self.cells.shape) for k in (self._inner, self._outer))
            alive = soft(inner, 0.5, self._am)
            low = self.birth[0] * (1 - alive) + self.death[0] * alive
            high = self.birth[1] * (1 - alive) + self.death[1] * alive
            target = soft(outer, low, self._an) * (1 - soft(outer, high, self._an))
            self.cells = np.clip(self.cells + self.dt * (target - self.cells), 0, 1)
        return self

    def field(self):
        """Zellen als Feld (Zeilen × Spalten, 0 … 1) für colorize() oder contour_lines()."""
        return self.cells.copy()


# ---------------------------------------------------------------------------- Eden growth
@tool("Wachstum", needs_rng=True)
class EdenGrowth:
    """Eden-Wachstum: eine Kolonie, die an zufälligen Stellen ihres Randes wächst, wie Flechten oder Bakterien.

    e = EdenGrowth(200, 200); e.step(500); image(colorize(e.traits(), pal), …)
    seeds: Liste von (spalte, zeile) oder Anzahl zufälliger Keime. mutation: wie stark sich das vererbte Merkmal
    (0 … 1, z. B. der Farbton) von Zelle zu Zelle ändert. compact: 0 = fransig, 1 = fast rund.
    e.traits() Merkmale, e.ages() Alter 0 … 1, e.colony(x, y) Nummer des Keims; freie Zellen ergeben den Wert empty.
    """

    def __init__(self, cols, rows, seeds=1, mutation=0.03, compact=0.3, mask=None, rng=None):
        self.cols, self.rows = int(cols), int(rows)
        if min(self.cols, self.rows) < 2:
            raise ValueError("EdenGrowth(): cols und rows müssen mindestens 2 sein")
        self.rng = rng or _random.Random(1)
        self.mutation, self.compact = float(mutation), max(0.0, min(1.0, float(compact)))
        self._free = [True] * (self.cols * self.rows)
        if mask is not None:                                 # grow only where mask(x, y) is true
            self._free = [bool(mask(i % self.cols, i // self.cols)) for i in range(self.cols * self.rows)]
        self.count, self._trait, self._age, self._from = 0, {}, {}, {}
        self._edge, self._place = [], {}
        if isinstance(seeds, (int, float)):
            open_cells = [i for i, f in enumerate(self._free) if f]
            if not open_cells:
                raise ValueError("EdenGrowth(): Die Maske lässt keine Zelle frei")
            n = int(seeds)
            spots = ([min(open_cells, key=lambda i: math.hypot(i % self.cols - self.cols / 2, i // self.cols - self.rows / 2))]
                     if n == 1 else self.rng.sample(open_cells, min(n, len(open_cells))))
        else:
            seeds = [(int(x), int(y)) for x, y in seeds]
            spots = [y * self.cols + x for x, y in seeds]
            if any(not (0 <= x < self.cols and 0 <= y < self.rows) for x, y in seeds):
                raise ValueError("EdenGrowth(): Ein Keim liegt außerhalb des Feldes")
        for k, i in enumerate(spots):
            self._settle(i, self.rng.random(), k)

    def _near(self, i):
        x, y = i % self.cols, i // self.cols
        if x:
            yield i - 1
        if x < self.cols - 1:
            yield i + 1
        if y:
            yield i - self.cols
        if y < self.rows - 1:
            yield i + self.cols

    def _settle(self, i, trait, colony):
        self._free[i] = False
        self._trait[i], self._age[i], self._from[i] = trait, self.count, colony
        self.count += 1
        if i in self._place:                                 # leave the edge: swap with the last one
            k, last = self._place.pop(i), self._edge.pop()
            if last != i:
                self._edge[k] = last
                self._place[last] = k
        for j in self._near(i):
            if self._free[j] and j not in self._place:
                self._place[j] = len(self._edge)
                self._edge.append(j)

    def step(self, n=1):
        """Lässt n Zellen wachsen (weniger, wenn alles voll ist)."""
        rng = self.rng
        for _ in range(int(n)):
            if not self._edge:
                break
            i = rng.choice(self._edge)
            if self.compact:                                 # prefer notches: best of a few, by occupied neighbours
                for _ in range(1 + int(4 * self.compact)):
                    j = rng.choice(self._edge)
                    if sum(k in self._trait for k in self._near(j)) > sum(k in self._trait for k in self._near(i)):
                        i = j
            parent = rng.choice([j for j in self._near(i) if j in self._trait])
            t = self._trait[parent] + rng.gauss(0, self.mutation)
            t = -t if t < 0 else 2 - t if t > 1 else t
            self._settle(i, min(1.0, max(0.0, t)), self._from[parent])
        return self

    @property
    def done(self):
        """True, wenn nichts mehr wachsen kann."""
        return not self._edge

    def _field(self, values, scale, empty):
        return [[values[i] * scale if (i := y * self.cols + x) in values else empty for x in range(self.cols)]
                for y in range(self.rows)]

    def traits(self, empty=0.0):
        """Vererbtes Merkmal jeder Zelle (Zeilen × Spalten, 0 … 1)."""
        return self._field(self._trait, 1, empty)

    def ages(self, empty=0.0):
        """Alter jeder Zelle: 0 = Keim, 1 = zuletzt gewachsen."""
        return self._field(self._age, 1 / max(1, self.count - 1), empty)

    def colony(self, x, y):
        """Nummer des Keims, zu dem Zelle (x, y) gehört, oder None."""
        return self._from.get(int(y) * self.cols + int(x))


# ---------------------------------------------------------------------------- percolation
@tool("Muster", needs_rng=True)
def percolation(cols, rows=None, p=0.5927, rng=None):
    """Perkolation: zufällig offene Zellen, die zu Inseln zusammenwachsen → (inseln, brücke).

    inseln: Zeilen × Spalten mit der Rangnummer der Insel (1 = größte), 0 = geschlossene Zelle.
    brücke: Rangnummer der Insel, die von oben bis unten reicht, sonst None. Der Umschlag liegt bei p ≈ 0,593.
    Statt cols auch ein Feld von Werten 0 … 1: Dann sind die Zellen unter p offen (für Animationen über p).
    """
    if isinstance(cols, (int, float)):
        rng = rng or _random.Random(1)
        w, h = int(cols), int(cols if rows is None else rows)
        values = [[rng.random() for _ in range(w)] for _ in range(h)]
    else:
        values = [[float(v) for v in row] for row in cols]
        h, w = len(values), len(values[0]) if values else 0
    if w < 1 or h < 1:
        raise ValueError("percolation(): Das Feld braucht mindestens eine Zelle")
    parent = list(range(w * h))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for y in range(h):
        for x in range(w):
            if values[y][x] >= p:
                continue
            i = y * w + x
            for j, ok in ((i - 1, x and values[y][x - 1] < p), (i - w, y and values[y - 1][x] < p)):
                if ok:
                    a, b = root(i), root(j)
                    parent[max(a, b)] = min(a, b)
    size = {}
    names = [[root(y * w + x) if values[y][x] < p else -1 for x in range(w)] for y in range(h)]
    for row in names:
        for n in row:
            if n >= 0:
                size[n] = size.get(n, 0) + 1
    rank = {n: k + 1 for k, n in enumerate(sorted(size, key=lambda n: (-size[n], n)))}
    rank[-1] = 0
    across = sorted(rank[n] for n in set(names[0]) & set(names[-1]) if n >= 0)
    return [[rank[n] for n in row] for row in names], across[0] if across else None


# ---------------------------------------------------------------------------- skeleton
@tool("Werkzeuge")
def skeleton(shape, spacing=6.0, prune=2.5):
    """Skelett einer Form (Medial-Achse): die Linie genau in der Mitte → Liste von ((x, y, r), (x, y, r)).

    shape: Vieleck [(x, y), …] oder mehrere Ringe, z. B. von text_paths() (Löcher zählen mit). r ist der Abstand
    zum Rand: Ein Kreis mit diesem Radius passt genau hinein. spacing: Punktabstand am Rand (kleiner = genauer),
    prune: wie viele Seitenäste wegfallen (1 = keine, 2.5 = üblich, 6 = nur der Hauptstamm).
    """
    shape = list(shape)
    if shape and isinstance(shape[0][0], (int, float)):
        shape = [shape]
    if spacing <= 0:
        raise ValueError("skeleton(): spacing muss größer als 0 sein")
    rings = []
    for ring in shape:
        ring = [(float(p[0]), float(p[1])) for p in ring]
        if len(ring) > 1 and math.dist(ring[0], ring[-1]) < 1e-9:
            ring.pop()
        if len(ring) > 2:
            rings.append(ring)
    pts, where, total = [], [], []                           # rim points, (ring, distance along it), ring lengths
    for k, ring in enumerate(rings):
        along = 0.0
        for a, b in zip(ring, ring[1:] + ring[:1]):
            d = math.dist(a, b)
            n = max(1, math.ceil(d / spacing)) if d > 1e-9 else 0
            for i in range(n):
                # a hair off the straight line: a perfect grid has no unique triangulation
                w = 1e-5 * spacing * math.sin(len(pts) * 12.9898)
                pts.append((a[0] + (b[0] - a[0]) * i / n + w, a[1] + (b[1] - a[1]) * i / n - w))
                where.append((k, along + d * i / n))
            along += d
        total.append(along)
    if len(pts) > 6000:
        raise ValueError(f"skeleton(): {len(pts)} Randpunkte sind zu viele, bitte spacing vergrößern")

    def inside(x, y):
        return sum(point_in_polygon(x, y, r) for r in rings) % 2 == 1
    sides = {}
    for a, b, c in delaunay(pts):
        (ax, ay), (bx, by), (cx, cy) = pts[a], pts[b], pts[c]
        det = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
        if abs(det) < 1e-12:
            continue
        sa, sb, sc = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy
        x = (sa * (by - cy) + sb * (cy - ay) + sc * (ay - by)) / det
        y = (sa * (cx - bx) + sb * (ax - cx) + sc * (bx - ax)) / det
        spot = (x, y, math.hypot(x - ax, y - ay))
        for i, j in ((a, b), (b, c), (c, a)):
            sides.setdefault((min(i, j), max(i, j)), []).append(spot)
    known, out = {}, []
    for (i, j), spots in sides.items():
        if len(spots) != 2:
            continue
        (ki, si), (kj, sj) = where[i], where[j]
        if ki == kj:                                         # neighbours on the rim belong to a side branch
            rim = abs(si - sj)
            rim = min(rim, total[ki] - rim)
            if rim < max(prune * math.dist(pts[i], pts[j]), 2.5 * spacing):
                continue
        ok = True
        for s in spots:
            if s not in known:
                known[s] = inside(s[0], s[1])
            ok = ok and known[s]
        if ok:
            out.append((spots[0], spots[1]))
    return out
