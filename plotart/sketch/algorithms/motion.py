"""Motion & structure: ants on a grid, kinematic chains, phase separation.

Turmite          Langton's ant and its relatives: a rule string or a full table with states,
                 cf. https://en.wikipedia.org/wiki/Turmite (pure Python)
Chain            chains, tentacles, arms; inverse kinematics with FABRIK (Aristidou & Lasenby, 2011),
                 https://www.andreasaristidou.com/FABRIK (pure Python)
PhaseSeparation  Cahn–Hilliard equation, two liquids that part; optional Ohta–Kawasaki term that stops the
                 coarsening; semi-implicit Fourier method (needs numpy)
"""
from __future__ import annotations

import math
import random as _random

from ..tools import tool


def _numpy(name):
    try:
        import numpy as np
        return np
    except ImportError:
        raise ValueError(f"{name}() braucht numpy: pip install numpy") from None


# ---------------------------------------------------------------------------- ants
_TURN = {"N": 0, "R": 1, "U": 2, "L": 3}
_MOVE = ((0, -1), (1, 0), (0, 1), (-1, 0))                   # up, right, down, left


@tool("Simulation", needs_rng=True)
class Turmite:
    """Langtons Ameise und Verwandte: Eine Ameise färbt Felder um und dreht sich je nach Farbe (ohne Zusatzpakete).

    a = Turmite(200, 200, "RL"); a.step(11000); image(colorize(a.field(), pal), 0, 0, width, height, smooth=False)
    rule: ein Buchstabe je Farbe – R rechts, L links, U umkehren, N geradeaus. "RL" ist Langtons Ameise, spannend
    sind auch "RLR", "LLRR", "LRRRRRLLR", "RRLLLRLLLRRR". Oder eine Tabelle rule[zustand][farbe] =
    (neue Farbe, Drehung, neuer Zustand). ants: Anzahl (die erste sitzt in der Mitte) oder Liste von (x, y).
    a.cells ist die Farbnummer je Feld (zeilenweise), a.ants enthält [x, y, richtung, zustand].
    """

    def __init__(self, cols, rows, rule="RL", ants=1, rng=None):
        rng = rng or _random.Random(1)
        self.cols, self.rows = int(cols), int(rows)
        if self.cols < 1 or self.rows < 1:
            raise ValueError("Turmite(): Das Feld braucht mindestens 1 × 1 Zellen")
        try:
            if isinstance(rule, str):
                rule = rule.upper()
                table = [[((c + 1) % len(rule), t, 0) for c, t in enumerate(rule)]]
            else:
                table = rule
            self.colors = len(table[0])
            self._table = [[(int(c), _TURN[t.upper()], int(s)) for c, t, s in row] for row in table]
            fits = all(len(row) == self.colors and all(0 <= c < self.colors and 0 <= s < len(table) for c, _t, s in row)
                       for row in self._table)
        except (KeyError, IndexError, TypeError, ValueError, AttributeError):
            fits = False
        if not fits or not 2 <= self.colors <= 256:
            raise ValueError('Turmite(): rule ist ein Text aus R, L, U, N (mindestens 2 Zeichen, z. B. "RL") '
                             "oder eine Tabelle rule[zustand][farbe] = (farbe, drehung, zustand)")
        self.cells = bytearray(self.cols * self.rows)
        if isinstance(ants, (int, float)):
            spots = [(self.cols // 2, self.rows // 2)]
            spots += [(rng.randrange(self.cols), rng.randrange(self.rows)) for _ in range(int(ants) - 1)]
            self.ants = [[x, y, 0 if i == 0 else rng.randrange(4), 0] for i, (x, y) in enumerate(spots[:int(ants)])]
        else:
            self.ants = [[int(x) % self.cols, int(y) % self.rows, 0, 0] for x, y in ants]
        self.steps = 0

    def step(self, n=1):
        """n Schritte für jede Ameise; am Rand geht es gegenüber weiter."""
        cells, table, cols, rows = self.cells, self._table, self.cols, self.rows
        n = int(n)

        def walk(ant, count):
            x, y, d, s = ant
            for _ in range(count):
                i = y * cols + x
                cells[i], turn, s = table[s][cells[i]]
                d = (d + turn) & 3
                dx, dy = _MOVE[d]
                x = (x + dx) % cols
                y = (y + dy) % rows
            ant[:] = x, y, d, s
        if len(self.ants) == 1:
            walk(self.ants[0], n)
        else:
            for _ in range(n):
                for ant in self.ants:
                    walk(ant, 1)
        self.steps += n
        return self

    def field(self):
        """Farbnummern als Zeilen von Werten 0 … 1, für colorize()."""
        k, w = self.colors - 1, self.cols
        return [[c / k for c in self.cells[r * w:(r + 1) * w]] for r in range(self.rows)]


# ---------------------------------------------------------------------------- chains
@tool("Simulation")
class Chain:
    """Kette aus festen Gliedern: Schlange, Tentakel oder Roboterarm (ohne Zusatzpakete).

    k = Chain(400, 800, 20, 25); k.reach(mouse_x, mouse_y); polygon(k.outline(40, 4))
    k.follow(x, y): der Kopf läuft zum Ziel, der Rest wird nachgezogen (Schlange).
    k.reach(x, y): der Fuß bleibt stehen, die Spitze greift nach dem Ziel (Tentakel).
    length: Länge je Glied oder Liste von Längen, bend: größter Knick zwischen zwei Gliedern in Grad.
    angle: Startrichtung in Grad (-90 = nach oben). k.points: Gelenke vom Kopf bzw. Fuß an.
    """

    def __init__(self, x, y, segments=20, length=20.0, bend=180.0, angle=-90.0):
        self.lengths = [float(v) for v in length] if hasattr(length, "__iter__") else [float(length)] * int(segments)
        if not self.lengths or min(self.lengths) <= 0:
            raise ValueError("Chain(): braucht mindestens ein Glied, jede Länge muss größer als 0 sein")
        if bend <= 0:
            raise ValueError("Chain(): bend muss größer als 0 sein")
        self.bend = math.radians(min(180.0, float(bend)))
        self.base = (float(x), float(y))
        a, p = math.radians(angle), [self.base]
        for d in self.lengths:
            p.append((p[-1][0] + d * math.cos(a), p[-1][1] + d * math.sin(a)))
        self.points = p

    def __len__(self):
        return len(self.points)

    @property
    def tip(self):
        """Letzter Punkt (x, y)."""
        return self.points[-1]

    def _pull(self, start, order):
        """Put the first joint of `order` on start and draw the others after it, not bending more than allowed."""
        p, limit = self.points, self.bend
        p[order[0]] = start
        before = None
        for a, b in zip(order, order[1:]):
            (x, y), (u, v) = p[a], p[b]
            w = math.atan2(v - y, u - x)
            if before is not None and limit < math.pi:
                turn = (w - before + math.pi) % math.tau - math.pi
                w = before + max(-limit, min(limit, turn))
            d = self.lengths[min(a, b)]
            p[b] = (x + d * math.cos(w), y + d * math.sin(w))
            before = w

    def follow(self, x, y):
        """Kopf (erster Punkt) an diese Stelle setzen, der Rest wird nachgezogen."""
        self._pull((float(x), float(y)), range(len(self.points)))
        return self

    def reach(self, x, y, speed=1.0, iterations=12):
        """Spitze nach (x, y) strecken, ohne den Fuß zu bewegen; speed: 1 = sofort, 0.1 = träge."""
        tx, ty = self.tip
        target = (tx + (x - tx) * speed, ty + (y - ty) * speed)
        there, back = range(len(self.points)), range(len(self.points) - 1, -1, -1)
        # a chain that is perfectly straight towards the target cannot fold: bend it a little
        bx, by = self.base
        if len(self.points) > 2 and math.dist(self.base, target) < sum(self.lengths):
            if all(abs((u - bx) * (target[1] - by) - (v - by) * (target[0] - bx)) < 1e-6 for u, v in self.points):
                dx, dy = tx - bx, ty - by
                far = math.hypot(dx, dy) or 1.0
                self.points = [(u - dy / far * 1e-2 * math.sin(math.pi * i / (len(there) - 1)),
                                v + dx / far * 1e-2 * math.sin(math.pi * i / (len(there) - 1)))
                               for i, (u, v) in enumerate(self.points)]
        for _ in range(int(iterations)):
            self._pull(target, back)
            self._pull(self.base, there)
            if math.dist(self.tip, target) < 0.01:
                break
        return self

    def outline(self, start=20.0, end=2.0):
        """Umriss als Punktliste für polygon(); start und end: Breite am ersten und letzten Punkt."""
        p, left, right = self.points, [], []
        for i, (x, y) in enumerate(p):
            (a, b), (c, d) = p[max(0, i - 1)], p[min(len(p) - 1, i + 1)]
            far = math.hypot(c - a, d - b) or 1.0
            w = (start + (end - start) * i / (len(p) - 1)) / 2
            nx, ny = -(d - b) / far * w, (c - a) / far * w
            left.append((x + nx, y + ny))
            right.append((x - nx, y - ny))
        return left + right[::-1]


# ---------------------------------------------------------------------------- phase separation
@tool("Simulation", needs_rng=True)
class PhaseSeparation:
    """Entmischung (Cahn-Hilliard): Zwei Flüssigkeiten trennen sich wie Öl und Wasser (braucht numpy).

    e = PhaseSeparation(256, 256); e.step(200); image(colorize(e.field(), pal), 0, 0, width, height)
    mix: Anteil der zweiten Flüssigkeit – 0.5 ergibt ein Labyrinth, 0.3 oder 0.7 Tropfen.
    width: Breite der Übergänge in Zellen, dt: Tempo. stop: hält die Vergröberung an, dann bleiben gleich
    breite Streifen oder Punkte stehen (0 = nie, 0.01 = grob, 0.05 = fein).
    Das Muster ist nahtlos kachelbar. e.paint(x, y, radius, 1) gibt etwas dazu.
    """

    def __init__(self, cols, rows, mix=0.5, width=2.0, stop=0.0, dt=1.0, noise=0.1, rng=None):
        self._np = np = _numpy("PhaseSeparation")
        self.cols, self.rows = int(cols), int(rows)
        if min(self.cols, self.rows) < 4:
            raise ValueError("PhaseSeparation(): Das Feld braucht mindestens 4 × 4 Zellen")
        if not 0 < mix < 1 or width <= 0 or dt <= 0 or stop < 0:
            raise ValueError("PhaseSeparation(): mix liegt zwischen 0 und 1, width und dt sind größer als 0, "
                             "stop ist mindestens 0")
        gen = np.random.default_rng((rng or _random.Random(1)).getrandbits(64))
        start = gen.normal(0, noise, (self.rows, self.cols))
        self.u = 2 * mix - 1 + start - start.mean()          # -1 = first liquid, 1 = second
        ky = 2 * math.pi * np.fft.fftfreq(self.rows)[:, None]
        kx = 2 * math.pi * np.fft.rfftfreq(self.cols)[None, :]
        k2 = kx * kx + ky * ky
        self._gain = dt * k2
        # the linear parts are solved implicitly, which stays stable for large steps
        self._below = 1 + dt * (2 * k2 + width ** 2 / 2 * k2 * k2 + stop * (k2 > 0))

    def step(self, n=1):
        """n Zeitschritte rechnen."""
        np = self._np
        for _ in range(int(n)):
            u = self.u
            change = np.fft.rfft2(u * u * u - 3 * u)
            self.u = np.fft.irfft2((np.fft.rfft2(u) - self._gain * change) / self._below, s=u.shape)
        return self

    def paint(self, x, y, radius=8, value=1.0):
        """Kreis aus Flüssigkeit setzen (value: 0 = erste, 1 = zweite), Position in Zellen."""
        np = self._np
        yy, xx = np.ogrid[:self.rows, :self.cols]
        dx, dy = np.abs(xx - x % self.cols), np.abs(yy - y % self.rows)
        inside = np.minimum(dx, self.cols - dx) ** 2 + np.minimum(dy, self.rows - dy) ** 2 <= radius ** 2
        self.u = np.where(inside, 2 * value - 1, self.u)
        return self

    def field(self):
        """Feld (rows × cols), 0 … 1, für colorize() oder contour_lines()."""
        return self._np.clip(self.u / 2 + 0.5, 0, 1)
