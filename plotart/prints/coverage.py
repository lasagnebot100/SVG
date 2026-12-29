"""Exact edges: the area of every pixel that a shape covers, computed analytically with numpy.

Every polygon edge adds the area to its right, a running sum along the rows then gives the coverage (the method font
renderers use). Lines keep their true width to a fraction of a pixel, also thinner than one pixel and at any angle.
Edges are arrays of x0, y0, x1, y1.
"""
from __future__ import annotations

import math

import numpy as np

CHUNK = 100_000                          # edges handled at once
EMPTY = np.zeros((0, 4))


def polygon_edges(polys) -> np.ndarray:
    parts = []
    for p in polys:
        if len(p) >= 3:
            a = np.asarray(p, np.float64)
            parts.append(np.hstack([a, np.roll(a, -1, 0)]))
    return np.concatenate(parts) if parts else EMPTY


def coverage(edges: np.ndarray, area, evenodd: bool = False) -> np.ndarray:
    """area: x0, y0, x1, y1 in whole pixels. Returns float32 rows × columns, 0–1."""
    w, h = area[2] - area[0], area[3] - area[1]
    total = np.zeros(h * (w + 2))
    e = edges[(np.maximum(edges[:, 1], edges[:, 3]) > area[1]) & (np.minimum(edges[:, 1], edges[:, 3]) < area[3])
              & (np.minimum(edges[:, 0], edges[:, 2]) < area[2])]
    for i in range(0, len(e), CHUNK):
        _add(total, e[i:i + CHUNK] - (area[0], area[1], area[0], area[1]), w, h)
    v = np.cumsum(total.reshape(h, w + 2), axis=1)[:, :w]
    if evenodd:
        v = np.abs(v - 2 * np.round(v / 2))
    else:
        v = np.minimum(np.abs(v), 1)
    v[v < 1e-7] = 0
    return v.astype(np.float32)


def _add(total, e, w, h):
    x0, y0, x1, y1 = e.T
    keep = y0 != y1
    x0, y0, x1, y1 = x0[keep], y0[keep], x1[keep], y1[keep]
    if not len(x0):
        return
    slope = (x1 - x0) / (y1 - y0)
    sign = np.where(y1 > y0, 1.0, -1.0)
    top, bottom = np.maximum(np.minimum(y0, y1), 0), np.minimum(np.maximum(y0, y1), h)
    if min(x0.min(), x1.min()) < 0 or max(x0.max(), x1.max()) > w:
        # cut at the left and right border; what lies further left counts as if it ran along the border
        with np.errstate(divide="ignore", invalid="ignore"):
            at0 = np.where(slope != 0, y0 - x0 / slope, np.where(x0 < 0, np.inf, -np.inf))
            atw = np.where(slope != 0, y0 + (w - x0) / slope, np.where(x0 > w, np.inf, -np.inf))
        c1, c2 = np.clip(np.minimum(at0, atw), top, bottom), np.clip(np.maximum(at0, atw), top, bottom)
        x0, y0, slope, sign = (np.concatenate([v, v, v]) for v in (x0, y0, slope, sign))
        top, bottom = np.concatenate([top, c1, c2]), np.concatenate([c1, c2, bottom])
    keep = bottom > top
    x0, y0, slope, sign, top, bottom = (v[keep] for v in (x0, y0, slope, sign, top, bottom))
    # one piece per row
    first = np.floor(top).astype(np.int64)
    n = np.maximum(np.ceil(bottom).astype(np.int64) - first, 1)
    idx = np.repeat(np.arange(len(n)), n)
    row = first[idx] + np.arange(len(idx)) - np.repeat(np.cumsum(n) - n, n)
    ya, yb = np.maximum(top[idx], row), np.minimum(bottom[idx], row + 1)
    k, ox, oy = slope[idx], x0[idx], y0[idx]
    xa, xb = np.clip(ox + (ya - oy) * k, 0, w), np.clip(ox + (yb - oy) * k, 0, w)
    dy = (yb - ya) * sign[idx]
    lo, hi = np.minimum(xa, xb), np.maximum(xa, xb)
    # and its share in every column it touches
    c0 = np.floor(lo).astype(np.int64)
    n = np.floor(hi).astype(np.int64) - c0 + 2
    if int(n.max()) == 2:                                  # the usual case: the piece stays within one column
        mean = 1 - ((lo + hi) / 2 - c0)
        base = row * (w + 2) + c0
        total += np.bincount(np.concatenate([base, base + 1]), np.concatenate([dy * mean, dy * (1 - mean)]), len(total))
        return
    idx = np.repeat(np.arange(len(n)), n)
    c = c0[idx] + np.arange(len(idx)) - np.repeat(np.cumsum(n) - n, n)
    lo, hi = lo[idx], hi[idx]
    span = np.maximum(hi - lo, 1e-12)

    def left_area(u):                                      # mean of max(u - x, 0) over the piece
        return np.where(u >= hi, u - (lo + hi) / 2, np.where(u <= lo, 0, (u - lo) ** 2 / (2 * span)))
    part = left_area(c + 1.0) - 2 * left_area(c + 0.0) + left_area(c - 1.0)
    total += np.bincount(row[idx] * (w + 2) + np.minimum(c, w + 1), dy[idx] * part, len(total))


