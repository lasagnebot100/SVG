"""Paint-like materials: watercolour, paper marbling, domain-warped noise.

watercolor()   layered deformed polygons after Tyler Hobbs
               https://www.tylerxhobbs.com/words/a-guide-to-simulating-watercolor-paint-with-generative-art
Marbling       closed-form marbling after Aubrey Jaffer (drops, tines, vortices) – exact outlines, so pure vectors
               https://people.csail.mit.edu/jaffer/Marbling/Mathematics
domain_warp()  noise distorted by noise after Inigo Quilez, https://iquilezles.org/articles/warp

Pure Python; numpy speeds up domain_warp() when installed (same result with and without).
"""
from __future__ import annotations

import math
import random as _random

from ...noise import _GRAD2, Perlin
from ..tools import tool

CAT = "Farbe & Material"


# ---------------------------------------------------------------------------- watercolour
def _deform(pts, rough, steps, spread, rng):
    """Midpoint displacement: every edge gets a jittered midpoint; rough = one factor per edge."""
    for _ in range(steps):
        out, out_rough = [], []
        n = len(pts)
        for i in range(n):
            (ax, ay), (bx, by), v = pts[i], pts[(i + 1) % n], rough[i]
            s = math.hypot(bx - ax, by - ay) * v * spread
            f = min(0.8, max(0.2, rng.gauss(0.5, 0.12)))
            out.append((ax, ay))
            # capped at 2 sigma: rare outliers would show up as large pale shards
            jx, jy = (max(-2.0, min(2.0, rng.gauss(0, 1))) * s for _ in range(2))
            out.append((ax + (bx - ax) * f + jx, ay + (by - ay) * f + jy))
            # both halves inherit the character of the edge, slightly varied: soft edges stay soft, sharp stay sharp
            out_rough.append(v * rng.uniform(0.75, 1.15))
            out_rough.append(v * rng.uniform(0.75, 1.15))
        pts, rough = out, out_rough
    return pts, rough


