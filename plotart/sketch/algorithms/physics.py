"""Growth & physics: lightning, fluids, soft bodies.

Lightning   dielectric breakdown (Lichtenberg figures); potentials summed over the grown cells as in
            Kim, Sewall, Sud & Lin 2007, https://gamma.cs.unc.edu/FRAC/laplacian_large.pdf (needs numpy)
Fluid       ink in moving water, after Jos Stam, https://pages.cs.wisc.edu/~chaol/data/cs777/stam-stable_fluids.pdf
            (projection by Fourier transform, needs numpy)
SoftBodies  jelly bodies: outline springs plus constant area; the pressure idea is from
            Maciej Matyka, https://arxiv.org/abs/physics/0407003 (pure Python)
"""
from __future__ import annotations

import math
import random as _random

from ..color import to_color
from ..tools import tool


def _numpy(name):
    try:
        import numpy as np
        return np
    except ImportError:
        raise ValueError(f"{name}() braucht numpy: pip install numpy") from None


# ---------------------------------------------------------------------------- lightning
_AROUND = ((-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1))


@tool("Wachstum", needs_rng=True)
class Lightning:
    """Blitz und Lichtenberg-Figur: Der Funke springt dorthin, wo die Spannung am größten ist (braucht numpy).

    b = Lightning(width, height, start=(400, 0), pull=(0, 1)); b.grow(1500)
    for x1, y1, x2, y2, w in b.branches: …      (w = Zahl der Zweigspitzen dahinter, für die Strichstärke)
    eta: 1 = buschig, 3 = verzweigter Blitz, 6 = fast eine Linie. cell: Schrittweite, pull: Zugrichtung und -stärke.
    inside: Funktion f(x, y) → True/False begrenzt die Form. b.main: Hauptkanal als Punktliste.
    """

    def __init__(self, width, height, start=None, eta=2.5, cell=6.0, pull=(0.0, 0.0), inside=None, rng=None):
        self._np = np = _numpy("Lightning")
        self.rng = rng or _random.Random(1)
        self.w, self.h, self.cell, self.eta = float(width), float(height), float(cell), float(eta)
        if min(self.w, self.h, self.cell) <= 0 or self.eta < 0:
            raise ValueError("Lightning(): Fläche und cell müssen größer als 0 sein, eta mindestens 0")
        self.pull = (float(pull[0]), float(pull[1]))
        self.inside = inside
        self.cols, self.rows = max(1, int(self.w / self.cell)), max(1, int(self.h / self.cell))
        start = (self.w / 2, self.h / 2) if start is None else start
        starts = [start] if isinstance(start[0], (int, float)) else list(start)
        self.points: list = []                               # (x, y, parent index)
        self._hit = None                                     # point that reached the goal
        self._index: dict = {}                               # grid cell → point index
        self._edges: set = set()                             # diagonals in use, so that branches never cross
        self._open: dict = {}                                # candidate cell → position in the arrays
        self._cells: list = []
        self._xy = np.zeros((256, 2))
        self._phi = np.zeros(256)
        for x, y in starts:
            c = (min(self.cols - 1, max(0, int(x / self.cell))), min(self.rows - 1, max(0, int(y / self.cell))))
            if c not in self._index:
                self._add(c, -1, (float(x), float(y)))

    def _add(self, c, parent, at=None):
        np = self._np
        if at is None:                                       # a little off the grid, so that it does not show
            at = tuple((v + 0.5 + self.rng.uniform(-0.38, 0.38)) * self.cell for v in c)
        self._index[c] = len(self.points)
        self.points.append((*at, parent))
        n = len(self._cells)
        if c in self._open:                                  # the last candidate fills the hole
            k, last = self._open.pop(c), self._cells.pop()
            n -= 1
            if k < n:
                self._cells[k], self._open[last] = last, k
                self._xy[k], self._phi[k] = self._xy[n], self._phi[n]
        d = np.hypot(self._xy[:n, 0] - c[0], self._xy[:n, 1] - c[1])
        self._phi[:n] += 1 - 0.5 / np.maximum(d, 0.5)
        grown = None
        for ox, oy in _AROUND:
            q = (c[0] + ox, c[1] + oy)
            if q in self._index or q in self._open or not (0 <= q[0] < self.cols and 0 <= q[1] < self.rows):
                continue
            if self.inside and not self.inside((q[0] + 0.5) * self.cell, (q[1] + 0.5) * self.cell):
                continue
            n = len(self._cells)
            if n == len(self._phi):
                self._xy = np.concatenate([self._xy, np.zeros_like(self._xy)])
                self._phi = np.concatenate([self._phi, np.zeros_like(self._phi)])
            if grown is None:
                grown = np.array(list(self._index), dtype=float)
            d = np.hypot(grown[:, 0] - q[0], grown[:, 1] - q[1])
            self._xy[n], self._phi[n] = q, (1 - 0.5 / np.maximum(d, 0.5)).sum()
            self._open[q] = n
            self._cells.append(q)

    def grow(self, n=100, until=None):
        """n Schritte wachsen; until: Funktion f(x, y), bei True hört das Wachstum auf (z. B. am Boden)."""
        np = self._np
        for _ in range(int(n)):
            m = len(self._cells)
            if not m:
                break
            phi = self._phi[:m]
            span = phi.max() - phi.min()
            score = (phi - phi.min()) / span if span > 1e-12 else np.ones(m)
            strength = math.hypot(*self.pull)
            if strength:
                along = self._xy[:m] @ np.array(self.pull)
                far = along.max() - along.min()
                if far > 1e-12:
                    score = score + (along - along.min()) / far * strength
                    score /= score.max()
            total = np.cumsum(score ** self.eta)
            k = min(m - 1, int(np.searchsorted(total, self.rng.random() * total[-1], side="right")))
            c = self._cells[k]
            options = []
            for ox, oy in _AROUND:
                q = (c[0] + ox, c[1] + oy)
                if q in self._index:
                    crossing = frozenset(((c[0] + ox, c[1]), (c[0], c[1] + oy)))
                    if not (ox and oy and crossing in self._edges):
                        options.append(q)
            if not options:                                  # shut in behind a diagonal: never reachable here
                q = next((c[0] + ox, c[1] + oy) for ox, oy in _AROUND if (c[0] + ox, c[1] + oy) in self._index)
                options = [q]
            parent = options[self.rng.randrange(len(options))]
            self._edges.add(frozenset((c, parent)))
            self._add(c, self._index[parent])
            if until and until(*self.points[-1][:2]):
                self._hit = len(self.points) - 1
                break
        return self

    @property
    def branches(self):
        """Alle Zweige als (x1, y1, x2, y2, spitzen), vom Start nach außen."""
        tips = [0] * len(self.points)
        for i in range(len(self.points) - 1, -1, -1):        # children always come after their parents
            tips[i] = tips[i] or 1
            parent = self.points[i][2]
            if parent >= 0:
                tips[parent] += tips[i]
        return [(*self.points[p][:2], x, y, tips[i]) for i, (x, y, p) in enumerate(self.points) if p >= 0]

    @property
    def main(self):
        """Hauptkanal: Punkte vom Start bis zum Ziel (until), sonst bis zur entferntesten Spitze."""
        i = self._hit
        if i is None:
            root = []                                        # start point of every point
            for k, (_x, _y, p) in enumerate(self.points):
                root.append(k if p < 0 else root[p])
            i = max(range(len(root)), key=lambda k: math.dist(self.points[k][:2], self.points[root[k]][:2]))
        out = []
        while i >= 0:
            x, y, i = self.points[i]
            out.append((x, y))
        return out[::-1]


