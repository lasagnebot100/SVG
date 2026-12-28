"""Artificial life: particle life, primordial particles, Lenia. All need numpy.

ParticleLife   kinds of particles attract or repel each other according to a random matrix
               (Jeffrey Ventrella's "Clusters"), https://nerlfield.github.io/posts/particle-life/
PrimordialParticles  one motion law, cells and spores – Schmickl, Stefanec & Crailsheim 2016 (Graz),
               https://pmc.ncbi.nlm.nih.gov/articles/PMC5346932
Lenia          continuous Game of Life – Bert Wang-Chak Chan 2019, https://arxiv.org/abs/1812.05433
"""
from __future__ import annotations

import math
import random as _random

from ..tools import tool

CAT = "Simulation"


def _numpy(name):
    try:
        import numpy as np
        return np
    except ImportError:
        raise ValueError(f"{name}() braucht numpy: pip install numpy") from None


def _pairs(np, x, y, w, h, r, wrap):
    """All ordered pairs closer than r → (i, j, dx, dy, d), dx/dy pointing from i to j."""
    n = len(x)
    cols, rows = int(w // r), int(h // r)
    if min(cols, rows) < 3:                                   # field too small for a cell grid
        i, j = np.nonzero(~np.eye(n, dtype=bool))
    else:
        cx = np.clip((x / w * cols).astype(np.intp), 0, cols - 1)
        cy = np.clip((y / h * rows).astype(np.intp), 0, rows - 1)
        cell = cy * cols + cx
        order = np.argsort(cell, kind="stable")
        count = np.bincount(cell, minlength=cols * rows)
        first = np.cumsum(count) - count
        found_i, found_j = [], []
        for oy in (-1, 0, 1):
            for ox in (-1, 0, 1):
                nx, ny = cx + ox, cy + oy
                who = np.arange(n)
                if wrap:
                    nx, ny = nx % cols, ny % rows
                else:
                    who = np.nonzero((nx >= 0) & (nx < cols) & (ny >= 0) & (ny < rows))[0]
                    nx, ny = nx[who], ny[who]
                near = ny * cols + nx
                c = count[near]
                total = int(c.sum())
                if total:
                    skip = np.repeat(np.cumsum(c) - c, c)
                    found_i.append(np.repeat(who, c))
                    found_j.append(order[np.repeat(first[near], c) + np.arange(total) - skip])
        i, j = np.concatenate(found_i), np.concatenate(found_j)
    dx, dy = x[j] - x[i], y[j] - y[i]
    if wrap:
        dx -= w * np.round(dx / w)
        dy -= h * np.round(dy / h)
    d2 = dx * dx + dy * dy
    ok = (d2 < r * r) & (i != j)
    return i[ok], j[ok], dx[ok], dy[ok], np.sqrt(d2[ok])


def _wrapped(np, v, size):
    v = v % size
    v[v >= size] = 0.0                                        # (-1e-17) % 800 rounds up to 800.0
    return v


@tool(CAT, needs_rng=True)
class ParticleLife:
    """Particle Life: Teilchenarten ziehen einander an oder stoßen sich ab → Zellen, Ketten, Jäger (braucht numpy).

    p = ParticleLife(1200, width, height, kinds=5); p.step(); for x, y, art in p: …
    p.matrix[a][b]: Kraft auf Art a durch Art b, −1 (abstoßend) … 1 (anziehend); ohne matrix zufällig gewählt.
    radius: Reichweite, force: Stärke, friction: Reibung 0 … 1. wrap=False: Wände statt verbundener Ränder.
    """

    def __init__(self, n, width, height, kinds=5, radius=70.0, force=1.0, friction=0.3, matrix=None, wrap=True,
                 rng=None):
        self._np = np = _numpy("ParticleLife")
        rng = rng or _random.Random(1)
        self.w, self.h, self.radius = float(width), float(height), float(radius)
        n, kinds = int(n), int(kinds if matrix is None else len(matrix))
        if n < 1 or kinds < 1 or min(self.w, self.h, self.radius) <= 0:
            raise ValueError("ParticleLife(): n, kinds, radius und die Fläche müssen größer als 0 sein")
        self.matrix = np.array([[rng.uniform(-1, 1) for _ in range(kinds)] for _ in range(kinds)]
                               if matrix is None else matrix, dtype=float)
        if self.matrix.shape != (kinds, kinds):
            raise ValueError("ParticleLife(): matrix braucht gleich viele Zeilen und Spalten")
        self.force, self.friction, self.wrap = float(force), float(friction), bool(wrap)
        gen = np.random.default_rng(rng.getrandbits(64))
        self.x, self.y = gen.random(n) * self.w, gen.random(n) * self.h
        self.vx, self.vy = np.zeros(n), np.zeros(n)
        self.kind = np.arange(n, dtype=np.intp) % kinds

    def __len__(self):
        return len(self.x)

    def __iter__(self):
        return iter(zip(self.x.tolist(), self.y.tolist(), self.kind.tolist()))

    def step(self, n=1):
        """n Zeitschritte rechnen."""
        np, core = self._np, 0.3                              # below 30 % of the radius everything repels
        for _ in range(int(n)):
            i, j, dx, dy, d = _pairs(np, self.x, self.y, self.w, self.h, self.radius, self.wrap)
            q = d / self.radius
            f = np.where(q < core, q / core - 1,
                         self.matrix[self.kind[i], self.kind[j]] * (1 - np.abs(2 * q - 1 - core) / (1 - core)))
            f = f / np.maximum(d, 1e-9) * self.force * self.radius * 0.004
            keep = 1 - min(1.0, max(0.0, self.friction))
            self.vx = self.vx * keep + np.bincount(i, f * dx, len(self.x))
            self.vy = self.vy * keep + np.bincount(i, f * dy, len(self.x))
            self.x, self.y = self.x + self.vx, self.y + self.vy
            if self.wrap:
                self.x, self.y = _wrapped(np, self.x, self.w), _wrapped(np, self.y, self.h)
            else:
                self.vx = np.where((self.x < 0) | (self.x > self.w), -self.vx, self.vx)
                self.vy = np.where((self.y < 0) | (self.y > self.h), -self.vy, self.vy)
                self.x, self.y = np.clip(self.x, 0, self.w), np.clip(self.y, 0, self.h)
        return self


@tool(CAT, needs_rng=True)
class PrimordialParticles:
    """Primordial Particle System: Ein einziges Bewegungsgesetz lässt Zellen und Sporen entstehen (braucht numpy).

    p = PrimordialParticles(width, height, radius=18); p.step(5); for x, y, nachbarn in p: …
    Jedes Teilchen dreht sich um alpha + beta · Nachbarn zur volleren Seite (Grad) und geht einen Schritt.
    density: mittlere Zahl der Teilchen je radius × radius (ab 2.5 viele Zellen, unter 2 kaum welche).
    """

    def __init__(self, width, height, radius=18.0, density=2.5, alpha=180.0, beta=17.0, speed=0.134, n=None,
                 rng=None):
        self._np = np = _numpy("PrimordialParticles")
        rng = rng or _random.Random(1)
        self.w, self.h, self.radius = float(width), float(height), float(radius)
        if min(self.w, self.h, self.radius) <= 0:
            raise ValueError("PrimordialParticles(): radius und die Fläche müssen größer als 0 sein")
        n = round(density * self.w * self.h / self.radius ** 2) if n is None else int(n)
        if n < 1:
            raise ValueError("PrimordialParticles(): Es braucht mindestens ein Teilchen")
        self.alpha, self.beta, self.speed = float(alpha), float(beta), float(speed)
        gen = np.random.default_rng(rng.getrandbits(64))
        self.x, self.y = gen.random(n) * self.w, gen.random(n) * self.h
        self.angle = gen.random(n) * math.tau
        self.neighbors = np.zeros(n, np.intp)

    def __len__(self):
        return len(self.x)

    def __iter__(self):
        return iter(zip(self.x.tolist(), self.y.tolist(), self.neighbors.tolist()))

    def step(self, n=1):
        """n Zeitschritte rechnen."""
        np = self._np
        for _ in range(int(n)):
            i, _j, dx, dy, _d = _pairs(np, self.x, self.y, self.w, self.h, self.radius, True)
            side = np.sign(np.cos(self.angle[i]) * dy - np.sin(self.angle[i]) * dx)
            self.neighbors = np.bincount(i, minlength=len(self.x))
            more = np.sign(np.bincount(i, side, len(self.x)))
            self.angle = (self.angle + math.radians(self.alpha)
                          + math.radians(self.beta) * self.neighbors * more) % math.tau
            step = self.speed * self.radius
            self.x = _wrapped(np, self.x + np.cos(self.angle) * step, self.w)
            self.y = _wrapped(np, self.y + np.sin(self.angle) * step, self.h)
        return self


_LENIA = {                                                   # mu, sigma, kernel rings
    "wesen": (0.15, 0.0145, (1.0,)),
    "zellen": (0.26, 0.036, (1.0,)),
    "labyrinth": (0.2, 0.034, (1.0,)),
    "koralle": (0.23, 0.028, (0.5, 1.0)),
}
# a glider for "wesen" (kernel radius 13, one hex digit per cell), found by letting random blobs evolve
_GLIDER = """
0000000000000000000000
0000000000006000000000
0000000000482100000000
000000000d533332000000
0000000590000023201000
0000006300000002344300
0000043000000002675320
0000230000000034666520
0001310000007764467500
00023100017ba965444310
000232127efec986411220
00034459fffecc96000220
0003469cdcbeec90000120
0002579bbacfea00000120
0002468abcff9000000226
00013579bcc70000000590
000024679861000000a600
00001245653000001b0000
0000012444310015700000
0000000123334451000000
0000000000111000000000
0000000000000000000000
""".split()
_GLIDER_HEADING = math.radians(144.5)


@tool(CAT, needs_rng=True)
class Lenia:
    """Lenia: stufenloses Game of Life mit weichen, wandernden Wesen (braucht numpy).

    w = Lenia(256, 256, "wesen"); w.step(3); image(colorize(w.field(), pal), 0, 0, width, height)
    style: "wesen", "zellen", "labyrinth", "koralle" – oder eigene Werte für mu (beste Nachbarschaft),
    sigma (Toleranz) und rings (Gewichte der Ringe). radius: Größe der Wesen in Zellen, dt: Zeitschritt.
    seeds: Anzahl der Startflecken bzw. Wesen, None = passend zur Fläche.
    w.paint(x, y) setzt neues Leben, w.creature(x, y, winkel) ein fertiges Wesen (nur für den Stil "wesen").
    """

    def __init__(self, cols, rows, style="wesen", radius=13, mu=None, sigma=None, rings=None, dt=0.1, seeds=None,
                 rng=None):
        self._np = np = _numpy("Lenia")
        rng = rng or _random.Random(1)
        if style not in _LENIA:
            raise ValueError(f"Lenia(): Unbekannter Stil {style!r}. Möglich: {', '.join(_LENIA)}")
        m, s, b = _LENIA[style]
        self.cols, self.rows, self.radius = int(cols), int(rows), float(radius)
        self.mu, self.sigma, self.dt = float(m if mu is None else mu), float(s if sigma is None else sigma), float(dt)
        creatures = style == "wesen" and mu is None and sigma is None and rings is None
        rings = [float(v) for v in (b if rings is None else rings)]
        if self.radius < 2 or min(self.cols, self.rows) < 2 * self.radius:
            raise ValueError("Lenia(): radius muss mindestens 2 sein und zweimal in das Feld passen")
        if self.sigma <= 0 or self.dt <= 0 or not rings or min(rings) < 0 or max(rings) <= 0:
            raise ValueError("Lenia(): sigma, dt und mindestens ein Ring müssen größer als 0 sein")
        self._gen = np.random.default_rng(rng.getrandbits(64))
        # ring-shaped kernel, wrapped around the corners for the Fourier transform
        y, x = np.ogrid[:self.rows, :self.cols]
        d = np.hypot(np.minimum(x, self.cols - x), np.minimum(y, self.rows - y)) / self.radius * len(rings)
        ring = np.minimum(d.astype(np.intp), len(rings) - 1)
        q = np.clip(d - ring, 1e-6, 1 - 1e-6)
        kernel = np.where((d > 0) & (d < len(rings)), np.asarray(rings)[ring] * np.exp(4 - 1 / (q * (1 - q))), 0)
        self._kernel = np.fft.rfft2(kernel / kernel.sum())
        self.cells = np.zeros((self.rows, self.cols))
        if creatures:
            # colliding creatures destroy each other, so the whole swarm starts in one direction
            heading = rng.uniform(0, 360)
            gap = 2.7 * self.radius
            nx, ny = max(1, int(self.cols // gap)), max(1, int(self.rows // gap))
            spots = [(c, r) for c in range(nx) for r in range(ny)]
            rng.shuffle(spots)
            for c, r in spots[:max(1, round(len(spots) * 0.6)) if seeds is None else int(seeds)]:
                self.creature((c + rng.uniform(0.4, 0.6)) * self.cols / nx,
                              (r + rng.uniform(0.4, 0.6)) * self.rows / ny, heading)
            return
        if seeds is None:
            seeds = max(1, round(self.cols * self.rows / (3.2 * self.radius) ** 2))
        for _ in range(int(seeds)):
            self.paint(rng.uniform(0, self.cols), rng.uniform(0, self.rows))

    def creature(self, x, y, angle=0.0):
        """Setzt ein wanderndes Wesen an Zelle (x, y), das in Richtung angle läuft (Grad, 0 = rechts, 90 = unten)."""
        np = self._np
        src = np.pad(np.array([[int(v, 16) / 15 for v in row] for row in _GLIDER]), 1)
        k, half = 13 / self.radius, math.ceil(self.radius * 1.1)
        dy, dx = np.mgrid[-half:half + 1, -half:half + 1]
        turn = _GLIDER_HEADING - math.radians(angle)
        c, s = math.cos(turn) * k, math.sin(turn) * k
        mid = (len(src) - 1) / 2
        u = np.clip(mid + dx * c - dy * s, 0, len(src) - 1.001)               # bilinear lookup in the rotated pattern
        v = np.clip(mid + dx * s + dy * c, 0, len(src) - 1.001)
        i, j = u.astype(np.intp), v.astype(np.intp)
        fu, fv = u - i, v - j
        patch = ((src[j, i] * (1 - fu) + src[j, i + 1] * fu) * (1 - fv)
                 + (src[j + 1, i] * (1 - fu) + src[j + 1, i + 1] * fu) * fv)
        rows, cols = (dy + int(round(y))) % self.rows, (dx + int(round(x))) % self.cols
        self.cells[rows, cols] = np.maximum(self.cells[rows, cols], patch)
        return self

    def paint(self, x, y, r=None):
        """Setzt an Zelle (x, y) einen zufälligen Fleck neues Leben (r = Radius in Zellen)."""
        np = self._np
        r = self.radius * 1.2 if r is None else float(r)
        size = int(2 * r) + 1
        coarse = self._gen.random((size // 4 + 2, size // 4 + 2))              # blobs, not single-pixel noise
        patch = np.kron(coarse, np.ones((4, 4)))[:size, :size]
        jj, ii = np.mgrid[:size, :size]
        patch = np.where(np.hypot(ii - r, jj - r) <= r, patch, 0)
        rows, cols = (jj + int(y - r)) % self.rows, (ii + int(x - r)) % self.cols
        self.cells[rows, cols] = np.maximum(self.cells[rows, cols], patch)
        return self

    def step(self, n=1):
        """n Zeitschritte rechnen."""
        np = self._np
        for _ in range(int(n)):
            u = np.fft.irfft2(np.fft.rfft2(self.cells) * self._kernel, s=self.cells.shape)
            growth = 2 * np.exp(-((u - self.mu) / self.sigma) ** 2 / 2) - 1
            self.cells = np.clip(self.cells + self.dt * growth, 0, 1)
        return self

    def field(self):
        """Zellen als Feld (Zeilen × Spalten, 0 … 1) für colorize() oder contour_lines()."""
        return self.cells.copy()
