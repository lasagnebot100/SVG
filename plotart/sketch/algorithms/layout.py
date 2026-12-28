"""Filling areas and surfaces: rectangles on a grid, worms, evenly spread points on a body.

rect_tiling()     gap-free tiling with rectangles of different sizes (pure Python)
grid_worms()      paths that never touch and fill a grid (pure Python)
surface_points()  points on an implicit surface push each other apart until they are evenly spread; the idea
                  (repulsion, then a Newton step back to the surface) follows Ane Johanson's ts-surface-elements,
                  https://github.com/a-johanson/ts-surface-elements (needs numpy)
"""
from __future__ import annotations

import math
import random as _random

from ..tools import tool
from .organic import _numpy, _pairs3, isosurface


@tool("Muster", needs_rng=True)
def rect_tiling(cols, rows, max_area=9, max_ratio=2.0, rng=None):
    """Lückenloses Parkett aus zufälligen Rechtecken auf einem Raster → Liste von (spalte, zeile, breite, höhe).

    max_area: größte Fläche in Feldern, max_ratio: längstes Seitenverhältnis (1 = nur Quadrate).
    """
    rng = rng or _random.Random(1)
    cols, rows = int(cols), int(rows)
    if min(cols, rows) < 1 or max_area < 1 or max_ratio < 1:
        raise ValueError("rect_tiling(): cols, rows, max_area und max_ratio müssen mindestens 1 sein")
    top = min(int(max_area), max(cols, rows))
    sizes = [(w, h) for w in range(1, min(cols, top) + 1) for h in range(1, min(rows, top) + 1)
             if w * h <= max_area and max(w, h) <= max_ratio * min(w, h)]
    free = [[True] * cols for _ in range(rows)]
    cells = [(x, y) for x in range(cols) for y in range(rows)]
    rng.shuffle(cells)
    out = []
    for x, y in cells:
        if not free[y][x]:
            continue
        # every size gets a random rank, large ones more often a high one
        for w, h in sorted(sizes, key=lambda s: rng.random() ** (1 / (s[0] * s[1])), reverse=True):
            spots = [(a, b) for a in range(max(0, x - w + 1), min(x, cols - w) + 1)
                     for b in range(max(0, y - h + 1), min(y, rows - h) + 1)]
            rng.shuffle(spots)
            spot = next(((a, b) for a, b in spots if all(all(free[r][a:a + w]) for r in range(b, b + h))), None)
            if spot:
                a, b = spot
                for r in range(b, b + h):
                    free[r][a:a + w] = [False] * w
                out.append((a, b, w, h))
                break
    return out


@tool("Muster", needs_rng=True)
def grid_worms(cols, rows, length=20, style="zufall", rng=None):
    """Würmer, die ein Raster füllen, ohne einander zu berühren → Liste von Wegen [(spalte, zeile), …].

    style: "zufall" (irrt umher), "gerade" (biegt nur ab, wenn es sein muss), "schnecke" (rollt sich ein).
    length: höchste Zahl der Felder je Wurm; manche Würmer bleiben kürzer oder sind nur ein Punkt.
    """
    rng = rng or _random.Random(1)
    cols, rows, length = int(cols), int(rows), int(length)
    if min(cols, rows, length) < 1:
        raise ValueError("grid_worms(): cols, rows und length müssen mindestens 1 sein")
    if style not in ("zufall", "gerade", "schnecke"):
        raise ValueError('grid_worms(): style ist "zufall", "gerade" oder "schnecke"')
    free = {(x, y) for x in range(cols) for y in range(rows)}
    starts = sorted(free)
    rng.shuffle(starts)
    moves, out = ((1, 0), (0, 1), (-1, 0), (0, -1)), []
    for spot in starts:
        if spot not in free:
            continue
        free.discard(spot)
        way, d, hand = [spot], rng.randrange(4), rng.choice((1, -1))
        run, since = 1, 0                                    # snail: arms of length 1, 1, 2, 2, 3, 3 …
        while len(way) < length:
            x, y = way[-1]
            turns = [k for k in range(4) if (x + moves[k][0], y + moves[k][1]) in free]
            if not turns:
                break
            if style == "zufall":
                d = rng.choice(turns)
            elif style == "gerade":
                d = d if d in turns else rng.choice(turns)
            else:
                if since >= (run + 1) // 2:
                    d, run, since = (d + hand) % 4, run + 1, 0
                if d not in turns:
                    break
                since += 1
            way.append((x + moves[d][0], y + moves[d][1]))
            free.discard(way[-1])
        out.append(way)
    return out


