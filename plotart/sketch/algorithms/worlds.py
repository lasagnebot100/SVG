"""Procedural worlds: eroded terrain with rivers, planets, caves and dungeons.

Terrain       mountains rise while rivers cut into them until both are in balance ("stream power law"). The implicit
              solution along the drainage tree follows Braun & Willett 2013, https://doi.org/10.1016/j.geomorph.2012.10.008,
              the idea for landscapes in computer graphics Cordonnier et al. 2016, https://doi.org/10.1111/cgf.12820
planet_image  a sphere with three-dimensional noise, clouds, atmosphere and rings
caves         cellular automaton that smooths noise into halls, joined by tunnels
dungeon       rooms from recursive cuts, joined by corridors
"""
from __future__ import annotations

import heapq
import math
import random as _random

from ..tools import tool
from .life import _numpy

CAT = "Muster"


# ---------------------------------------------------------------------------- noise in arrays
def _lattice(np, seed, ix, iy, iz=0):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + iz * 1274126177 + seed * 1103515245) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 16)) * 2246822519) & 0xFFFFFFFF
    return (h ^ (h >> 15)) / 4294967295.0


def _noise2(np, x, y, seed):
    cx, cy = np.floor(x), np.floor(y)
    fx, fy = x - cx, y - cy
    sx, sy = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)

    def slope(dx, dy):
        w = _lattice(np, seed, cx + dx, cy + dy) * 2 * np.pi
        return np.cos(w) * (fx - dx) + np.sin(w) * (fy - dy)
    a = slope(0, 0) * (1 - sx) + slope(1, 0) * sx
    b = slope(0, 1) * (1 - sx) + slope(1, 1) * sx
    return (a * (1 - sy) + b * sy) * 1.5                      # about −1 … 1


def _noise3(np, x, y, z, seed):
    cx, cy, cz = np.floor(x), np.floor(y), np.floor(z)
    fx, fy, fz = x - cx, y - cy, z - cz
    sx, sy, sz = (f * f * (3 - 2 * f) for f in (fx, fy, fz))
    out = 0.0
    for dz in (0, 1):
        for dy in (0, 1):
            k = (sz if dz else 1 - sz) * (sy if dy else 1 - sy)
            a, b = (_lattice(np, seed, cx + dx, cy + dy, (cz + dz).astype(np.int64)) for dx in (0, 1))
            out = out + k * (a + (b - a) * sx)
    return out * 2 - 1


def _fbm(np, noise, pos, seed, octaves=5, ridged=False):
    total, amp, norm = 0.0, 1.0, 0.0
    for k in range(octaves):
        n = noise(np, *(p * 2 ** k + 17.3 * k for p in pos), seed + 31 * k)
        total = total + amp * ((1 - 2 * np.abs(n)) if ridged else n)
        norm += amp
        amp *= 0.5
    return total / norm


# ---------------------------------------------------------------------------- terrain
_KINDS = ("gebirge", "insel", "inseln", "huegel", "schlucht")


