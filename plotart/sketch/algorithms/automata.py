"""Cellular automata with many states, falling sand, sandpiles, snow crystals, automata in 3D. All need numpy.

Automaton      Generations rules ("B2/S/C3"), cyclic automata, Larger than Life, forest fire, hodgepodge machine.
               Rules collected in Mirek's Cellebration, http://www.mirekw.com/ca/ca_rules.html
               Larger than Life: Kellie M. Evans 2001, https://doi.org/10.46298/dmtcs.2296
Snowflake      Clifford A. Reiter 2005, "A local cellular model for snow crystal growth",
               https://doi.org/10.1016/j.chaos.2004.06.071
sandpile       Bak, Tang & Wiesenfeld 1987, https://doi.org/10.1103/PhysRevLett.59.381
"""
from __future__ import annotations

import math
import random as _random
import re

from ..tools import tool
from .life import _numpy

CAT = "Simulation"

# name -> (rule, density of the random start)
RULES = {
    "gehirn": ("B2/S/C3", 0.3),                 # Brian's Brain
    "sternenkrieg": ("B2/S345/C4", 0.3),        # Star Wars
    "spiralen": ("B234/S2/C5", 0.1),
    "feuerwerk": ("B13/S2/C21", 0.02),
    "raupen": ("B378/S124567/C4", 0.4),
    "wellen": ("R3/T5/C8/M", 1.0),              # cyclic: spirals grow out of noise
    "mosaik": ("R1/T1/C14/N", 1.0),
    "streifen": ("R3/T4/C5/N", 1.0),
    "tapete": ("R1/T3/C3/M", 1.0),              # the "313" rule
    "kaefer": ("R5/B34-45/S34-58", 0.5),        # Bosco's rule: bugs that glide
    "inseln": ("R4/B41-81/S40-80", 0.5),        # majority vote
    "waldbrand": ("waldbrand", 0.6),
    "chemie": ("chemie", 1.0),                  # hodgepodge machine (Belousov–Zhabotinsky)
}


def _numbers(text):
    """"2,4-6" → {2, 4, 5, 6}; without comma or minus every digit counts by itself ("23" → {2, 3})."""
    if not re.search(r"[,-]", text):
        return {int(c) for c in text}
    out = set()
    for part in filter(None, text.split(",")):
        a, _, b = part.partition("-")
        out.update(range(int(a), int(b or a) + 1))
    return out


def _parse_rule(rule):
    if rule in ("waldbrand", "chemie"):
        return {"kind": rule, "states": 3 if rule == "waldbrand" else 101}
    fail = ValueError(f"Automaton(): Regel „{rule}“ nicht verstanden. Möglich sind z. B. \"B3/S23\", \"B2/S/C3\", "
                      f"\"R3/T5/C8/M\", \"R5/B34-45/S34-58\" oder {', '.join(RULES)}")
    parts = {}
    for part in str(rule).upper().replace(" ", "").split("/"):
        if part in ("M", "N"):
            parts["hood"] = part
        elif part[:1] in tuple("BSCRT") and part[:1] not in parts and re.fullmatch(r"[0-9,-]*", part[1:]):
            parts[part[0]] = part[1:]
        else:
            raise fail
    try:
        reach, states = int(parts.get("R", 1)), int(parts.get("C", 2))
        if not 1 <= reach <= 12 or not 2 <= states <= 255:
            raise fail
        if "T" in parts:
            return {"kind": "zyklus", "states": states, "reach": reach, "hood": parts.get("hood", "M"),
                    "threshold": int(parts["T"])}
        if "B" not in parts:
            raise fail
        return {"kind": "generationen", "states": states, "reach": reach, "hood": parts.get("hood", "M"),
                "born": sorted(_numbers(parts["B"])), "survive": sorted(_numbers(parts.get("S", "")))}
    except ValueError:
        raise fail from None