@tool("3D", needs_rng=True)
def surface_points(f, n=800, size=400, steps=40, detail=36, rng=None):
    """Verteilt n Punkte gleichmäßig auf einem Körper → Liste von (x, y, z, nx, ny, nz) mit Flächennormale (braucht numpy).

    f(x, y, z) wie bei isosurface(): größer als 0 ist innen. size: Würfel, in dem der Körper liegt.
    Die Punkte stoßen einander ab und werden nach jedem Schritt zurück auf die Oberfläche gezogen.
    """
    np = _numpy("surface_points")
    n = int(n)
    if n < 1:
        return []
    verts, faces = isosurface(f, size, detail)
    if not faces:
        raise ValueError("surface_points(): In diesem Würfel liegt keine Oberfläche")
    v, q = np.asarray(verts), np.asarray(faces)
    tri = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    a, b, c = v[tri[:, 0]], v[tri[:, 1]], v[tri[:, 2]]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    gen = np.random.default_rng((rng or _random.Random(1)).getrandbits(64))
    k = gen.choice(len(tri), n, p=area / area.sum())         # start: random points, evenly likely everywhere
    s, t = np.sqrt(gen.random((n, 1))), gen.random((n, 1))
    p = a[k] * (1 - s) + b[k] * s * (1 - t) + c[k] * s * t
    span = max(size) if hasattr(size, "__iter__") else size
    e = float(span) * 1e-4

    def value(m):
        return np.broadcast_to(np.asarray(f(m[:, 0], m[:, 1], m[:, 2]), float), len(m))

    def slope(m):
        out = np.empty_like(m)
        for axis in range(3):
            d = np.zeros(3)
            d[axis] = e
            out[:, axis] = (value(m + d) - value(m - d)) / (2 * e)
        return out

    def settle(m, times):
        for _ in range(times):
            g = slope(m)
            step = g * (value(m) / ((g * g).sum(axis=1) + 1e-12))[:, None]
            far = np.linalg.norm(step, axis=1) + 1e-12
            m = m - step * np.minimum(1, span / detail / far)[:, None]
        return m

    p = settle(p, 3)
    reach = 1.7 * math.sqrt(area.sum() / n)
    for i in range(int(steps)):
        g = slope(p)
        g /= np.linalg.norm(g, axis=1)[:, None] + 1e-12
        one, two, w, d = _pairs3(np, p, reach)
        push = w * ((1 - d / reach) ** 2 / (d + 1e-9))[:, None]
        move = np.empty_like(p)
        for axis in range(3):
            move[:, axis] = np.bincount(two, push[:, axis], n) - np.bincount(one, push[:, axis], n)
        move -= g * (move * g).sum(axis=1)[:, None]          # only along the surface
        move *= reach * 0.5 * (1 - 0.6 * i / steps)
        far = np.linalg.norm(move, axis=1) + 1e-12
        p = settle(p + move * np.minimum(1, reach * 0.25 / far)[:, None], 1)
    p = settle(p, 2)
    g = slope(p)
    normal = -g / (np.linalg.norm(g, axis=1)[:, None] + 1e-12)
    return [tuple(r) for r in np.concatenate([p, normal], axis=1).tolist()]