@tool(CAT, needs_rng=True)
def watercolor(shape, layers=40, spread=0.35, detail=3, rng=None):
    """Aquarellfleck: viele leicht verschieden verformte Polygone → Liste von Punktlisten, fast durchsichtig zeichnen.

    fill(color("#1f5fbf").alpha(0.04)); for p in watercolor((400, 400, 150)): polygon(p)
    shape: (x, y, radius) oder eine Punktliste. spread: wie weit die Farbe verläuft (0 = gar nicht).
    detail: Feinheit der Ränder (0 … 6); jede Stufe verdoppelt die Punktzahl.
    """
    rng = rng or _random.Random(1)
    shape = list(shape)
    if len(shape) == 3 and all(isinstance(v, (int, float)) for v in shape):
        x, y, r = shape
        if r <= 0:
            raise ValueError("watercolor(): Der Radius muss größer als 0 sein")
        turn = rng.uniform(0, math.tau)
        shape = [(x + r * math.cos(turn + math.tau * i / 10), y + r * math.sin(turn + math.tau * i / 10))
                 for i in range(10)]
    pts = [(float(p[0]), float(p[1])) for p in shape]
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts.pop()
    if len(pts) < 3:
        raise ValueError("watercolor(): shape ist (x, y, radius) oder eine Liste von mindestens drei Punkten")
    detail = max(0, min(6, int(detail)))
    rough = [rng.uniform(0.15, 1.0) for _ in pts]
    base, rough = _deform(pts, rough, 2, spread, rng)
    out = []
    layers = max(1, int(layers))
    for k in range(layers):
        if k and k % max(1, layers // 3) == 0:
            base, rough = _deform(base, rough, 1, spread, rng)        # paint keeps running: later layers reach further
        out.append(_deform(base, rough, detail, spread, rng)[0])
    return out


# ---------------------------------------------------------------------------- marbling
@tool(CAT, needs_rng=True)
class Marbling:
    """Marmorpapier (Ebru, Suminagashi): Farbtropfen verdrängen einander, Kämme und Wirbel verziehen sie.

    m = Marbling(); m.drops(80, width, height, 40, farben); m.comb(90, 60, 80)
    for farbe, punkte in m.shapes: fill(farbe); polygon(punkte)      (in dieser Reihenfolge zeichnen)
    Winkel in Grad (0 = nach rechts, 90 = nach unten). detail: längster Abstand zweier Randpunkte.
    """

    def __init__(self, detail=5.0, rng=None):
        self.detail = float(detail)
        if self.detail <= 0:
            raise ValueError("Marbling(): detail muss größer als 0 sein")
        self.rng = rng or _random.Random(1)
        self._shapes: list = []                  # [colour, points], oldest first

    @property
    def shapes(self) -> list:
        """Alle Farbflächen als (farbe, punkte), die ältesten zuerst."""
        return [(c, list(p)) for c, p in self._shapes]

    def _apply(self, f):
        """Move every outline by f and insert points wherever it gets stretched beyond detail."""
        limit = self.detail ** 2

        def split(a, fa, b, fb, depth, out):
            if depth and (fa[0] - fb[0]) ** 2 + (fa[1] - fb[1]) ** 2 > limit:
                m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                fm = f(*m)
                split(a, fa, m, fm, depth - 1, out)
                out.append(fm)
                split(m, fm, b, fb, depth - 1, out)

        for shape in self._shapes:
            pts = shape[1]
            moved = [f(*p) for p in pts]
            out = []
            for i, (a, fa) in enumerate(zip(pts, moved)):
                j = (i + 1) % len(pts)
                out.append(fa)
                split(a, fa, pts[j], moved[j], 10, out)
            shape[1] = out
        return self

    def drop(self, x, y, r, color):
        """Ein Tropfen mit Radius r; alles Vorhandene weicht flächentreu nach außen."""
        x, y, r = float(x), float(y), float(r)
        if r <= 0:
            raise ValueError("Marbling.drop(): Der Radius muss größer als 0 sein")

        def push(px, py):
            dx, dy = px - x, py - y
            d2 = dx * dx + dy * dy
            if d2 < 1e-12:
                return (x + r, y)
            k = math.sqrt(1 + r * r / d2)
            return (x + dx * k, y + dy * k)

        self._apply(push)
        n = max(24, math.ceil(math.tau * r / self.detail))
        self._shapes.append([color, [(x + r * math.cos(math.tau * i / n), y + r * math.sin(math.tau * i / n))
                                     for i in range(n)]])
        return self

    def drops(self, n, w, h, r, colors):
        """n zufällige Tropfen auf der Fläche w × h; r ist ein Radius oder (kleinster, größter)."""
        lo, hi = r if isinstance(r, (tuple, list)) else (r * 0.5, r * 1.5)
        colors = list(colors)
        for _ in range(int(n)):
            self.drop(self.rng.uniform(0, w), self.rng.uniform(0, h), self.rng.uniform(lo, hi),
                      self.rng.choice(colors))
        return self

    def rings(self, x, y, r, n, colors):
        """Suminagashi: n Tropfen an derselben Stelle ergeben Ringe in wechselnden Farben."""
        colors = list(colors)
        for i in range(int(n)):
            self.drop(x, y, r, colors[i % len(colors)])
        return self

    def line(self, x, y, angle, strength, width=30.0):
        """Ein Strich mit dem Stift durch (x, y): strength = Verschiebung am Strich, width = Reichweite."""
        a, width = math.radians(angle), max(1e-6, float(width))
        ux, uy = math.cos(a), math.sin(a)

        def shift(px, py):
            s = strength * math.exp(-abs((py - y) * ux - (px - x) * uy) / width)
            return (px + ux * s, py + uy * s)
        return self._apply(shift)

    def comb(self, angle, spacing, strength, width=None, offset=0.0, alternate=False):
        """Ein Kamm mit Zinken im Abstand spacing. alternate=True zieht jede zweite Zinke in die Gegenrichtung."""
        spacing = float(spacing)
        if spacing <= 0:
            raise ValueError("Marbling.comb(): Der Abstand der Zinken muss größer als 0 sein")
        width = spacing / 4 if width is None else max(1e-6, float(width))
        a = math.radians(angle)
        ux, uy = math.cos(a), math.sin(a)
        # all (infinitely many) tines summed as a geometric series
        edge = math.exp(-spacing / width)
        norm = 1 + edge if alternate else 1 - edge

        def shift(px, py):
            v = (py * ux - px * uy - offset) / spacing
            k = math.floor(v)
            d = (v - k) * spacing
            near, far = math.exp(-d / width), math.exp((d - spacing) / width)
            if alternate:
                s = (near - far) * (-1 if k % 2 else 1)
            else:
                s = near + far
            s *= strength / norm
            return (px + ux * s, py + uy * s)
        return self._apply(shift)

    def swirl(self, x, y, radius, turns=0.5):
        """Wirbel um (x, y): in der Mitte turns Umdrehungen, nach außen hin abklingend."""
        radius = max(1e-6, float(radius))

        def turn(px, py):
            dx, dy = px - x, py - y
            a = math.tau * turns * math.exp(-math.hypot(dx, dy) / radius)
            c, s = math.cos(a), math.sin(a)
            return (x + dx * c - dy * s, y + dx * s + dy * c)
        return self._apply(turn)


# ---------------------------------------------------------------------------- domain warping
def _fbm_np(np, perlin, x, y, octaves):
    """Perlin.fbm2() for whole arrays – same numbers as the scalar version."""
    perm = np.asarray(perlin.p)
    gx, gy = np.asarray([g[0] for g in _GRAD2]), np.asarray([g[1] for g in _GRAD2])

    def noise(x, y):
        xf, yf = np.floor(x), np.floor(y)
        xi, yi = xf.astype(int) & 255, yf.astype(int) & 255
        x, y = x - xf, y - yf
        u, v = (t * t * t * (t * (t * 6 - 15) + 10) for t in (x, y))
        a, b = perm[xi] + yi, perm[xi + 1] + yi

        def corner(index, dx, dy):
            g = perm[index] & 15
            return gx[g] * dx + gy[g] * dy
        n0 = corner(a, x, y)
        n0 = n0 + u * (corner(b, x - 1, y) - n0)
        n1 = corner(a + 1, x, y - 1)
        n1 = n1 + u * (corner(b + 1, x - 1, y - 1) - n1)
        return (n0 + v * (n1 - n0)) * 1.41

    total, amp, norm = 0.0, 1.0, 0.0
    for i in range(octaves):
        total = total + amp * noise(x + i * 17.31, y - i * 9.73)
        norm += amp
        x, y, amp = x * 2.0, y * 2.0, amp * 0.5
    return total / norm


@tool(CAT, needs_rng=True)
def domain_warp(w=400, h=400, scale=3.0, strength=4.0, levels=2, octaves=4, t=0.0, seed=None, parts=False, rng=None):
    """Domain Warping: Noise verzerrt Noise → Feld (h × w, Werte 0 … 1) für colorize(): Marmor, Rauch, Stoff.

    scale: Noise-Zellen über die Breite. strength: Stärke der Verzerrung. levels: 0 (nur Noise) bis 3.
    t: Zeit; 0 … 1 ergibt eine nahtlose Schleife (dabei seed=seed angeben, sonst springt das Bild).
    parts=True → (feld, erste Verzerrung, letzte Verzerrung), um mehrere Farben zu mischen.
    """
    w, h, levels, octaves = int(w), int(h), int(levels), max(1, int(octaves))
    if w < 1 or h < 1:
        raise ValueError("domain_warp(): w und h müssen mindestens 1 sein")
    if not 0 <= levels <= 3:
        raise ValueError("domain_warp(): levels liegt zwischen 0 und 3")
    if seed is None:
        seed = (rng or _random.Random(1)).getrandbits(32)
    perlin = Perlin(int(seed))
    # time walks on a circle through the noise, so t = 1 meets t = 0
    dx, dy = 0.35 * math.cos(math.tau * t), 0.35 * math.sin(math.tau * t)
    step = float(scale) / w

    def warp(x, y, fbm, length):
        qx = qy = 0.0
        first = last = None
        for k in range(levels):
            ox, oy = 5.2 + 3.1 * k, 1.3 + 7.7 * k
            px, py = x + strength * qx, y + strength * qy
            qx, qy = fbm(px + ox + dx, py + oy + dy), fbm(px + oy - dy, py - ox + dx)
            last = length(qx, qy)
            first = last if first is None else first
        f = fbm(x + strength * qx, y + strength * qy)
        return (f, f if first is None else first, f if last is None else last)

    try:
        import numpy as np
    except ImportError:
        np = None
    if np is not None:
        x = np.broadcast_to((np.arange(w) + 0.5) * step, (h, w))
        y = np.broadcast_to(((np.arange(h) + 0.5) * step)[:, None], (h, w))
        f, a, b = warp(x, y, lambda u, v: _fbm_np(np, perlin, u, v, octaves), np.hypot)
        fields = (np.clip(0.5 + 0.9 * f, 0, 1), np.clip(1.4 * np.abs(a), 0, 1), np.clip(1.4 * np.abs(b), 0, 1))
    else:
        fields = ([], [], [])
        for j in range(h):
            row = [warp((i + 0.5) * step, (j + 0.5) * step, lambda u, v: perlin.fbm2(u, v, octaves), math.hypot)
                   for i in range(w)]
            fields[0].append([min(1.0, max(0.0, 0.5 + 0.9 * r[0])) for r in row])
            fields[1].append([min(1.0, 1.4 * abs(r[1])) for r in row])
            fields[2].append([min(1.0, 1.4 * abs(r[2])) for r in row])
    return fields if parts else fields[0]