@tool(CAT, needs_rng=True)
class Terrain:
    """Gelände mit Tälern, Graten und Flüssen, die wirklich ins Meer führen (braucht numpy).

    welt = Terrain(200, 200, "insel"); image(welt.image(), 0, 0, width, height)
    for weg, breite in welt.rivers(width, height): stroke_weight(breite); polyline(weg)
    kind: "gebirge", "insel", "inseln", "huegel" oder "schlucht". erosion 0 … 1: wie stark Flüsse einschneiden,
    sea: Meereshöhe 0 … 0.9, scale: Größe der Formen. welt.height[y][x] (0 … 1) passt zu contour_lines(),
    welt.flow ist die Wassermenge, welt.biomes() die Landschaft je Feld.
    """

    def __init__(self, cols=200, rows=200, kind="gebirge", erosion=0.45, sea=None, scale=3.0, rng=None):
        self._np = np = _numpy("Terrain")
        self.cols, self.rows = int(cols), int(rows)
        if kind not in _KINDS:
            raise ValueError(f"Terrain(): kind ist {', '.join(_KINDS)}")
        if min(self.cols, self.rows) < 16 or self.cols * self.rows > 640_000:
            raise ValueError("Terrain(): zwischen 16 × 16 und 800 × 800 Feldern")
        self.kind, self.erosion, self.scale = kind, min(1.0, max(0.0, float(erosion))), max(0.2, float(scale))
        self.sea = float({"insel": 0.12, "inseln": 0.2}.get(kind, 0.0) if sea is None else sea)
        if not 0 <= self.sea < 0.95:
            raise ValueError("Terrain(): sea liegt zwischen 0 und 0.95")
        self.seed = (rng or _random.Random(1)).getrandbits(30)
        steps = [k for k in (8, 4, 2, 1) if min(self.cols, self.rows) // k >= 24] or [1]
        h = None
        for k in steps:                                       # coarse first: large valleys, then fine ones
            c, r = max(2, -(-self.cols // k)), max(2, -(-self.rows // k))
            uplift, start = self._shape(c, r)
            h = start if h is None else self._bend(self._resize(h, c, r), k) + 0.02 * _noise2(np, *self._grid(c, r, 9.0), self.seed + 77)
            if self.erosion > 0:
                for _ in range({1: 3, 2: 5}.get(k, 14)):
                    h = self._erode(h, uplift, k)
                    for _ in range(3):
                        h = self._thermal(h)
        h = self._bend(h, 1)
        lo, hi = float(h.min()), float(h.max())
        h = (h - lo) / max(hi - lo, 1e-9)
        if kind == "schlucht":                                # high plains with steps of hard rock
            h = h ** 0.5 * 7
            f = h - np.floor(h)
            h = (np.floor(h) + 0.25 * f + 0.75 * np.clip((f - 0.55) / 0.45, 0, 1) ** 2) / 7
        self.height = h
        self.relief = {"huegel": 0.13, "insel": 0.24, "inseln": 0.2, "schlucht": 0.26}.get(kind, 0.24)    # height : width
        order, parent = self._drain(self.height, self.sea)
        self._order, self._parent = order, parent
        self.flow = self._collect(order, parent, np.ones(h.size)).reshape(h.shape)

    def _grid(self, c, r, scale):
        np = self._np
        y, x = np.mgrid[:r, :c]
        side = max(self.cols, self.rows)
        return (x + 0.5) / c * self.cols / side * scale, (y + 0.5) / r * self.rows / side * scale

    def _shape(self, c, r):
        """Uplift (how fast the ground rises) and the first height."""
        np, seed = self._np, self.seed
        x, y = self._grid(c, r, self.scale)
        base = _fbm(np, _noise2, (x, y), seed, 5)
        ridge = _fbm(np, _noise2, (x + 0.4 * base, y - 0.4 * base), seed + 5, 5, True)
        u, v = np.meshgrid((np.arange(c) + 0.5) / c * 2 - 1, (np.arange(r) + 0.5) / r * 2 - 1)
        edge = np.sqrt(u * u + v * v)
        if self.kind == "insel":
            land = np.clip(1.15 - 1.25 * edge + 0.6 * base, 0, 1)
        elif self.kind == "inseln":
            land = np.clip(0.16 + 1.5 * base + 0.35 * (0.6 - edge), 0, 1)
        elif self.kind == "huegel":
            land = np.clip(0.5 + 0.55 * base, 0.02, 1)
        elif self.kind == "schlucht":
            land = np.clip(0.72 + 0.25 * base, 0.1, 1)
        else:
            land = np.clip(0.42 + 0.35 * base + 0.35 * ridge, 0.02, 1)
        start = land * (0.55 + 0.3 * ridge + (0.15 * base if self.kind != "schlucht" else 0))
        return land, np.maximum(start, 0) if self.kind != "huegel" else 0.3 * land

    def _resize(self, a, c, r):
        np = self._np
        y, x = np.linspace(0, a.shape[0] - 1, r), np.linspace(0, a.shape[1] - 1, c)
        i, j = np.minimum(y.astype(int), a.shape[0] - 2), np.minimum(x.astype(int), a.shape[1] - 2)
        fy, fx = (y - i)[:, None], (x - j)[None]
        a00, a01, a10, a11 = a[i][:, j], a[i][:, j + 1], a[i + 1][:, j], a[i + 1][:, j + 1]
        return (a00 * (1 - fx) + a01 * fx) * (1 - fy) + (a10 * (1 - fx) + a11 * fx) * fy

    def _bend(self, h, k):
        """Push the picture around a little: the eight directions of the grid disappear, the valleys stay."""
        np = self._np
        r, c = h.shape
        y, x = np.mgrid[:r, :c].astype(float)
        for wave, far in ((26.0, 5.0), (9.0, 1.6)):
            u, v = np.mgrid[:r, :c]
            x += far * _noise2(np, v / wave, u / wave, self.seed + 200 + k)
            y += far * _noise2(np, v / wave + 50, u / wave, self.seed + 300 + k)
        x, y = np.clip(x, 0, c - 1.001), np.clip(y, 0, r - 1.001)
        i, j = y.astype(int), x.astype(int)
        fy, fx = y - i, x - j
        return (h[i, j] * (1 - fx) + h[i, j + 1] * fx) * (1 - fy) + (h[i + 1, j] * (1 - fx) + h[i + 1, j + 1] * fx) * fy

    def _drain(self, h, sea=None):
        """Water path from every cell to the edge or the sea → cells from low to high, next cell downhill.

        Priority flood (Barnes et al. 2014, https://doi.org/10.1016/j.cageo.2013.04.024): lakes get an outlet.
        """
        np = self._np
        r, c = h.shape
        w = c + 2                                             # a border of finished cells saves all checks
        flat = np.pad(h, 1).ravel().tolist()
        done = bytearray(b"\1") * len(flat)
        for y in range(1, r + 1):
            done[y * w + 1:y * w + c + 1] = bytes(c)
        parent = list(range(len(flat)))
        inside = np.zeros((r, c), bool)
        inside[0], inside[-1], inside[:, 0], inside[:, -1] = True, True, True, True
        if sea is not None:
            inside |= h <= sea
        elif self.kind in ("insel", "inseln"):
            inside |= h <= 1e-3
        ys, xs = np.nonzero(inside)
        heap = []
        for i in ((ys + 1) * w + xs + 1).tolist():
            done[i] = 1
            heap.append((flat[i], i))
        heapq.heapify(heap)
        near = ((1, 1.0), (-1, 1.0), (w, 1.0), (-w, 1.0), (w + 1, 0.7071), (w - 1, 0.7071), (1 - w, 0.7071), (-w - 1, 0.7071))
        order, rank = [], [len(flat)] * len(flat)
        push, pop = heapq.heappush, heapq.heappop
        while heap:
            level, i = pop(heap)
            rank[i] = len(order)
            order.append(i)
            here = flat[i]
            if parent[i] != i:                                # steepest way down among the cells already reached
                best = 0.0
                for d, k in near:
                    j = i + d
                    if rank[j] < rank[i]:
                        fall = (here - flat[j]) * k
                        if fall > best:
                            best, parent[i] = fall, j
            for d, _ in near:
                j = i + d
                if not done[j]:
                    done[j] = 1
                    parent[j] = i
                    push(heap, (max(level, flat[j]) + 1e-9, j))
        o = np.array(order)
        p = np.array(parent)[o]

        def small(a):
            return (a // w - 1) * c + a % w - 1
        return small(o), small(p)

    @staticmethod
    def _collect(order, parent, rain):
        """Amount of water passing through every cell."""
        flow = rain.tolist()
        for i, p in zip(order[::-1].tolist(), parent[::-1].tolist()):
            if p != i:
                flow[p] += flow[i]
        import numpy as np
        return np.array(flow)

    def _erode(self, h, uplift, k):
        """One long time step: uplift and river erosion in balance."""
        np = self._np
        order, parent = self._drain(h)
        flow = self._collect(order, parent, np.full(h.size, float(k * k)))
        r, c = h.shape
        side = max(self.cols, self.rows)
        away = np.zeros(h.size)
        away[order] = np.where((order // c != parent // c) & (order % c != parent % c), 1.4142, 1.0) * k / side
        x, y = self._grid(c, r, self.scale * 4)
        soft = 0.45 + 1.1 * _lattice(np, self.seed + k, *np.meshgrid(np.arange(c), np.arange(r))) + 0.5 * _noise2(np, x, y, self.seed + 9)
        # softer and harder rock: otherwise the rivers would follow the grid in straight lines
        cut = (0.1 + 1.6 * self.erosion) * 0.0022 * np.maximum(soft, 0.15).ravel() * np.sqrt(flow * (200 / side) ** 2) / np.maximum(away, 1e-9)
        rise = (h + 0.25 * uplift * (0.25 if self.kind == "schlucht" else 1)).ravel().tolist()
        cut = cut.tolist()
        out = h.ravel().tolist()
        for i, p in zip(order.tolist(), parent.tolist()):     # from the sea upwards
            if p != i:
                out[i] = (rise[i] + cut[i] * out[p]) / (1 + cut[i]) if rise[i] > out[p] else rise[i]
        return np.array(out).reshape(h.shape)

    def _thermal(self, h):
        """Loose rock slides down: softens the last single-cell spikes."""
        np = self._np
        p = np.pad(h, 1, mode="edge")
        mean = (p[1:-1, 2:] + p[1:-1, :-2] + p[2:, 1:-1] + p[:-2, 1:-1]) / 4
        return h + 0.35 * (mean - h)

    # ------------------------------------------------------------ results
    def rivers(self, width=None, height=None, amount=0.5):
        """Flüsse als [(Punkte, Breite), …] von der Quelle zur Mündung; amount 0 … 1: wie viele. Ohne Maße in Feldern."""
        np = self._np
        limit = 40 * (self.cols * self.rows / 40000) ** 0.5 * 10 ** (1.2 * (0.5 - amount) * 2)
        flow, tall = self.flow.ravel(), self.height.ravel()
        parent = np.arange(flow.size)
        parent[self._order] = self._parent
        wet = (flow >= limit) & (tall > self.sea)
        kids = np.zeros(flow.size, int)
        np.add.at(kids, parent[wet & (parent != np.arange(flow.size))], 1)
        sx = (width or self.cols) / self.cols
        sy = (height or self.rows) / self.rows
        out, used = [], np.zeros(flow.size, bool)
        starts = np.nonzero(wet & (kids == 0))[0]
        # longest first, so side streams end at the main river
        for i in sorted(starts.tolist(), key=lambda i: -tall[i]):
            path = [i]
            used[i] = True
            while parent[i] != i:
                i = int(parent[i])
                path.append(i)
                if used[i] or not wet[i]:
                    break
                used[i] = True
            if len(path) < 4:
                continue
            pts = [((i % self.cols + 0.5) * sx, (i // self.cols + 0.5) * sy) for i in path]
            for _ in range(2):                                # rounder than the grid; the ends stay
                pts = [pts[0]] + [((a[0] + 2 * b[0] + c[0]) / 4, (a[1] + 2 * b[1] + c[1]) / 4)
                                  for a, b, c in zip(pts, pts[1:], pts[2:])] + [pts[-1]]
            top = float(flow[path[-2]])
            out.append((pts, min(4.0, 0.55 * (top / limit) ** 0.4) * max(sx, 0.25) * 0.6))
        return out

    def slope(self):
        """Steilheit je Feld (0 = flach)."""
        np = self._np
        gy, gx = np.gradient(self.height * max(self.cols, self.rows) * self.relief)
        return np.hypot(gx, gy)

    def biomes(self):
        """Landschaft je Feld: 0 Tiefsee, 1 Flachwasser, 2 Strand, 3 Wiese, 4 Wald, 5 Fels, 6 Schnee."""
        np, h, sea = self._np, self.height, self.sea
        up = (h - sea) / max(1 - sea, 1e-9)
        steep = self.slope()
        x, y = self._grid(self.cols, self.rows, self.scale * 2.2)
        damp = _fbm(np, _noise2, (x, y), self.seed + 500, 4) + 0.12 * np.log10(np.maximum(self.flow, 1))
        out = np.where(damp > 0.12, 4, 3)
        out = np.where((up > (0.85 if self.kind == "huegel" else 0.5) + 0.12 * damp) | (steep > 1.15), 5, out)
        out = np.where((up > (1.1 if self.kind == "huegel" else 0.72) + 0.1 * damp) & (steep < 1.8), 6, out)
        if sea > 0:
            out = np.where((up < 0.025) & (steep < 0.8), 2, out)
            out = np.where(h <= sea, np.where(h < sea * 0.62, 0, 1), out)
        return out

    def image(self, colors=None, light=315.0, relief=1.0):
        """Farbbild mit Schummerung für image(). colors: sieben Farben (Reihenfolge wie bei biomes()) oder ein Verlauf."""
        from ..color import color_ramp, to_color
        np = self._np
        if colors is not None and len(colors) != 7:
            lut = np.array([[v / 255 for v in color_ramp(colors, k / 255).rgba[:3]] for k in range(256)])
            rgb = lut[(self.height * 255).astype(int)]
        else:
            if colors is None:
                colors = ["#1d4e74", "#3b86a8", "#e6d5a4", "#a9bf74", "#5c8a55", "#8f8577", "#f4f5f3"]
                if self.kind == "schlucht":
                    colors[3:] = ["#c98a55", "#a87a4a", "#b5583a", "#e2b583"]
            table = np.array([[v / 255 for v in to_color((c,)).rgba[:3]] for c in colors])
            rgb = table[self.biomes()]
            p = np.pad(rgb, ((1, 1), (1, 1), (0, 0)), mode="edge")       # soft borders between the landscapes
            rgb = (2 * rgb + p[1:-1, 2:] + p[1:-1, :-2] + p[2:, 1:-1] + p[:-2, 1:-1]) / 6
        shown = np.maximum(self.height, self.sea) * max(self.cols, self.rows) * self.relief * relief
        gy, gx = np.gradient(shown)
        a = math.radians(light)
        # light from the compass direction (0 = top), 45° high
        lit = (1 - gx * math.sin(a) + gy * math.cos(a)) / np.sqrt(1 + gx * gx + gy * gy) / math.sqrt(2)
        shade = np.clip(0.35 + 0.92 * lit, 0.25, 1.35)
        shade = np.where(self.height <= self.sea, 1.0, shade)
        return np.clip(rgb * shade[..., None], 0, 1)


# ---------------------------------------------------------------------------- planets
_PLANETS = {
    "erde": (["#0d2f5c", "#1f6b9a", "#e3cf9a", "#5f9150", "#2f6b3c", "#8a7a68", "#f5f7f8"], "#7db8ff"),
    "wueste": (["#5a2d1c", "#8e4a28", "#c67a42", "#e0a86a", "#f0cf9b", "#b86b3d"], "#ffb27d"),
    "eis": (["#1c3b5a", "#5d8fb5", "#a9cfe3", "#e8f4f9", "#ffffff"], "#bfe6ff"),
    "lava": (["#ffdf70", "#ff7a1f", "#7a1c12", "#241414", "#3b2e2c"], "#ff6a3d"),
    "gas": (["#5b3a2e", "#b98458", "#ecd2a5", "#c99463", "#f4e6c8", "#8f5a3f"], "#ffd9a8"),
    "fremd": (["#1b1140", "#4a2b8c", "#b04fa8", "#ff9e80", "#ffe7b0"], "#d59bff"),
}


@tool("Muster", needs_rng=True)
def planet_image(size=600, kind="erde", turn=0.0, light=(-0.6, -0.5, 0.65), clouds=0.5, rings=0.0, tilt=0.35, colors=None,
                 seed=None, rng=None):
    """Erfundener Planet als Bild mit durchsichtigem Rand: image(planet_image(500, "gas", rings=1), x, y) (braucht numpy).

    kind: "erde", "wueste", "eis", "lava", "gas", "fremd". turn: Drehung in Umdrehungen (0 … 1 läuft nahtlos rund, dabei
    seed angeben). light: Richtung zum Licht (x, y, z), z zeigt zum Betrachter. clouds: Wolken 0 … 1, rings: Ringe 0 … 1,
    tilt: Neigung der Achse. colors: eigene Farben von tief nach hoch. Die Kugel füllt 86 % der Breite, mit Ringen 46 %.
    """
    from ..color import color_ramp, to_color
    np = _numpy("planet_image")
    n = int(size)
    if kind not in _PLANETS:
        raise ValueError(f"planet_image(): kind ist {', '.join(_PLANETS)}")
    if not 8 <= n <= 3000:
        raise ValueError("planet_image(): size zwischen 8 und 3000")
    if seed is None:
        seed = (rng or _random.Random(1)).getrandbits(30)
    seed = int(seed)
    table, air = _PLANETS[kind]
    lut = np.array([[v / 255 for v in color_ramp(colors or table, k / 255).rgba[:3]] for k in range(256)])
    air = np.array([v / 255 for v in to_color((air,)).rgba[:3]])
    radius = 0.23 if rings > 0 else 0.43
    y, x = (np.mgrid[:n, :n] + 0.5 - n / 2) / (n * radius)
    d2 = x * x + y * y
    z = np.sqrt(np.maximum(0, 1 - d2))
    lx, ly, lz = (v / math.sqrt(sum(p * p for p in light) or 1) for v in light)
    # planet coordinates: axis tilted on the screen, then turned
    c, s = math.cos(tilt), math.sin(tilt)
    ax, ay = c * x + s * y, c * y - s * x
    w = math.tau * turn
    px, pz = ax * math.cos(w) - z * math.sin(w), ax * math.sin(w) + z * math.cos(w)
    q = (px * 1.6 + 31, ay * 1.6 + 47, pz * 1.6 + 59)
    if kind == "gas":
        wave = _fbm(np, _noise3, tuple(p * 1.3 for p in q), seed, 4)
        fine = _fbm(np, _noise3, (q[0] * 2.4 + wave, q[1] * 9, q[2] * 2.4 + wave), seed + 8, 4)
        value = 0.5 + 0.5 * np.sin((ay + 0.10 * wave) * 13 + seed % 7) * 0.8 + 0.28 * fine
        rough = np.zeros_like(value)
    else:
        warp = _fbm(np, _noise3, q, seed + 3, 3)
        value = _fbm(np, _noise3, tuple(p + 0.7 * warp for p in q), seed, 6)
        ridge = _fbm(np, _noise3, tuple(p * 2 for p in q), seed + 6, 5, True)
        value = 0.5 + 1.15 * value + 0.16 * (ridge - 0.4)
        if kind == "lava":
            value = np.clip(1.15 * (1 - ridge) ** 0.7 - 0.05 + 0.3 * (value - 0.5), 0, 1)
        rough = value
    value = np.clip(value, 0, 1)
    if kind == "erde":                                        # sea below, land above, ice at the poles
        cold = np.abs(ay) ** 3 * 0.55 + 0.1 * warp
        value = np.where(value < 0.52, value / 0.52 * 0.27, 0.34 + (value - 0.52) / 0.48 * 0.62)
        value = np.where(cold > 0.36, 1.0, value)
        water = value < 0.3
    else:
        water = np.zeros(value.shape, bool)
    rgb = lut[(value * 255).astype(int)]
    gy, gx = np.gradient(rough * n * radius * 0.045)
    bump = np.where(water, 0, -(gx * lx + gy * ly))
    lit = x * lx + y * ly + z * lz
    day = np.clip((lit + 0.06) / 0.35, 0, 1) * np.clip(lit * 0.9 + 0.22 + bump, 0, 1.4)
    glow = rgb * 0.02
    if kind == "lava":
        glow = rgb * np.clip(1 - value * 2.2, 0, 1)[..., None]
    rgb = rgb * day[..., None] + glow
    half = math.sqrt(lx * lx + ly * ly + (lz + 1) ** 2) or 1
    shine = np.maximum(0, (x * lx + y * ly + z * (lz + 1)) / half) ** 60
    rgb += (0.7 * shine * water)[..., None]
    if clouds > 0 and kind in ("erde", "wueste", "eis", "fremd"):
        k = {"erde": 1.0, "wueste": 0.35, "eis": 0.6, "fremd": 0.7}[kind] * clouds
        swirl = _fbm(np, _noise3, tuple(p * 1.7 for p in q), seed + 40, 3)
        cover = _fbm(np, _noise3, (q[0] * 1.5 + swirl, q[1] * 3 + swirl, q[2] * 1.5 + swirl), seed + 41, 5)
        cover = np.clip((cover + 0.7 * k - 0.32) * 3.2, 0, 1)[..., None] * min(1.0, 0.5 + k)
        rgb = rgb * (1 - cover) + cover * (day * 0.95)[..., None]
    rim = (1 - z) ** 3 * np.clip(lit + 0.35, 0, 1)
    rgb += air * (0.75 * rim)[..., None]
    edge = np.clip((1 - np.sqrt(d2)) * n * radius + 0.5, 0, 1)
    halo = np.where(d2 > 1, np.exp(-(np.sqrt(d2) - 1) * 28), 1) * np.clip((x * lx + y * ly) * 0.8 + 0.45, 0, 1) * 0.5
    alpha = edge + (1 - edge) * halo
    rgb = np.where(alpha[..., None] > 0, (rgb * edge[..., None] + air * ((1 - edge) * halo)[..., None]) /
                   np.maximum(alpha, 1e-6)[..., None], 0)
    if rings > 0:
        flat = 0.32                                           # how far the rings are open
        r = np.sqrt(ax * ax + (ay / flat) ** 2)
        line = 0.55 + 0.45 * _noise2(np, r * 26, np.zeros_like(r), seed + 60) + 0.3 * _noise2(np, r * 70, np.ones_like(r), seed + 61)
        band = np.clip((r - 1.25) * 14, 0, 1) * np.clip((2.1 - r) * 12, 0, 1) * np.clip(line, 0.05, 1)
        band = band * np.clip(np.abs(r - 1.78) * 24, 0.05, 1) * min(1.0, rings)
        # shadow of the planet on the rings
        rz = np.sqrt(1 - flat * flat) / flat * ay
        along = x * lx + y * ly + rz * lz
        off = np.maximum(0, x * x + y * y + rz * rz - along * along)
        band_light = np.where((along < 0) & (off < 1), 0.12, 1.0)
        front = (ay > 0) | (d2 > 1)
        band = np.where(front, band, 0) * 0.92
        tint = lut[(np.clip(line, 0, 1) * 160 + 60).astype(int)] * 0.6 + 0.4
        total = band + alpha * (1 - band)
        rgb = np.where(total[..., None] > 0, (tint * (band_light * band)[..., None] + rgb * (alpha * (1 - band))[..., None]) /
                       np.maximum(total, 1e-6)[..., None], 0)
        alpha = total
    return np.concatenate([np.clip(rgb, 0, 1), np.clip(alpha, 0, 1)[..., None]], 2)


# ---------------------------------------------------------------------------- caves and dungeons
def _regions(grid):
    """Connected open areas as lists of cells, largest first."""
    rows, cols = len(grid), len(grid[0])
    seen = [[not v for v in row] for row in grid]
    out = []
    for y in range(rows):
        for x in range(cols):
            if seen[y][x]:
                continue
            seen[y][x] = True
            area = [(x, y)]
            for a, b in area:                                 # grows while we walk through it
                for c, d in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                    if 0 <= c < cols and 0 <= d < rows and not seen[d][c]:
                        seen[d][c] = True
                        area.append((c, d))
            out.append(area)
    return sorted(out, key=len, reverse=True)


@tool(CAT, needs_rng=True)
def caves(cols, rows, fill=0.46, steps=5, min_area=20, connect=True, rng=None):
    """Höhlensystem → Raster [zeile][spalte] mit 1 = Gang, 0 = Fels. Zelluläre Automaten glätten zufällige Felder.

    fill: Anteil Fels am Anfang (0.40 weit … 0.50 eng), steps: Glättung. connect gräbt Tunnel, bis alles zusammenhängt.
    Umrisse: cell_outline(raster, zelle) oder weich mit contour_lines().
    """
    rng = rng or _random.Random(1)
    cols, rows = int(cols), int(rows)
    if min(cols, rows) < 5:
        raise ValueError("caves(): mindestens 5 × 5 Felder")
    rock = [[1 if x in (0, cols - 1) or y in (0, rows - 1) or rng.random() < fill else 0 for x in range(cols)] for y in range(rows)]
    for k in range(int(steps)):
        new = [[1] * cols for _ in range(rows)]
        for y in range(1, rows - 1):
            up, here, down = rock[y - 1], rock[y], rock[y + 1]
            for x in range(1, cols - 1):
                n = sum(up[x - 1:x + 2]) + sum(here[x - 1:x + 2]) + sum(down[x - 1:x + 2])
                new[y][x] = 1 if n >= 5 else 0
        rock = new
    grid = [[1 - v for v in row] for row in rock]
    areas = _regions(grid)
    for area in areas:
        if len(area) < min_area and area is not areas[0]:
            for x, y in area:
                grid[y][x] = 0
    areas = [a for a in areas if len(a) >= min_area or a is areas[0]]
    if connect and len(areas) > 1:
        joined = areas[0]
        rest = areas[1:]
        while rest:                                           # nearest hall next
            sample = joined[::max(1, len(joined) // 300)]
            d, area, a, b = min(((min((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 for q in area[::max(1, len(area) // 60)]), i, p, None)
                                 for i, area in enumerate(rest) for p in sample), key=lambda v: v[0])
            area = rest.pop(area)
            b = min(area, key=lambda q: (a[0] - q[0]) ** 2 + (a[1] - q[1]) ** 2)
            x, y = a
            while (x, y) != b:                                # a slightly crooked tunnel, two cells wide
                if rng.random() < abs(b[0] - x) / (abs(b[0] - x) + abs(b[1] - y)):
                    x += 1 if b[0] > x else -1
                else:
                    y += 1 if b[1] > y else -1
                for c, d in ((x, y), (x + 1, y), (x, y + 1)):
                    if 0 < c < cols - 1 and 0 < d < rows - 1:
                        grid[d][c] = 1
            joined = joined + area
    return grid


@tool(CAT, needs_rng=True)
def dungeon(cols=60, rows=60, room=5, loops=0.15, rng=None):
    """Verlies aus Räumen und Gängen → {"rooms": [(x, y, w, h)], "corridors": [[(x, y), …]], "grid": Raster, "doors": […]}.

    room: kleinste Raumseite in Feldern, loops: Anteil zusätzlicher Gänge, damit es Rundwege gibt.
    grid: 0 Fels, 1 Raum, 2 Gang. Alle Räume sind verbunden.
    """
    rng = rng or _random.Random(1)
    cols, rows, room = int(cols), int(rows), max(2, int(room))
    if min(cols, rows) < 2 * room + 4:
        raise ValueError("dungeon(): das Raster ist für diese Raumgröße zu klein")
    grid = [[0] * cols for _ in range(rows)]
    rooms, links = [], []

    def split(x, y, w, h):
        """Cut the area in two until only one room fits; returns the numbers of the rooms inside."""
        need = 2 * room + 5
        if (w >= need or h >= need) and not (max(w, h) < 3 * room + 6 and rng.random() < 0.25):
            wide = w >= need and (h < need or w * rng.uniform(0.8, 1.2) > h)
            size = w if wide else h
            at = rng.randint(room + 2, size - room - 3)
            a = split(x, y, at, h) if wide else split(x, y, w, at)
            b = split(x + at, y, w - at, h) if wide else split(x, y + at, w, h - at)

            def gap(i, j):
                p, q = rooms[i], rooms[j]
                return math.hypot(p[0] + p[2] / 2 - q[0] - q[2] / 2, p[1] + p[3] / 2 - q[1] - q[3] / 2)
            links.append(min(((i, j) for i in a for j in b), key=lambda v: gap(*v)))
            if rng.random() < loops * 2:
                links.append((rng.choice(a), rng.choice(b)))
            return a + b
        rw, rh = rng.randint(room, max(room, min(w - 2, room * 3))), rng.randint(room, max(room, min(h - 2, room * 3)))
        rx, ry = x + rng.randint(1, max(1, w - rw - 1)), y + rng.randint(1, max(1, h - rh - 1))
        rooms.append((rx, ry, rw, rh))
        for v in range(ry, min(rows - 1, ry + rh)):
            for u in range(rx, min(cols - 1, rx + rw)):
                grid[v][u] = 1
        return [len(rooms) - 1]
    split(0, 0, cols, rows)
    corridors, doors = [], []
    for i, j in dict.fromkeys(links):
        (ax, ay), (bx, by) = [(r[0] + r[2] // 2, r[1] + r[3] // 2) for r in (rooms[i], rooms[j])]
        corner = (bx, ay) if rng.random() < 0.5 else (ax, by)
        corridors.append([(ax, ay), corner, (bx, by)])
        last = 1
        x, y = ax, ay
        for tx, ty in (corner, (bx, by)):
            while (x, y) != (tx, ty):
                px, py = x, y
                x += (tx > x) - (tx < x)
                y += (ty > y) - (ty < y)
                if grid[y][x] == 0:
                    if last == 1:
                        doors.append(((px + x) / 2 + 0.5, (py + y) / 2 + 0.5, x != px))
                    grid[y][x] = 2
                elif grid[y][x] == 1 and last != 1:
                    doors.append(((px + x) / 2 + 0.5, (py + y) / 2 + 0.5, x != px))
                last = grid[y][x]
    return {"rooms": rooms, "corridors": corridors, "grid": grid, "doors": list(dict.fromkeys(doors))}


@tool(CAT)
def cell_outline(grid, cell=10.0, x0=0.0, y0=0.0):
    """Umrisse aller gefüllten Felder eines Rasters als geschlossene Linien [(x, y), …], ohne doppelte Striche.

    Für Höhlen, Verliese und Automaten auf dem Plotter: for weg in cell_outline(raster, 8): polyline(weg)
    """
    grid = grid.tolist() if hasattr(grid, "tolist") else grid
    rows, cols = len(grid), len(grid[0]) if len(grid) else 0

    def full(x, y):
        return 0 <= x < cols and 0 <= y < rows and bool(grid[y][x])
    after: dict = {}                                          # start of an edge → possible ends; the filled side is right
    for y in range(rows):
        for x in range(cols):
            if full(x, y):
                for open_, a, b in ((not full(x, y - 1), (x, y), (x + 1, y)), (not full(x + 1, y), (x + 1, y), (x + 1, y + 1)),
                                    (not full(x, y + 1), (x + 1, y + 1), (x, y + 1)), (not full(x - 1, y), (x, y + 1), (x, y))):
                    if open_:
                        after.setdefault(a, []).append(b)
    out = []
    while after:
        start = next(iter(after))
        path, here, way = [start], start, None
        while here in after:
            ends = after[here]
            pick = 0
            if len(ends) > 1 and way:                         # two cells touch at a corner: stay with the same cell
                pick = next((i for i, e in enumerate(ends) if (e[0] - here[0], e[1] - here[1]) == (-way[1], way[0])), 0)
            to = ends.pop(pick)
            if not ends:
                del after[here]
            step = (to[0] - here[0], to[1] - here[1])
            if step == way:
                path[-1] = to
            else:
                path.append(to)
            here, way = to, step
            if here == start:
                break
        out.append([(x0 + x * cell, y0 + y * cell) for x, y in path])
    return out