@tool(CAT, needs_rng=True)
class Automaton:
    """Zellautomat mit vielen Zuständen: a = Automaton(200, 200, "wellen"); a.step(); image(colorize(a.field(), pal), …).

    Regeln mit Namen: "gehirn", "sternenkrieg", "spiralen", "feuerwerk", "raupen", "wellen", "mosaik",
    "streifen", "tapete", "kaefer", "inseln", "waldbrand", "chemie". Eigene Regeln als Text:
    "B2/S/C3" (Geburt, Überleben, Zustände), "R3/T5/C8/M" (Reichweite, Schwelle, Zustände im Kreis; M = 8 Nachbarn,
    N = Raute), "R5/B34-45/S34-58" (große Reichweite). a.cells ist das Feld der Zustände, a.paint(x, y) malt hinein.
    Braucht numpy.
    """

    def __init__(self, cols, rows, rule="wellen", density=None, wrap=True, cells=None, rng=None):
        self._np = np = _numpy("Automaton")
        self.cols, self.rows, self.wrap = int(cols), int(rows), bool(wrap)
        if min(self.cols, self.rows) < 3:
            raise ValueError("Automaton(): mindestens 3 × 3 Zellen")
        text, usual = RULES.get(rule, (rule, None))
        self.rule = _parse_rule(text)
        self.states, kind = self.rule["states"], self.rule["kind"]
        if density is None:
            density = usual if usual is not None else 1.0 if kind == "zyklus" else 0.3
        self._gen = gen = np.random.default_rng((rng or _random.Random(1)).getrandbits(64))
        shape = (self.rows, self.cols)
        if cells is not None:
            self.cells = np.array(cells, dtype=np.int16) % self.states
            if self.cells.shape != shape:
                raise ValueError("Automaton(): cells braucht rows Zeilen mit je cols Werten")
        else:
            alive = gen.random(shape) < density
            values = gen.integers(0, self.states, shape) if kind in ("zyklus", "chemie") else 1
            self.cells = (alive * values).astype(np.int16)
        self.generation = 0
        reach = self.rule.get("reach", 1)
        self._offsets = [(dy, dx) for dy in range(-reach, reach + 1) for dx in range(-reach, reach + 1)
                         if (dx or dy) and (self.rule.get("hood", "M") == "M" or abs(dx) + abs(dy) <= reach)]

    def _shift(self, a, dy, dx, empty=0):
        np = self._np
        if self.wrap:
            return np.roll(a, (dy, dx), (0, 1))
        out = np.full_like(a, empty)
        h, w = a.shape
        if abs(dy) < h and abs(dx) < w:
            out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = \
                a[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)]
        return out

    def _count(self, mask):
        np = self._np
        mask = mask.astype(np.int16)
        reach = self.rule.get("reach", 1)
        if self.rule.get("hood", "M") == "M" and reach > 1:   # square: first along the rows, then along the columns
            line = sum(self._shift(mask, 0, d) for d in range(-reach, reach + 1))
            return sum(self._shift(line, d, 0) for d in range(-reach, reach + 1)) - mask
        return sum(self._shift(mask, dy, dx) for dy, dx in self._offsets)

    def step(self, n=1):
        """n Generationen rechnen."""
        for _ in range(int(n)):
            getattr(self, "_" + self.rule["kind"])()
            self.generation += 1
        return self

    def _generationen(self):
        np, c, r = self._np, self.cells, self.rule
        near = self._count(c == 1)
        aged = np.where(c > 0, (c + 1) % self.states, 0)      # 1 alive, 2 … dying, then empty again
        self.cells = np.where(c == 0, np.isin(near, r["born"]), np.where((c == 1) & np.isin(near, r["survive"]), 1, aged)
                              ).astype(np.int16)

    def _zyklus(self):
        np, c = self._np, self.cells
        after = (c + 1) % self.states
        near = np.zeros(c.shape, np.int16)
        for dy, dx in self._offsets:
            near += self._shift(c, dy, dx, -1) == after
        self.cells = np.where(near >= self.rule["threshold"], after, c).astype(np.int16)

    def _waldbrand(self):                                     # 0 empty, 1 tree, 2 fire
        np, c = self._np, self.cells
        chance = self._gen.random(c.shape)
        burn = (c == 1) & ((self._count(c == 2) > 0) | (chance < 0.00002))
        self.cells = np.where(burn, 2, np.where(c == 2, 0, np.where((c == 0) & (chance > 0.985), 1, c))).astype(np.int16)

    def _chemie(self):                                        # healthy 0, infected 1 … 99, ill 100
        np, c, top = self._np, self.cells, self.states - 1
        ill = self._count(c == top)
        infected = self._count((c > 0) & (c < top))
        total = sum(self._shift(c, dy, dx) for dy, dx in self._offsets).astype(np.int32) + c
        self.cells = np.where(c == top, 0, np.where(c == 0, infected // 2 + ill // 3,
                              np.minimum(top, total // (infected + ill + 1) + 35))).astype(np.int16)
        self.cells = np.minimum(self.cells, top)

    def paint(self, x, y, radius=4, state=None):
        """Malt Zellen um (x, y) in einen Zustand; ohne state zufällig gestreut."""
        np = self._np
        yy, xx = np.ogrid[:self.rows, :self.cols]
        spot = (xx - x) ** 2 + (yy - y) ** 2 <= radius * radius
        if state is not None:
            self.cells[spot] = int(state) % self.states
        elif self.rule["kind"] == "waldbrand":
            self.cells[spot & (self.cells == 1)] = 2
        else:
            wild = self.rule["kind"] in ("zyklus", "chemie")
            self.cells[spot] = self._gen.integers(0, self.states if wild else 2, int(spot.sum()))
        return self

    def field(self):
        """Zustände als Feld 0 … 1 für colorize(); bei Geburt/Überleben leuchten lebende Zellen, sterbende verblassen."""
        np, c = self._np, self.cells
        if self.rule["kind"] == "generationen":
            return np.where(c > 0, (self.states - c) / (self.states - 1), 0.0)
        return c / (self.states - 1)


@tool(CAT)
def automaton_rules():
    """Die Namen aller fertigen Regeln für Automaton(), z. B. für param(…, options=automaton_rules())."""
    return list(RULES)


# ---------------------------------------------------------------------------- falling sand
_MATERIALS = ["luft", "sand", "wasser", "stein", "holz", "pflanze", "feuer", "rauch", "lava", "oel"]
_WEIGHT = [2, 6, 4, 99, 99, 99, 1, 1, 5, 3]                   # heavier sinks, 99 never moves
_FLUID = {"wasser": 8, "lava": 2, "oel": 5, "rauch": 2, "feuer": 1}          # cells per step


@tool(CAT, needs_rng=True)
class FallingSand:
    """Fallender Sand: Welt aus Stoffen, die rieseln, fließen, brennen und wachsen (braucht numpy).

    s = FallingSand(200, 200); s.paint(100, 10, 6, "sand"); s.step(); image(s.image(), 0, 0, width, height, smooth=False)
    Stoffe: "luft", "sand", "wasser", "stein", "holz", "pflanze", "feuer", "rauch", "lava", "oel".
    s.cells[y][x] ist die Nummer des Stoffs (Reihenfolge wie oben), s.count("sand") zählt.
    """

    materials = _MATERIALS

    def __init__(self, cols, rows, rng=None):
        self._np = np = _numpy("FallingSand")
        self.cols, self.rows = int(cols), int(rows)
        if min(self.cols, self.rows) < 4:
            raise ValueError("FallingSand(): mindestens 4 × 4 Zellen")
        self._gen = np.random.default_rng((rng or _random.Random(1)).getrandbits(64))
        self.cells = np.zeros((self.rows, self.cols), np.uint8)
        self._weight = np.array([*_WEIGHT, 99], np.int16)     # the last one: flames that cling to their fuel
        self._tint = self._gen.random((self.rows, self.cols))  # grain of the colours

    def _id(self, material):
        if material not in _MATERIALS:
            raise ValueError(f"FallingSand(): Stoff „{material}“ gibt es nicht. Möglich: {', '.join(_MATERIALS)}")
        return _MATERIALS.index(material)

    def paint(self, x, y, radius, material="sand", amount=1.0):
        """Kreis aus einem Stoff; amount < 1 streut locker."""
        np, k = self._np, self._id(material)
        yy, xx = np.ogrid[:self.rows, :self.cols]
        spot = (xx - x) ** 2 + (yy - y) ** 2 <= radius * radius
        self.cells[spot & (self._gen.random(spot.shape) < amount)] = k
        return self

    def rect(self, x, y, w, h, material="stein"):
        """Rechteck aus einem Stoff."""
        x0, y0 = max(0, int(x)), max(0, int(y))
        self.cells[y0:max(0, int(y + h)), x0:max(0, int(x + w))] = self._id(material)
        return self

    def count(self, material):
        """Anzahl der Zellen eines Stoffs."""
        return int((self.cells == self._id(material)).sum())

    def _swap(self, a, b, extra=None, chance=1.0):
        """Swap the views a (above) and b (below) wherever a is heavier."""
        np = self._np
        wa, wb = self._weight[a], self._weight[b]
        go = (wa > wb) & (wa < 99) & (wb < 99)
        if extra is not None:
            go &= extra
        if chance < 1:
            go &= self._gen.random(go.shape) < chance
        keep = a[go].copy()
        a[go] = b[go]
        b[go] = keep

    def step(self, n=1):
        """n Zeitschritte rechnen."""
        np, gen = self._np, self._gen
        for _ in range(int(n)):
            c = self.cells
            wood, plant, fire, oil = (_MATERIALS.index(m) for m in ("holz", "pflanze", "feuer", "oel"))
            clinging = (c == fire) & self._touch((c == wood) | (c == plant) | (c == oil))
            c[clinging] = len(_MATERIALS)
            for first in ((0, 1) if gen.random() < 0.5 else (1, 0)):     # pairs of rows never overlap
                end = first + (self.rows - first) // 2 * 2
                self._swap(c[first:end:2], c[first + 1:end:2])
                up, down = c[first:end:2], c[first + 1:end:2]
                for side in ((1, -1) if gen.random() < 0.5 else (-1, 1)):
                    if side > 0:
                        self._swap(up[:, :-1], down[:, 1:], chance=0.7)
                    else:
                        self._swap(up[:, 1:], down[:, :-1], chance=0.7)
            for name, reach in _FLUID.items():                            # liquids and gases run along each row …
                k = _MATERIALS.index(name)
                if not (c == k).any():
                    continue
                right = gen.random((self.rows, 1)) < 0.5                   # … a few cells in one direction
                for turn in range(reach):
                    first = turn % 2
                    end = first + (self.cols - first) // 2 * 2
                    a, b = c[:, first:end:2], c[:, first + 1:end:2]
                    if name in ("wasser", "lava", "oel"):                 # in free fall it only falls
                        rest = np.ones(c.shape, bool)
                        rest[:-1] = c[1:] != 0
                        a_free, b_free = rest[:, first:end:2], rest[:, first + 1:end:2]
                    else:
                        a_free = b_free = True
                    go = np.where(right, (a == k) & (b == 0) & a_free, (a == 0) & (b == k) & b_free) & (gen.random(a.shape) < 0.9)
                    keep = a[go].copy()
                    a[go] = b[go]
                    b[go] = keep
            c[clinging] = fire
            self._react()
        return self

    def _touch(self, mask):
        out = self._np.zeros_like(mask)
        out[1:] |= mask[:-1]
        out[:-1] |= mask[1:]
        out[:, 1:] |= mask[:, :-1]
        out[:, :-1] |= mask[:, 1:]
        return out

    def _react(self):
        np, c = self._np, self.cells
        air, _, water, stone, wood, plant, fire, smoke, lava, oil = range(10)
        luck = self._gen.random(c.shape)
        near_water, near_plant = self._touch(c == water), self._touch(c == plant)
        near_lava, hot = self._touch(c == lava), self._touch((c == fire) | (c == lava))
        new = c.copy()
        new[(c == wood) & hot & (luck < 0.04)] = fire
        new[(c == plant) & hot & (luck < 0.15)] = fire
        new[(c == oil) & hot & (luck < 0.3)] = fire
        new[(c == water) & near_plant & (luck < 0.02)] = plant
        new[(c == water) & near_lava] = smoke
        new[(c == lava) & near_water] = stone
        fuel = self._touch((c == wood) | (c == plant) | (c == oil))
        new[(c == fire) & (luck < np.where(fuel, 0.01, 0.15))] = smoke
        new[(c == fire) & near_water] = smoke
        new[(c == smoke) & (luck < 0.012)] = air
        self.cells = new

    def image(self, colors=None):
        """RGB-Feld für image(); colors = {"sand": "#…"} ändert einzelne Farben."""
        from ..color import to_color
        np = self._np
        table = {"luft": "#12131a", "sand": "#e2b866", "wasser": "#3a86c8", "stein": "#6b6d78", "holz": "#7a4b2a",
                 "pflanze": "#4f9d4a", "feuer": "#ff7a1f", "rauch": "#3a3b45", "lava": "#e8391c", "oel": "#4a3a52"}
        for name, value in (colors or {}).items():
            self._id(name)
            table[name] = value
        lut = np.array([[v / 255 for v in to_color((table[m],)).rgba[:3]] for m in _MATERIALS])
        shade = np.where(self.cells == 0, 1.0, 0.82 + 0.3 * self._tint)
        return np.clip(lut[self.cells] * shade[..., None], 0, 1)


# ---------------------------------------------------------------------------- sandpile
@tool(CAT)
def sandpile(size=201, grains=60000, spots=None):
    """Sandhaufen, der bei 4 Körnern je Feld umkippt → Feld mit 0 … 3 Körnern: geordnete, fraktale Muster (braucht numpy).

    grains Körner fallen in die Mitte oder auf jede Stelle in spots = [(spalte, zeile), …]. Was über den Rand fällt, ist weg.
    """
    np = _numpy("sandpile")
    n, grains = int(size), int(grains)
    if n < 3 or grains < 0:
        raise ValueError("sandpile(): size mindestens 3, grains nicht negativ")
    a = np.zeros((n + 2, n + 2), np.int64)
    for x, y in spots or [(n // 2, n // 2)]:
        if not (0 <= x < n and 0 <= y < n):
            raise ValueError("sandpile(): spots müssen im Feld liegen")
        a[int(y) + 1, int(x) + 1] += grains
    while True:
        rows, cols = np.nonzero(a >= 4)
        if not len(rows):
            return a[1:-1, 1:-1]
        box = a[rows.min() - 1:rows.max() + 2, cols.min() - 1:cols.max() + 2]   # only where something topples
        fall = box >> 2
        box -= fall << 2
        box[1:] += fall[:-1]
        box[:-1] += fall[1:]
        box[:, 1:] += fall[:, :-1]
        box[:, :-1] += fall[:, 1:]
        a[0] = a[-1] = 0
        a[:, 0] = a[:, -1] = 0


# ---------------------------------------------------------------------------- snow crystals
@tool(CAT)
class Snowflake:
    """Schneeflocke, die Zelle für Zelle in einem Sechseck-Gitter wächst (braucht numpy).

    f = Snowflake(size=121, vapor=0.4, add=0.001); f.step(200); for x, y, eis in f.crystals(300): circle(x, y, 4)
    vapor: Wasserdampf rundherum (0.3 … 0.9: verästelt bis flächig), add: Nachschub je Schritt, spread: wie schnell
    sich Dampf verteilt. f.field(400) liefert ein quadratisches Feld 0 … 1, z. B. für contour_lines().
    """

    def __init__(self, size=121, vapor=0.4, add=0.001, spread=1.0):
        self._np = np = _numpy("Snowflake")
        self.size = n = int(size) | 1                         # odd, so there is a middle
        if n < 9 or not 0 <= vapor < 1 or not 0 < spread <= 2:
            raise ValueError("Snowflake(): size mindestens 9, vapor 0 … 1, spread bis 2")
        self.add, self.spread = float(add), float(spread)
        self.vapor = float(vapor)
        self.water = np.full((n, n), self.vapor)
        self.water[n // 2, n // 2] = 1.0
        r, q = np.mgrid[:n, :n] - n // 2                      # axial coordinates of the hexagons
        self._ring = np.maximum(np.maximum(abs(q), abs(r)), abs(q + r))
        self._q, self._r = q, r
        self.done = False

    def _near(self, a):
        """Sum over the six neighbours."""
        p = self._np.pad(a, 1, mode="edge")
        return (p[1:-1, 2:] + p[1:-1, :-2] + p[2:, 1:-1] + p[:-2, 1:-1] + p[2:, :-2] + p[:-2, 2:])

    def step(self, n=1):
        """n Zeitschritte; am Rand des Gitters hört das Wachstum auf (f.done)."""
        np, last = self._np, self.size // 2
        for _ in range(int(n)):
            ice = self.water >= 1
            if (ice & (self._ring >= last - 2)).any():
                self.done = True
                break
            wet = ice | (self._near(ice.astype(float)) > 0)   # ice and everything touching it keeps its water
            free = np.where(wet, 0.0, self.water)
            free += self.spread * (self._near(free) / 6 - free) / 2
            self.water = free + np.where(wet, self.water + self.add, 0.0)
            self.water[self._ring >= last] = self.vapor
        return self

    def crystals(self, radius=300.0):
        """Eis-Zellen als (x, y, Dicke), Mitte bei (0, 0); radius ist der Abstand bis zum Rand des Gitters."""
        np = self._np
        s = radius / (self.size // 2)
        ice = self.water >= 1
        q, r, w = self._q[ice], self._r[ice], self.water[ice]
        return list(zip(((q + r / 2) * s).tolist(), (r * math.sqrt(3) / 2 * s).tolist(), w.tolist()))

    def field(self, size=400):
        """Quadratisches Feld: 0 Dampf, 0.5 Eisrand, 1 dickes Eis."""
        np, m = self._np, self.size // 2
        yy, xx = (np.mgrid[:size, :size] + 0.5) / size * 2 - 1
        r = yy * m / (math.sqrt(3) / 2)
        q = xx * m - r / 2
        ice = np.where(self.water >= 1, 0.5 + 0.5 * np.minimum(1, (self.water - 1) / 0.8), 0.45 * self.water)
        q, r = q + m, r + m
        inside = (q >= 0) & (r >= 0) & (q < 2 * m) & (r < 2 * m)
        q, r = np.clip(q, 0, 2 * m - 1e-6), np.clip(r, 0, 2 * m - 1e-6)
        i, j = r.astype(int), q.astype(int)
        u, v = r - i, q - j
        out = (ice[i, j] * (1 - u) * (1 - v) + ice[i, j + 1] * (1 - u) * v + ice[i + 1, j] * u * (1 - v)
               + ice[i + 1, j + 1] * u * v)
        return np.where(inside, out, 0.45 * self.vapor)


# ---------------------------------------------------------------------------- automata in 3D
RULES3D = {
    "koralle": "S5-8/B6,7,9,12/C4/M", "wolken": "S13-26/B13,14,17,18,19/C2/M", "kristall": "S0-6/B1,3/C2/N",
    "pyro": "S4-7/B6-8/C10/M", "amoebe": "S9-26/B5-7,12,13,15/C5/M",
    "architekt": "S4-6/B3/C2/M",
}


@tool(CAT, needs_rng=True)
class Automaton3D:
    """Zellautomat in 3D: a = Automaton3D(32, "koralle"); a.step(10); mesh(*a.mesh(300)) (braucht numpy).

    Regeln: "koralle", "wolken", "kristall", "pyro", "amoebe", "architekt" oder ein Text wie
    "S4/B4/C5/M" (Überleben, Geburt, Zustände; M = 26 Nachbarn, N = 6). start: "punkt", "kern" (zufälliger Würfel in
    der Mitte) oder "zufall"; ohne Angabe passend zur Regel. a.cells ist das Feld (n × n × n), a.voxels(300) listet
    die Würfel als (x, y, z, zustand).
    """

    def __init__(self, n=32, rule="koralle", start=None, density=0.5, rng=None):
        self._np = np = _numpy("Automaton3D")
        start = start or {"wolken": "zufall", "kristall": "punkt"}.get(rule, "kern")
        self.n = n = int(n)
        if not 5 <= n <= 160:
            raise ValueError("Automaton3D(): n zwischen 5 und 160")
        text = RULES3D.get(rule, rule)
        parts = {p[:1]: p[1:] for p in str(text).upper().replace(" ", "").split("/")}
        if not {"S", "B"} <= set(parts) or set(parts) - set("SBCMN"):
            raise ValueError(f"Automaton3D(): Regel „{rule}“ nicht verstanden. Möglich sind z. B. \"S4/B4/C5/M\" oder "
                             f"{', '.join(RULES3D)}")
        self.states = max(2, int(parts.get("C") or 2))
        self._born, self._survive = sorted(_numbers(parts["B"])), sorted(_numbers(parts["S"]))
        self._all = "N" not in parts
        gen = np.random.default_rng((rng or _random.Random(1)).getrandbits(64))
        self.cells = np.zeros((n, n, n), np.uint8)
        m = n // 2
        if start == "punkt":
            self.cells[m, m, m] = 1
        elif start == "kern":
            k = max(2, n // 8)
            self.cells[m - k:m + k, m - k:m + k, m - k:m + k] = gen.random((2 * k,) * 3) < density
        elif start == "zufall":
            self.cells[:] = gen.random((n, n, n)) < density
        else:
            raise ValueError('Automaton3D(): start ist "punkt", "kern" oder "zufall"')
        self.generation = 0

    def step(self, n=1):
        """n Generationen rechnen; außerhalb des Würfels ist alles leer."""
        np = self._np
        for _ in range(int(n)):
            c = self.cells
            p = np.pad((c == 1).astype(np.uint8), 1)
            if self._all:
                for axis in range(3):
                    total = p.copy()
                    head, tail = [slice(None)] * 3, [slice(None)] * 3
                    head[axis], tail[axis] = slice(1, None), slice(None, -1)
                    total[tuple(head)] += p[tuple(tail)]
                    total[tuple(tail)] += p[tuple(head)]
                    p = total
                near = p[1:-1, 1:-1, 1:-1] - (c == 1)
            else:
                near = (p[2:, 1:-1, 1:-1] + p[:-2, 1:-1, 1:-1] + p[1:-1, 2:, 1:-1] + p[1:-1, :-2, 1:-1]
                        + p[1:-1, 1:-1, 2:] + p[1:-1, 1:-1, :-2])
            aged = np.where(c > 0, (c + 1) % self.states, 0)
            self.cells = np.where(c == 0, np.isin(near, self._born),
                                  np.where((c == 1) & np.isin(near, self._survive), 1, aged)).astype(np.uint8)
            self.generation += 1
        return self

    def __len__(self):
        return int((self.cells > 0).sum())

    def voxels(self, size=300.0):
        """Alle gefüllten Zellen als (x, y, z, Zustand), Mitte bei (0, 0, 0)."""
        z, y, x = self._np.nonzero(self.cells)
        s, m = size / self.n, (self.n - 1) / 2
        return [((a - m) * s, (b - m) * s, (c - m) * s, int(k))
                for a, b, c, k in zip(x.tolist(), y.tolist(), z.tolist(), self.cells[z, y, x].tolist())]

    def mesh(self, size=300.0, colors=None):
        """Oberfläche für mesh(*a.mesh(…)): nur Würfelseiten, die man sieht. colors färbt von innen nach außen."""
        return voxel_mesh(self.cells, size, colors)


@tool("3D")
def voxel_mesh(cells, size=300.0, colors=None):
    """Würfel-Feld [z][y][x] → (Punkte, Flächen, True, Farben) für mesh(*voxel_mesh(…)), nur die sichtbaren Seiten (braucht numpy).

    colors: Palette, die von der Mitte nach außen läuft. size: längste Seite des ganzen Körpers.
    """
    from ..color import color_ramp
    np = _numpy("voxel_mesh")
    full = np.asarray(cells) > 0
    if full.ndim != 3:
        raise ValueError("voxel_mesh(): cells braucht drei Ebenen [z][y][x]")
    p = np.pad(full, 1)
    nz, ny, nx = full.shape
    s = size / max(full.shape)
    corners, tone = [], []
    axes = ((2, (1, 0, 0), (0, 1, 0), (0, 0, 1)), (1, (0, 1, 0), (0, 0, 1), (1, 0, 0)), (0, (0, 0, 1), (1, 0, 0), (0, 1, 0)))
    for axis, normal, u, v in axes:
        for sign in (1, -1):
            seen = full & ~np.roll(p, -sign, axis)[1:-1, 1:-1, 1:-1]
            z, y, x = np.nonzero(seen)
            if not len(x):
                continue
            base = np.stack([x, y, z], 1).astype(float)
            if sign > 0:
                base += normal
            a, b = (u, v) if sign > 0 else (v, u)             # counter-clockwise seen from outside
            corners.append(np.stack([base, base + a, base + np.add(a, b), base + b], 1))
            tone.append(np.sqrt((x + 0.5 - nx / 2) ** 2 + (y + 0.5 - ny / 2) ** 2 + (z + 0.5 - nz / 2) ** 2))
    if not corners:
        return [], [], True, None
    quads, far = np.concatenate(corners), np.concatenate(tone)
    key = (quads[..., 0] + (nx + 1) * (quads[..., 1] + (ny + 1) * quads[..., 2])).astype(np.int64)
    ids, index = np.unique(key.ravel(), return_inverse=True)
    pts = np.stack([ids % (nx + 1) - nx / 2, ids // (nx + 1) % (ny + 1) - ny / 2,
                    ids // ((nx + 1) * (ny + 1)) - nz / 2], 1) * s
    faces = index.reshape(-1, 4)
    shades = None
    if colors:
        lut = [color_ramp(colors, i / 31) for i in range(32)]
        shades = [lut[k] for k in (far / max(far.max(), 1e-9) * 31).astype(int).tolist()]
    return list(map(tuple, pts.tolist())), list(map(tuple, faces.tolist())), True, shades