def _fan(p, start, sweep, r):
    """Pieces of a disc around p from angle start, counted so that they fit to the quads of the line."""
    step = 2 * math.acos(1 - min(0.03, 0.04 / r))
    n = np.maximum(np.ceil(np.abs(sweep) / step).astype(np.int64), 1)
    idx = np.repeat(np.arange(len(n)), n)
    i = np.arange(len(idx)) - np.repeat(np.cumsum(n) - n, n)
    d = sweep[idx] / n[idx]
    a, b = start[idx] + i * d, start[idx] + (i + 1) * d
    q = p[idx]
    return np.column_stack([q[:, 0] + r * np.cos(a), q[:, 1] + r * np.sin(a), q[:, 0] + r * np.cos(b), q[:, 1] + r * np.sin(b)])


def stroke_edges(subs, width: float, cap: str = "round", join: str = "round", limit: float = 4.0) -> np.ndarray:
    """Outline of a line of the given width. subs: [(points, closed)], cap: round, square (flat end) or project."""
    r, out = width / 2, []
    for pts, closed in subs:
        p = np.asarray(pts, np.float64).reshape(-1, 2)
        if len(p) > 1:
            p = p[np.concatenate([[True], (np.abs(np.diff(p, axis=0)) > 1e-9).any(1)])]
        if closed and len(p) > 1 and np.abs(p[0] - p[-1]).max() <= 1e-9:
            p = p[:-1]
        if len(p) == 1:
            if cap == "round":
                out.append(_fan(p, np.zeros(1), np.full(1, -2 * math.pi), r))
            elif cap == "project":
                x, y = p[0]
                out.append(polygon_edges([[(x - r, y + r), (x + r, y + r), (x + r, y - r), (x - r, y - r)]]))
            continue
        if not len(p):
            continue
        closed = closed and len(p) > 2
        a, b = (p, np.roll(p, -1, 0)) if closed else (p[:-1], p[1:])
        d = b - a
        length = np.hypot(d[:, 0], d[:, 1])
        d = d / length[:, None]
        if cap == "project" and not closed:
            a, b = a.copy(), b.copy()
            a[0] -= d[0] * r
            b[-1] += d[-1] * r
        nr = np.column_stack([-d[:, 1], d[:, 0]]) * r
        c1, c2, c3, c4 = a + nr, b + nr, b - nr, a - nr
        out += [np.hstack([c1, c2]), np.hstack([c2, c3]), np.hstack([c3, c4]), np.hstack([c4, c1])]
        ang = np.arctan2(nr[:, 1], nr[:, 0])
        if cap == "round" and not closed and r > 0.2:
            ends = np.array([p[-1], p[0]])
            out.append(_fan(ends, np.array([ang[-1], ang[0] + math.pi]), np.full(2, -math.pi), r))
            for e1, e2 in ((p[-1] - nr[-1], p[-1] + nr[-1]), (p[0] + nr[0], p[0] - nr[0])):
                out.append(np.concatenate([e1, e2])[None])
        # joins between segment i and j
        i = np.arange(len(a)) if closed else np.arange(len(a) - 1)
        if not len(i):
            continue
        j = (i + 1) % len(a)
        q = b[i] if closed or cap != "project" else p[1:-1]
        turn = (ang[j] - ang[i] + math.pi) % (2 * math.pi) - math.pi
        side = np.where(turn < 0, 1.0, -1.0)[:, None]                       # the outer side of the bend
        e1, e2 = q + side * nr[i], q + side * nr[j]
        flip = side[:, 0] < 0
        s, t = np.where(flip[:, None], e2, e1), np.where(flip[:, None], e1, e2)
        out += [np.hstack([q, s]), np.hstack([t, q])]
        wide = np.abs(turn) * r > 0.3
        if join == "round" and wide.any():
            out.append(np.hstack([s, t])[~wide])
            start = np.where(flip, ang[j] + math.pi, ang[i])
            out.append(_fan(q[wide], start[wide], -np.abs(turn[wide]), r))
        elif join == "miter":
            cos = np.cos(turn)
            sharp = ((1 + cos) / 2 >= 1 / limit ** 2) & (np.abs(turn) > 1e-3)
            tip = q + side * (nr[i] + nr[j]) / np.maximum(1 + cos, 1e-9)[:, None]
            out += [np.hstack([s, t])[~sharp], np.hstack([s, tip])[sharp], np.hstack([tip, t])[sharp]]
        else:
            out.append(np.hstack([s, t]))
        # gentle bends: take the overlap on the inner side away again, otherwise it would show as small bumps
        soft = (np.abs(turn) < 0.6) & (np.minimum(length[i], length[j]) > r * np.abs(np.sin(turn)))
        f1, f2 = q - side * nr[i], q - side * nr[j]
        s, t = np.where(flip[:, None], f1, f2)[soft], np.where(flip[:, None], f2, f1)[soft]
        q = q[soft]
        out += [np.hstack([q, s]), np.hstack([s, t]), np.hstack([t, q])]
    return np.concatenate(out) if out else EMPTY
