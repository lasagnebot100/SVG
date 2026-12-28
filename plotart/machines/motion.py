"""Speed planning: how fast can a polyline be drawn with limited acceleration?

plan() gives the speed at every corner (slower in sharp bends) and the exact time. The same plan
drives the EBB board, which knows no acceleration of its own, in slices of constant speed.
"""
from __future__ import annotations

import math
from bisect import bisect_right

JUNCTION = 0.05          # mm; how far a corner may be "cut" in theory – GRBL's junction deviation idea


def clean(points) -> list[tuple[float, float]]:
    """Points without repetitions."""
    out: list[tuple[float, float]] = []
    for x, y in points:
        if not out or math.dist(out[-1], (x, y)) > 1e-6:
            out.append((float(x), float(y)))
    return out


def corner_speed(a, b, c, v_max: float, accel: float) -> float:
    """Highest speed through corner b, from the bend between a→b and b→c."""
    l1, l2 = math.dist(a, b), math.dist(b, c)
    cos = -((b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1])) / (l1 * l2)
    if cos > 0.999999:                       # turns back on itself
        return 0.0
    s = math.sqrt(max(0.0, 0.5 * (1 - cos)))  # 1 = straight on
    if s > 0.999999:
        return v_max
    return min(v_max, math.sqrt(accel * JUNCTION * s / (1 - s)))


class Plan:
    """A path with its speed profile. at(t) → (x, y, speed)."""

    def __init__(self, points, v_max: float, accel: float, v0: float = 0.0, v1: float = 0.0):
        self.points = clean(points)
        self.accel = accel
        pts, n = self.points, len(self.points)
        self.lengths = [math.dist(pts[i], pts[i + 1]) for i in range(n - 1)]
        self.length = sum(self.lengths)
        v = [v_max] * n
        if n:
            v[0], v[-1] = min(v0, v_max), min(v1, v_max)
        for i in range(1, n - 1):
            v[i] = corner_speed(pts[i - 1], pts[i], pts[i + 1], v_max, accel)
        for i in range(1, n):                              # what can be reached …
            v[i] = min(v[i], math.sqrt(v[i - 1] ** 2 + 2 * accel * self.lengths[i - 1]))
        for i in range(n - 2, -1, -1):                     # … and braked away in time
            v[i] = min(v[i], math.sqrt(v[i + 1] ** 2 + 2 * accel * self.lengths[i]))
        self.speeds = v
        # phases: (start time, start distance on the path, speed, acceleration, segment)
        self.phases: list[tuple[float, float, float, float, int]] = []
        self.starts = []                                   # distance at the start of each segment
        t = s = 0.0
        for i, d in enumerate(self.lengths):
            self.starts.append(s)
            a, b = v[i], v[i + 1]
            top = min(v_max, math.sqrt((2 * accel * d + a * a + b * b) / 2))
            top = max(top, a, b)
            d1, d3 = (top * top - a * a) / (2 * accel), (top * top - b * b) / (2 * accel)
            d2 = max(0.0, d - d1 - d3)
            pos = s
            for dist, speed, acc, dt in ((d1, a, accel, (top - a) / accel), (d2, top, 0.0, d2 / top if top else 0.0),
                                         (d3, top, -accel, (top - b) / accel)):
                if dt > 0:
                    self.phases.append((t, pos, speed, acc, i))
                    t += dt
                pos += dist
            s += d
        self.seconds = t
        self._times = [p[0] for p in self.phases]

    def distance(self, t: float) -> tuple[float, float, int]:
        """(distance on the path, speed, segment) at time t."""
        if not self.phases or t <= 0:
            return 0.0, self.speeds[0] if self.speeds else 0.0, 0
        if t >= self.seconds:
            return self.length, self.speeds[-1], len(self.lengths) - 1
        t0, s0, v, a, seg = self.phases[bisect_right(self._times, t) - 1]
        dt = t - t0
        return s0 + v * dt + 0.5 * a * dt * dt, v + a * dt, seg

    def at(self, t: float) -> tuple[float, float, float]:
        s, v, seg = self.distance(t)
        if not self.lengths:
            x, y = self.points[0]
            return x, y, 0.0
        k = min(1.0, max(0.0, (s - self.starts[seg]) / self.lengths[seg]))
        (ax, ay), (bx, by) = self.points[seg], self.points[seg + 1]
        return ax + (bx - ax) * k, ay + (by - ay) * k, v

    def split(self, t: float):
        """(points already done, points to come) at time t – both contain the current position."""
        s, _v, seg = self.distance(t)
        x, y, _ = self.at(t)
        return clean(self.points[:seg + 1] + [(x, y)]), clean([(x, y)] + self.points[seg + 1:])

    def slices(self, dt: float, least: float = 0.0):
        """Times that cut the path into pieces of almost constant speed, at most dt long.

        Pieces shorter than `least` are joined (a board can only take so many commands per second).
        """
        last = 0.0
        for a, b in zip(self._times, self._times[1:] + [self.seconds]):
            n = max(1, math.ceil((b - a) / dt))
            for k in range(1, n + 1):
                t = a + (b - a) * k / n
                if t - last >= least:
                    yield t
                    last = t
        if last < self.seconds:
            yield self.seconds


def seconds_for(points, v_max: float, accel: float) -> float:
    return Plan(points, v_max, accel).seconds


def brake(points, v0: float, accel: float):
    """Come to a stop along the path: (points up to standstill, remaining points)."""
    need = v0 * v0 / (2 * accel)
    pts = clean(points)
    done = [pts[0]]
    for i in range(1, len(pts)):
        d = math.dist(pts[i - 1], pts[i])
        if d >= need:
            k = need / d
            p = (pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * k, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * k)
            return clean(done + [p]), clean([p] + pts[i:])
        need -= d
        done.append(pts[i])
    return done, [pts[-1]]