# ---------------------------------------------------------------------------- fluid
@tool("Simulation")
class Fluid:
    """Flüssigkeit: Tinte, Rauch und Wirbel in bewegtem Wasser (braucht numpy).

    f = Fluid(200, 200); f.paint(100, 180, 0, -3, "#e63a2e", radius=8); f.step(); image(f.image(pal[0]), 0, 0, 800, 800)
    Alle Angaben in Feldpunkten, Geschwindigkeit in Feldpunkten je Schritt. swirl: verstärkt kleine Wirbel (0 … 1),
    viscosity: Zähigkeit, fade: Anteil der Farbe, der je Schritt verblasst, buoyancy: Tinte steigt auf (negativ: sinkt),
    walls=False: verbundene Ränder.
    """

    def __init__(self, cols, rows, viscosity=0.0, swirl=0.2, fade=0.0, buoyancy=0.0, drag=0.002, walls=True):
        self._np = np = _numpy("Fluid")
        self.cols, self.rows = int(cols), int(rows)
        if min(self.cols, self.rows) < 8:
            raise ValueError("Fluid(): Das Feld muss mindestens 8 × 8 groß sein")
        self.viscosity, self.swirl, self.fade = float(viscosity), float(swirl), float(fade)
        self.buoyancy, self.drag, self.walls = float(buoyancy), float(drag), bool(walls)
        self.u, self.v = np.zeros((self.rows, self.cols)), np.zeros((self.rows, self.cols))
        self.ink = np.zeros((self.rows, self.cols, 4))       # colour × density, density
        self._y, self._x = np.mgrid[:self.rows, :self.cols].astype(float)
        k = 2 if self.walls else 1
        ky, kx = np.fft.fftfreq(self.rows * k)[:, None] * math.tau, np.fft.rfftfreq(self.cols * k)[None] * math.tau
        self._k2 = kx * kx + ky * ky
        # the highest frequency has no sign, so it takes no part in the projection
        self._kx = np.where(np.abs(kx) > math.pi - 1e-9, 0, kx) + 0 * ky
        self._ky = np.where(np.abs(ky) > math.pi - 1e-9, 0, ky) + 0 * kx
        d = self._kx ** 2 + self._ky ** 2
        self._inv = np.where(d > 0, 1 / np.where(d > 0, d, 1), 0)

    def _spot(self, x, y, radius):
        np = self._np
        dx, dy = self._x - x + 0.5, self._y - y + 0.5        # cell centres lie at .5
        if not self.walls:
            dx, dy = dx - self.cols * np.round(dx / self.cols), dy - self.rows * np.round(dy / self.rows)
        return np.exp(-(dx * dx + dy * dy) / max(1e-6, float(radius)) ** 2)

    def push(self, x, y, dx, dy, radius=10):
        """Strömung anstoßen: Das Wasser um (x, y) bekommt die Geschwindigkeit (dx, dy) dazu."""
        s = self._spot(x, y, radius)
        self.u += s * dx
        self.v += s * dy
        return self

    def drop(self, x, y, c, radius=10, amount=1.0):
        """Tinte der Farbe c an (x, y) zugeben."""
        col = to_color(c if isinstance(c, tuple) else (c,))
        add = self._spot(x, y, radius) * float(amount) * col.a
        add = self._np.minimum(add, 1)
        # new ink covers what is there already, so the density never exceeds 1
        self.ink *= (1 - add)[..., None]
        self.ink += add[..., None] * self._np.array([col.r / 255, col.g / 255, col.b / 255, 1.0])
        return self

    def paint(self, x, y, dx, dy, c, radius=10, amount=1.0):
        """push() und drop() in einem: farbiger Strahl."""
        return self.push(x, y, dx, dy, radius).drop(x, y, c, radius, amount)

    def _look(self, field, x, y):
        """Values between the cells (bilinear)."""
        np = self._np
        if self.walls:
            x, y = np.clip(x, 0, self.cols - 1), np.clip(y, 0, self.rows - 1)
        x0, y0 = np.floor(x), np.floor(y)
        fx, fy = x - x0, y - y0
        x0, y0 = x0.astype(np.intp) % self.cols, y0.astype(np.intp) % self.rows
        x1, y1 = x0 + 1, y0 + 1
        if self.walls:
            x1, y1 = np.minimum(x1, self.cols - 1), np.minimum(y1, self.rows - 1)
        else:
            x1, y1 = x1 % self.cols, y1 % self.rows
        if field.ndim == 3:
            fx, fy = fx[..., None], fy[..., None]
        corners = field[y0, x0], field[y0, x1], field[y1, x0], field[y1, x1]
        a, b, c, d = corners
        return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy, corners

    def _project(self):
        """Remove everything that would compress the water; also applies viscosity."""
        np, u, v = self._np, self.u, self.v
        if self.walls:                                       # mirror images make the flow stop at the walls
            u, v = np.concatenate([u, -u[:, ::-1]], 1), np.concatenate([v, v[:, ::-1]], 1)
            u, v = np.concatenate([u, u[::-1]], 0), np.concatenate([v, -v[::-1]], 0)
        fu, fv = np.fft.rfft2(u), np.fft.rfft2(v)
        p = (self._kx * fu + self._ky * fv) * self._inv
        calm = np.exp(-self._k2 * self.viscosity) if self.viscosity else 1.0
        shape = u.shape
        self.u = np.fft.irfft2((fu - self._kx * p) * calm, shape)[:self.rows, :self.cols]
        self.v = np.fft.irfft2((fv - self._ky * p) * calm, shape)[:self.rows, :self.cols]

    def curl(self):
        """Wirbelstärke als Feld (Vorzeichen = Drehrichtung)."""
        np = self._np
        if self.walls:
            return np.gradient(self.v, axis=1) - np.gradient(self.u, axis=0)
        return ((np.roll(self.v, -1, 1) - np.roll(self.v, 1, 1)) - (np.roll(self.u, -1, 0) - np.roll(self.u, 1, 0))) / 2

    def speed(self):
        """Betrag der Geschwindigkeit als Feld, z. B. für colorize()."""
        return self._np.hypot(self.u, self.v)

    def step(self, n=1):
        """n Zeitschritte rechnen."""
        np = self._np
        for _ in range(int(n)):
            if self.swirl:
                w = self.curl()
                gy, gx = np.gradient(np.abs(w))
                size = np.hypot(gx, gy) + 1e-5
                self.u += self.swirl * gy / size * w
                self.v -= self.swirl * gx / size * w
            if self.buoyancy:
                self.v -= self.buoyancy * self.ink[..., 3]
            self._project()
            bx, by = self._x - self.u, self._y - self.v
            both, _c = self._look(np.stack([self.u, self.v], 2), bx, by)
            # ink: MacCormack step (there and back again) keeps the edges sharp, limited to the values around
            there, corners = self._look(self.ink, bx, by)
            back, _c = self._look(there, self._x + self.u, self._y + self.v)
            sharp = there + (self.ink - back) / 2
            low, high = np.minimum.reduce(corners), np.maximum.reduce(corners)
            self.ink = np.clip(sharp, low, high) * (1 - self.fade)
            self.u, self.v = both[..., 0] * (1 - self.drag), both[..., 1] * (1 - self.drag)
        return self

    def image(self, background="#ffffff"):
        """Farbfeld H × W × 3 für image(): Tinte auf dem Hintergrund."""
        np = self._np
        col = to_color(background if isinstance(background, tuple) else (background,))
        paper = np.array([col.r, col.g, col.b]) / 255
        return np.clip(self.ink[..., :3] + paper * (1 - self.ink[..., 3:]), 0, 1)


