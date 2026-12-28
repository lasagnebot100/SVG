"""Analogue looks: photograms, ink lines, wave lines steered by pictures, motion curves.

Photogram       3-D lines exposed on photographic paper: depth of field, halation, grain (needs numpy)
surface_lines   lattice of any parametric surface as 3-D lines, food for Photogram and polyline3d()
InkPaper        strokes made of many small marks with a pressure curve and several passes (needs numpy)
wave_lines      sine lines, one picture sets the amplitude, another one the frequency; the phase is the
                integral of the frequency (midpoint rule), so the waves never jump
motion_curve    smooth closed or open path through points, for parameters that move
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


def _rgb(np, color):
    from ..color import to_color
    return np.asarray(to_color((color,)).rgba[:3], float) / 255


# ---------------------------------------------------------------------------- soft marks on a grid
class _Plate:
    """Collects light or ink: millions of tiny marks, sorted by softness into layers that are blurred once."""

    def __init__(self, np, width, height, sigmas):
        self.np, self.w, self.h, self.sigmas = np, int(width), int(height), np.asarray(sigmas, float)
        self.layers = np.zeros((len(sigmas), self.h * self.w))
        self._waiting, self._count = [], 0

    def add(self, x, y, weight, sigma):
        """Marks are collected first: one large batch is far quicker than thousands of small ones."""
        self._waiting.append((x, y, weight, sigma))
        self._count += len(x)
        if self._count > 1_000_000:
            self._flush()

    def _flush(self):
        if not self._waiting:
            return
        np = self.np
        x, y, weight, sigma = (np.concatenate(part) for part in zip(*self._waiting))
        self._waiting, self._count = [], 0
        k = np.interp(sigma, self.sigmas, np.arange(len(self.sigmas)))
        k0 = np.minimum(k.astype(np.intp), len(self.sigmas) - 1)
        share = k - k0
        x0, y0 = np.floor(x - 0.5).astype(np.intp), np.floor(y - 0.5).astype(np.intp)
        fx, fy = x - 0.5 - x0, y - 0.5 - y0
        flat = self.layers.ravel()
        for dx, wx in ((0, 1 - fx), (1, fx)):
            for dy, wy in ((0, 1 - fy), (1, fy)):
                px, py = x0 + dx, y0 + dy
                ok = (px >= 0) & (px < self.w) & (py >= 0) & (py < self.h)
                place, w = py[ok] * self.w + px[ok], (weight * wx * wy)[ok]
                for layer, part in ((k0[ok], 1 - share[ok]), (np.minimum(k0[ok] + 1, len(self.sigmas) - 1), share[ok])):
                    flat += np.bincount(layer * self.w * self.h + place, w * part, flat.size)

    def total(self):
        self._flush()
        out = self.np.zeros((self.h, self.w))
        for layer, s in zip(self.layers, self.sigmas):
            if layer.any():
                out += _blur(self.np, layer.reshape(self.h, self.w), s)
        return out


def _blur(np, a, sigma):
    """Gaussian blur by Fourier transform, with a margin so that nothing wraps around."""
    if sigma < 0.05:
        return a
    m = min(int(3 * sigma) + 1, *a.shape)
    b = np.pad(a, m, mode="reflect" if min(a.shape) > m else "edge")
    fy, fx = np.fft.fftfreq(b.shape[0])[:, None], np.fft.rfftfreq(b.shape[1])[None, :]
    f = np.fft.rfft2(b) * np.exp(-2 * (math.pi * sigma) ** 2 * (fx * fx + fy * fy))
    return np.maximum(0, np.fft.irfft2(f, s=b.shape)[m:-m, m:-m])


def _cloud(np, gen, shape, sigma):
    """Soft noise with mean 0 and deviation 1."""
    a = gen.normal(size=shape)
    fy, fx = np.fft.fftfreq(shape[0])[:, None], np.fft.rfftfreq(shape[1])[None, :]
    a = np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (math.pi * sigma) ** 2 * (fx * fx + fy * fy)), s=shape)
    return (a - a.mean()) / (a.std() + 1e-12)


# ---------------------------------------------------------------------------- photogram
@tool("3D")
def surface_lines(f, u=(0, math.tau), v=(0, math.tau), lines=(24, 12), detail=90):
    """Liniengitter einer 3D-Fläche f(u, v) → (x, y, z), als Liste von Punktlisten.

    Für Photogram().expose() oder polyline3d(). lines: Anzahl der Linien in u- und v-Richtung.
    """
    detail = int(detail)
    if detail < 2 or min(lines) < 0:
        raise ValueError("surface_lines(): detail muss mindestens 2 sein")

    def at(span, t):
        return span[0] + (span[1] - span[0]) * t
    out = [[tuple(f(at(u, i / lines[0]), at(v, k / detail))) for k in range(detail + 1)] for i in range(int(lines[0]))]
    out += [[tuple(f(at(u, k / detail), at(v, i / max(1, lines[1] - 1)))) for k in range(detail + 1)]
            for i in range(int(lines[1]))]
    return out


@tool("Farbe & Material", needs_rng=True)
class Photogram:
    """Fotogramm: 3D-Linien belichten Fotopapier, mit Tiefenschärfe, Lichthof, Korn und Staub (braucht numpy).

    f = Photogram(800, 800); f.expose(surface_lines(form), 400, 400, 150, rotate=(0.5, 0.3, 0))
    image(f.image("#1d1024", "#f6ecc9"), 0, 0, width, height)
    aperture: Unschärfe je Einheit Abstand von der Schärfe-Ebene focus (0 = alles scharf).
    Mehrere expose() ergeben eine Mehrfachbelichtung. halation: Lichthof, grain: Korn, dust: Staub und Kratzer.
    """

    def __init__(self, width, height, focus=0.0, aperture=0.05, halation=0.35, grain=0.5, dust=0.5, rng=None):
        self._np = np = _numpy("Photogram")
        if min(width, height) < 8:
            raise ValueError("Photogram(): Das Papier braucht mindestens 8 × 8 Punkte")
        self.width, self.height = int(width), int(height)
        self.focus, self.aperture = float(focus), float(aperture)
        self.halation, self.grain, self.dust = float(halation), float(grain), float(dust)
        self._gen = np.random.default_rng((rng or _random.Random(1)).getrandbits(64))
        self._plate = _Plate(np, width, height, (0.45, 0.8, 1.4, 2.4, 4, 7, 12, 20))

    def expose(self, lines, x=0.0, y=0.0, scale=1.0, rotate=(0, 0, 0), lift=0.0, light=1.0, perspective=0.0008):
        """Belichtet 3D-Linien an der Stelle (x, y). rotate: Drehung um x, y, z im Bogenmaß.

        lift: Abstand vom Papier (verschiebt die Schärfe), light: Helligkeit, perspective: 0 = keine.
        """
        np = self._np
        ax, ay, az = rotate
        cx, sx, cy, sy, cz, sz = (math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az))
        turn = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) \
            @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
        for line in lines:
            p = np.asarray(line, float)
            if len(p) < 2:
                continue
            if p.shape[1] == 2:
                p = np.column_stack([p, np.zeros(len(p))])
            p = p @ turn.T * scale
            z = p[:, 2] + lift
            near = np.maximum(0.05, 1 - z * perspective)
            flat = np.column_stack([p[:, 0] / near + x, p[:, 1] / near + y, z])
            # equal steps on the paper: every stretch of line gives the same amount of light
            way = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(flat[:, :2], axis=0).T))])
            if way[-1] <= 0:
                continue
            n = min(200_000, max(2, int(way[-1] * 1.5)))
            s = (np.arange(n) + self._gen.random(n)) / n * way[-1]
            q = [np.interp(s, way, flat[:, k]) for k in range(3)]
            blur = 0.55 + np.abs(q[2] - self.focus) * self.aperture
            self._plate.add(q[0], q[1], np.full(n, light * way[-1] / n), blur)
        return self

    def image(self, dark="#1d1024", light="#f6ecc9", exposure=1.6):
        """Entwickelt das Bild → RGB-Feld für image()."""
        np, gen = self._np, _same(self._gen)
        e = self._plate.total() * exposure
        if self.halation:                                    # bright light scatters inside the film
            e = e + self.halation * (0.5 * _blur(np, e, 5) + 0.6 * _blur(np, e, 22))
        shape = e.shape
        e = e * np.exp(0.12 * _cloud(np, gen, shape, 60) + 0.05 * _cloud(np, gen, shape, 3)) \
            + 0.02 * np.exp(0.6 * _cloud(np, gen, shape, 90))
        density = 1 - np.exp(-e)
        if self.grain:
            density = density + self.grain * _cloud(np, gen, shape, 0.6) * (0.018 + 0.09 * np.sqrt(density) * (1 - density))
        if self.dust:
            specks = _Plate(np, self.width, self.height, (0.5, 1.2))
            n = int(self.dust * self.width * self.height / 9000)
            specks.add(gen.random(n) * self.width, gen.random(n) * self.height, gen.random(n) ** 3 * 3, gen.random(n))
            for _ in range(int(self.dust * 5)):              # hairs and scratches
                m = 160
                w = gen.random() * math.tau + np.cumsum(gen.normal(0, 0.07, m))
                specks.add(gen.random() * self.width + np.cumsum(np.cos(w)) * 0.5,
                           gen.random() * self.height + np.cumsum(np.sin(w)) * 0.5, np.full(m, 0.14), np.full(m, 0.5))
            density = density + specks.total() * 0.5
        yy, xx = np.ogrid[-1:1:shape[0] * 1j, -1:1:shape[1] * 1j]
        base = _rgb(np, dark) * (1 - 0.35 * ((xx * xx + yy * yy) / 2)[..., None])      # darker corners
        d = np.clip(density, 0, 1)[..., None]
        return base * (1 - d) + _rgb(np, light) * d


def _same(gen):
    """Copy of a random generator, so that developing twice gives the same picture."""
    import copy
    return copy.deepcopy(gen)


# ---------------------------------------------------------------------------- ink
@tool("Farbe & Material", needs_rng=True)
class InkPaper:
    """Tusche auf Papier: Striche aus tausenden kleinen Tupfen, mit Druckkurve und mehreren Durchgängen (braucht numpy).

    p = InkPaper(800, 800); p.line([(100, 100), (100, 700)], 3, passes=4); image(p.image("#d8c08a", "#2b1a10"), 0, 0)
    pool: Tinte sammelt sich an Anfang, Ende und Ecken, dry: in der Mitte trocknet der Strich aus und setzt ab,
    jitter: Zittern quer zum Strich, texture: Rauheit des Papiers.
    """

    def __init__(self, width, height, pool=0.8, dry=0.4, jitter=0.4, texture=0.6, rng=None):
        self._np = np = _numpy("InkPaper")
        if min(width, height) < 8:
            raise ValueError("InkPaper(): Das Papier braucht mindestens 8 × 8 Punkte")
        self.width, self.height = int(width), int(height)
        self.pool, self.dry, self.jitter, self.texture = float(pool), float(dry), float(jitter), float(texture)
        self._gen = gen = np.random.default_rng((rng or _random.Random(1)).getrandbits(64))
        shape = (self.height, self.width)
        self._tooth = 0.6 * _cloud(np, gen, shape, 1.1) + 0.4 * _cloud(np, gen, shape, 14)       # paper fibres
        self._plate = _Plate(np, width, height, (0.4, 0.8, 1.5, 3))

    def line(self, points, width=2.5, passes=3, ink=1.0):
        """Zieht einen Strich durch die Punkte; passes: Durchgänge, jeder ein wenig anders."""
        np, gen = self._np, self._gen
        p = np.asarray(points, float)
        way = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
        long = way[-1]
        if len(p) < 2 or long <= 0:
            return self
        for _ in range(max(1, int(passes))):
            n = max(8, int(long * 2.5 * max(1, width / 2)))
            s = np.clip(np.sort(gen.random(n)) * long + gen.normal(0, 0.6, n), 0, long)
            end = np.minimum(s, long - s)
            corner = np.min(np.abs(s[:, None] - way[None, 1:-1]), axis=1) if len(p) > 2 else np.full(n, 1e9)
            wet = np.exp(-end / (3 + width * 2)) + 0.7 * np.exp(-corner / (2 + width * 1.5))
            wave = np.interp(s, np.linspace(0, long, max(3, int(long / 25))), gen.normal(size=max(3, int(long / 25))))
            press = np.clip(1 + 0.25 * wave - 0.35 * self.dry * np.sin(math.pi * s / long), 0.15, 2) + self.pool * wet
            a, b = np.interp(s, way, p[:, 0]), np.interp(s, way, p[:, 1])
            k = np.clip(np.searchsorted(way, s, side="right") - 1, 0, len(p) - 2)
            dx, dy = p[k + 1, 0] - p[k, 0], p[k + 1, 1] - p[k, 1]
            far = np.hypot(dx, dy) + 1e-9
            drift = np.interp(s, np.linspace(0, long, max(3, int(long / 60))),
                              gen.normal(0, self.jitter, max(3, int(long / 60))))
            side = (gen.random(n) - 0.5) * width * np.sqrt(press) + drift + gen.normal(0, 0.15 + self.jitter * 0.3, n)
            x, y = a - dy / far * side, b + dx / far * side
            ix, iy = np.clip(x.astype(np.intp), 0, self.width - 1), np.clip(y.astype(np.intp), 0, self.height - 1)
            # a dry pen only touches the high fibres
            touch = np.clip(1.1 + self.texture * self._tooth[iy, ix] - self.dry * (1.4 - press), 0, 1.6)
            weight = ink * press * touch * gen.random(n) ** 0.7 * 2 * long * width / n * 0.5
            self._plate.add(x, y, weight, 0.4 + 0.5 * gen.random(n) + 0.5 * wet)
        return self

    def image(self, paper="#d9c48f", ink="#2b1a10"):
        """Fertiges Blatt → RGB-Feld für image()."""
        np, gen = self._np, _same(self._gen)
        cover = 1 - np.exp(-self._plate.total() * 0.9)
        shape = cover.shape
        shade = 1 + self.texture * (0.022 * self._tooth + 0.03 * _cloud(np, gen, shape, 70) + 0.012 * gen.normal(size=shape))
        yy, xx = np.ogrid[-1:1:shape[0] * 1j, -1:1:shape[1] * 1j]
        shade = shade * (1 - 0.13 * ((xx * xx + yy * yy) / 2) ** 1.5)
        base = _rgb(np, paper) * shade[..., None]
        c = np.clip(cover, 0, 1)[..., None]
        return np.clip(base * (1 - c) + _rgb(np, ink) * c, 0, 1)


# ---------------------------------------------------------------------------- waves
def _reader(source, name):
    """Function, number, 2-D field or picture → function of x, y in 0 … 1."""
    if callable(source):
        return source
    if isinstance(source, (int, float)):
        return lambda x, y: source
    if hasattr(source, "brightness") and hasattr(source, "width"):
        w, h = source.width, source.height
        return lambda x, y: source.brightness(min(w - 1, int(x * w)), min(h - 1, int(y * h)))
    if hasattr(source, "tolist"):
        source = source.tolist()
    try:
        rows, cols = len(source), len(source[0])
        float(source[0][0])
    except (TypeError, IndexError, ValueError):
        raise ValueError(f"wave_lines(): {name} ist eine Zahl, eine Funktion (x, y), ein Feld oder ein Bild") from None

    def read(x, y):
        fx, fy = min(max(x, 0), 1) * (cols - 1), min(max(y, 0), 1) * (rows - 1)
        i, j = min(int(fx), cols - 2) if cols > 1 else 0, min(int(fy), rows - 2) if rows > 1 else 0
        a, b = fx - i, fy - j
        i1, j1 = min(i + 1, cols - 1), min(j + 1, rows - 1)
        return ((source[j][i] * (1 - a) + source[j][i1] * a) * (1 - b)
                + (source[j1][i] * (1 - a) + source[j1][i1] * a) * b)
    return read


@tool("Muster")
def wave_lines(amplitude, frequency, w=800, h=800, lines=40, waves=(4, 60), size=1.0, phase=0.0, step=1.5):
    """Wellenlinien, die zwei Bilder zeigen: eines steuert die Höhe der Wellen, das andere ihre Dichte → [[(x, y), …]].

    amplitude, frequency: Funktion (x, y) mit x, y = 0 … 1, 2D-Feld, Bild aus load_image() oder Zahl; Werte 0 … 1.
    waves: Wellen über die ganze Breite bei Wert 0 und 1. size: Höhe im Verhältnis zum Zeilenabstand.
    phase verschiebt alle Wellen (0 … 1 = eine Welle, nahtlos animierbar).
    """
    amp, freq = _reader(amplitude, "amplitude"), _reader(frequency, "frequency")
    lines, n = int(lines), int(w / step) + 1
    if lines < 1 or w <= 0 or h <= 0 or step <= 0:
        raise ValueError("wave_lines(): w, h, step und lines müssen größer als 0 sein")
    gap, lo, hi = h / lines, *map(float, waves)
    out = []
    for r in range(lines):
        y, turns, row = (r + 0.5) / lines, phase, []
        for i in range(n + 1):
            x = i / n
            row.append((x * w, y * h - gap / 2 * size * amp(x, y) * math.sin(math.tau * turns)))
            # midpoint rule: the phase is the area under the frequency curve
            turns += (lo + (hi - lo) * freq(min(1.0, x + 0.5 / n), y)) / n
        out.append(row)
    return out


# ---------------------------------------------------------------------------- motion
@tool("Animation")
def motion_curve(points, t, closed=True):
    """Weiche Bewegung durch Stützpunkte: Wert zur Zeit t (0 … 1), z. B. für Farben, Kamera oder Fraktal-Parameter.

    points: Zahlen oder Tupel. closed=True läuft im Kreis (nahtlose Schleife), sonst vom ersten zum letzten Punkt.
    c = motion_curve([(-0.8, 0.16), (-0.7, 0.27), (-0.75, 0.05)], t); feld = julia(400, 400, c)
    """
    p = list(points)
    if not p:
        raise ValueError("motion_curve(): braucht mindestens einen Punkt")
    single = isinstance(p[0], (int, float))
    p = [(v,) if single else tuple(v) for v in p]
    n = len(p)
    if n == 1:
        return p[0][0] if single else p[0]
    if closed:
        s = (t % 1.0) * n
    else:
        s = min(max(t, 0.0), 1.0) * (n - 1)
    k = int(s) if closed else min(int(s), n - 2)
    u = s - k

    def at(i):
        return p[i % n] if closed else p[min(max(i, 0), n - 1)]
    a, b, c, d = at(k - 1), at(k), at(k + 1), at(k + 2)
    out = tuple(0.5 * (2 * q + (r - o) * u + (2 * o - 5 * q + 4 * r - e) * u * u + (3 * q - o - 3 * r + e) * u ** 3)
                for o, q, r, e in zip(a, b, c, d))
    return out[0] if single else out
