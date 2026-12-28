"""Things that look constructed: circuit boards and isometric blocks (pure Python).

circuit_board()  chips on a grid, joined by traces in eight directions that never touch (A* search per trace)
iso_point(), iso_box()  isometric projection of points and boxes
"""
from __future__ import annotations

import heapq
import math
import random as _random

from ..tools import tool

DIRS = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))


@tool("Muster", needs_rng=True)
def circuit_board(cols=70, rows=70, chips=5, traces=90, rng=None):
    """Leiterplatte auf einem Raster → dict mit "chips" [(x, y, b, h)], "traces" [[(x, y), …]] und "pads" [(x, y)].

    Die Bahnen laufen gerade oder diagonal und berühren einander nie. pads sind die Enden aller Bahnen.
    """
    rng = rng or _random.Random(1)
    cols, rows = int(cols), int(rows)
    if min(cols, rows) < 8 or chips < 0 or traces < 0:
        raise ValueError("circuit_board(): cols und rows mindestens 8, chips und traces nicht negativ")
    boxes, used, pins = [], set(), []
    for _ in range(int(chips) * 60):
        if len(boxes) >= chips:
            break
        w, h = rng.randint(3, max(4, cols // 6)), rng.randint(3, max(4, rows // 6))
        x, y = rng.randint(2, max(2, cols - w - 3)), rng.randint(2, max(2, rows - h - 3))
        if all(x > a + c + 5 or a > x + w + 5 or y > b + d + 5 or b > y + h + 5 for a, b, c, d in boxes):
            if x + w < cols - 1 and y + h < rows - 1:
                boxes.append((x, y, w, h))
    for x, y, w, h in boxes:
        used.update((a, b) for a in range(x, x + w + 1) for b in range(y, y + h + 1))
        sides = [[(a, y - 1) for a in range(x, x + w + 1)], [(a, y + h + 1) for a in range(x, x + w + 1)],
                 [(x - 1, b) for b in range(y, y + h + 1)], [(x + w + 1, b) for b in range(y, y + h + 1)]]
        pins += sides[:2] if w >= h else sides[2:]
    reserved = {p for side in pins for p in side}
    crossed, out = set(), []

    def route(start, goal):
        def far(p):
            dx, dy = abs(p[0] - goal[0]), abs(p[1] - goal[1])
            return max(dx, dy) + 0.4142 * min(dx, dy)

        heap, came, cost, tries = [(far(start), 0.0, start, -1)], {start: None}, {start: 0.0}, 0
        while heap and tries < 1200:
            _f, g, p, d = heapq.heappop(heap)
            if g > cost[p]:
                continue
            tries += 1
            if p == goal:
                way = [p]
                while came[way[-1]] is not None:
                    way.append(came[way[-1]])
                return way[::-1]
            for k, (dx, dy) in enumerate(DIRS):
                turn = 0 if d < 0 else min((k - d) % 8, (d - k) % 8)
                q = (p[0] + dx, p[1] + dy)
                if turn > 1 or not (0 <= q[0] < cols and 0 <= q[1] < rows) or q in used:
                    continue
                if q in reserved and q != goal:
                    continue
                if dx and dy and frozenset(((p[0] + dx, p[1]), (p[0], p[1] + dy))) in crossed:
                    continue                                  # two diagonals would cross between the nodes
                new = g + math.hypot(dx, dy) + 0.8 * turn
                if new < cost.get(q, 1e9):
                    cost[q], came[q] = new, p
                    heapq.heappush(heap, (new + far(q), new, q, k))
        return None

    jobs = []
    for _ in range(max(1, len(pins))):                       # buses: neighbouring pins run side by side
        if len(pins) < 2:
            break
        a, b = rng.sample(pins, 2)
        n = min(len(a), len(b))
        jobs += list(zip(a[:n], b[:n]))
    top = max(4, min(cols, rows) // 3)
    for k in range(int(traces) * 14):
        reach = max(4, round(top * (1 - 0.8 * k / (traces * 14))))      # long traces first, short ones fill the gaps
        a = rng.choice(rng.choice(pins)) if pins and k % 2 else (rng.randrange(cols), rng.randrange(rows))
        jobs.append((a, (a[0] + rng.randint(-reach, reach), a[1] + rng.randint(-reach, reach))))
    for a, b in jobs:
        if len(out) >= traces:
            break
        if a == b or a in used or b in used or not (0 <= b[0] < cols and 0 <= b[1] < rows) or math.dist(a, b) < 3:
            continue
        if any((e[0] + i, e[1] + j) in used for e in (a, b) if e not in reserved for i, j in DIRS):
            continue                                          # free pads need room for their ring
        way = route(a, b)
        if way:
            used.update(way)
            for e in (a, b):
                if e not in reserved:
                    used.update((e[0] + i, e[1] + j) for i, j in DIRS)
            crossed.update(frozenset(s) for s in zip(way, way[1:]) if s[0][0] != s[1][0] and s[0][1] != s[1][1])
            out.append(way)
    return {"chips": boxes, "traces": out, "pads": [p for way in out for p in (way[0], way[-1])]}


@tool("Mathe")
def iso_point(x, y, z=0.0, size=1.0):
    """Isometrische Projektion → (x, y) auf der Leinwand; x läuft nach rechts unten, y nach links unten, z nach oben."""
    return (x - y) * size * math.sqrt(3) / 2, ((x + y) / 2 - z) * size


@tool("Formen")
def iso_box(x, y, z, w, d, h, size=1.0):
    """Isometrischer Quader → drei Vierecke (oben, links, rechts) für polygon(). Von hinten nach vorne zeichnen (x + y)."""
    p = [iso_point(x + a * w, y + b * d, z + c * h, size) for c in (0, 1) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
    return [p[4], p[5], p[6], p[7]], [p[3], p[2], p[6], p[7]], [p[1], p[2], p[6], p[5]]