# ---------------------------------------------------------------------------- soft bodies
def _area(pts):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) / 2


class SoftBody:
    """One jelly body: .points (outline), .center, .area, .kind (free for the sketch), .rest_area."""

    def __init__(self, points, stiffness, firmness, kind):
        pts = [[float(p[0]), float(p[1])] for p in points]
        if len(pts) < 3 or abs(_area(pts)) < 1e-9:
            raise ValueError("SoftBodies: Ein Körper braucht mindestens drei Punkte und eine Fläche")
        if _area(pts) < 0:
            pts.reverse()
        self.points, self.old = pts, [p[:] for p in pts]
        self.kind, self.stiffness, self.firmness = kind, float(stiffness), float(firmness)
        self.rest_area = _area(pts)
        self.lengths = [math.dist(a, b) for a, b in zip(pts, pts[1:] + pts[:1])]
        cx, cy = self.center
        self.rest = [(p[0] - cx, p[1] - cy) for p in pts]

    @property
    def center(self):
        n = len(self.points)
        return sum(p[0] for p in self.points) / n, sum(p[1] for p in self.points) / n

    @property
    def area(self):
        return _area(self.points)

    def grow(self, factor):
        """Aufblasen oder schrumpfen (Faktor für den Durchmesser)."""
        f = float(factor)
        if f <= 0:
            raise ValueError("grow(): Der Faktor muss größer als 0 sein")
        self.rest_area *= f * f
        self.lengths = [v * f for v in self.lengths]
        self.rest = [(x * f, y * f) for x, y in self.rest]
        return self

    def _box(self):
        xs, ys = [p[0] for p in self.points], [p[1] for p in self.points]
        return min(xs), min(ys), max(xs), max(ys)

    def _relax(self):
        pts, n = self.points, len(self.points)
        for i, rest in enumerate(self.lengths):              # skin
            a, b = pts[i], pts[(i + 1) % n]
            dx, dy = b[0] - a[0], b[1] - a[1]
            d = math.hypot(dx, dy) or 1e-9
            k = (d - rest) / d * 0.5
            a[0] += dx * k
            a[1] += dy * k
            b[0] -= dx * k
            b[1] -= dy * k
        # constant area: move every point along the gradient of the area
        grad = [((pts[(i + 1) % n][1] - pts[i - 1][1]) / 2, (pts[i - 1][0] - pts[(i + 1) % n][0]) / 2)
                for i in range(n)]
        size = sum(g[0] * g[0] + g[1] * g[1] for g in grad) or 1e-9
        k = (self.rest_area - _area(pts)) / size * self.firmness
        limit = 0.25 * math.sqrt(abs(self.rest_area))
        for p, g in zip(pts, grad):
            p[0] += max(-limit, min(limit, g[0] * k))
            p[1] += max(-limit, min(limit, g[1] * k))
        if self.stiffness:                                   # memory of the shape, turned to fit best
            cx, cy = self.center
            c = sum((p[0] - cx) * r[0] + (p[1] - cy) * r[1] for p, r in zip(pts, self.rest))
            s = sum((p[1] - cy) * r[0] - (p[0] - cx) * r[1] for p, r in zip(pts, self.rest))
            m = math.hypot(c, s) or 1.0
            c, s = c / m, s / m
            for p, (rx, ry) in zip(pts, self.rest):
                p[0] += (cx + rx * c - ry * s - p[0]) * self.stiffness
                p[1] += (cy + rx * s + ry * c - p[1]) * self.stiffness


@tool("Simulation")
class SoftBodies:
    """Weiche Körper: Tropfen und Formen aus Gelee, die fallen, quetschen und sich stapeln (ohne Zusatzpakete).

    welt = SoftBodies(width, height); welt.blob(400, 100, 60, kind=2); welt.step()
    for k in welt.bodies: polygon(k.points)          k.kind, k.center, k.grow(1.1)
    gravity: Schwerkraft je Schritt, friction: Reibung am Rand und aneinander (0 … 1), drag: Luftwiderstand.
    """

    def __init__(self, width, height, gravity=(0.0, 0.4), friction=0.3, drag=0.005, iterations=6):
        self.w, self.h = float(width), float(height)
        if min(self.w, self.h) <= 0:
            raise ValueError("SoftBodies(): Die Fläche muss größer als 0 sein")
        self.gravity = (float(gravity[0]), float(gravity[1]))
        self.friction, self.drag, self.iterations = float(friction), float(drag), max(1, int(iterations))
        self.bodies: list[SoftBody] = []
        self._pulls: list = []

    def blob(self, x, y, r, points=20, stiffness=0.02, firmness=0.8, kind=0):
        """Runder Tropfen. stiffness: Formtreue (0 = Haut mit Wasser, 0.3 = Gummi), firmness: Druck im Inneren."""
        n = int(points)
        return self.shape([(x + r * math.cos(math.tau * i / n), y + r * math.sin(math.tau * i / n))
                           for i in range(n)], stiffness, firmness, kind)

    def shape(self, points, stiffness=0.08, firmness=0.8, kind=0):
        """Körper mit beliebigem Umriss (Punktliste mit möglichst gleichen Abständen)."""
        body = SoftBody(points, stiffness, firmness, kind)
        self.bodies.append(body)
        return body

    def pull(self, x, y, strength=1.0, radius=120.0):
        """Im nächsten Schritt alles um (x, y) anziehen (negativ: wegstoßen), z. B. zur Maus."""
        self._pulls.append((float(x), float(y), float(strength), float(radius)))

    def step(self, n=1):
        """n Zeitschritte rechnen."""
        for _ in range(int(n)):
            pulls, self._pulls = self._pulls, []
            keep = 1 - self.drag
            for body in self.bodies:
                for p, o in zip(body.points, body.old):
                    ax, ay = self.gravity
                    for x, y, s, r in pulls:
                        d = math.hypot(x - p[0], y - p[1])
                        if 1e-9 < d < r:
                            k = s * (1 - d / r) / d
                            ax += (x - p[0]) * k
                            ay += (y - p[1]) * k
                    vx, vy = (p[0] - o[0]) * keep + ax, (p[1] - o[1]) * keep + ay
                    o[0], o[1] = p
                    p[0] += vx
                    p[1] += vy
            for _i in range(self.iterations):
                for body in self.bodies:
                    body._relax()
                self._collide()
                self._walls()
        return self

    def _walls(self):
        for body in self.bodies:
            for p, o in zip(body.points, body.old):
                if p[0] < 0 or p[0] > self.w:
                    p[0] = min(self.w, max(0.0, p[0]))
                    o[1] += (p[1] - o[1]) * self.friction
                if p[1] < 0 or p[1] > self.h:
                    p[1] = min(self.h, max(0.0, p[1]))
                    o[0] += (p[0] - o[0]) * self.friction

    def _collide(self):
        boxes = [b._box() for b in self.bodies]
        order = sorted(range(len(boxes)), key=lambda i: boxes[i][0])
        for at, i in enumerate(order):
            a = boxes[i]
            for j in order[at + 1:]:
                b = boxes[j]
                if b[0] > a[2]:
                    break
                if b[1] <= a[3] and a[1] <= b[3]:
                    self._push_out(self.bodies[i], self.bodies[j], b)
                    self._push_out(self.bodies[j], self.bodies[i], a)

    def _push_out(self, body, other, box):
        """Every corner of body inside other goes to the nearest edge; both sides give way."""
        poly, n = other.points, len(other.points)
        for p, o in zip(body.points, body.old):
            x, y = p
            if not (box[0] <= x <= box[2] and box[1] <= y <= box[3]):
                continue
            hit, best = False, None
            for k in range(n):
                a, b = poly[k], poly[(k + 1) % n]
                if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]:
                    hit = not hit
                ex, ey = b[0] - a[0], b[1] - a[1]
                t = max(0.0, min(1.0, ((x - a[0]) * ex + (y - a[1]) * ey) / (ex * ex + ey * ey or 1e-9)))
                dx, dy = a[0] + ex * t - x, a[1] + ey * t - y
                d = dx * dx + dy * dy
                if best is None or d < best[0]:
                    best = (d, dx, dy, a, b, t)
            if not hit:
                continue
            _d, dx, dy, a, b, t = best
            p[0] += dx * 0.5
            p[1] += dy * 0.5
            share = 0.5 / ((1 - t) ** 2 + t ** 2)
            a[0] -= dx * share * (1 - t)
            a[1] -= dy * share * (1 - t)
            b[0] -= dx * share * t
            b[1] -= dy * share * t
            # friction: lose part of the motion against the other body
            o[0] += (p[0] - o[0]) * self.friction * 0.1
            o[1] += (p[1] - o[1]) * self.friction * 0.1
