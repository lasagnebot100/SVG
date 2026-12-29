"""trim(): schneidet alles Gezeichnete an einem Rand ab. Damit bleibt ein Plotter-Blatt auf dem Papier."""
from __future__ import annotations

from dataclasses import replace

from .flatten import _scale_of, flatten


def clip_ring(pts, box) -> list:
    """Closed polygon ∩ rectangle (Sutherland-Hodgman)."""
    x0, y0, x1, y1 = box
    for axis, limit, sign in ((0, x0, 1), (0, x1, -1), (1, y0, 1), (1, y1, -1)):
        out = []
        for a, b in zip(pts[-1:] + pts[:-1], pts):
            ina, inb = (a[axis] - limit) * sign >= 0, (b[axis] - limit) * sign >= 0
            if ina != inb:
                t = (limit - a[axis]) / (b[axis] - a[axis])
                cut = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]
                cut[axis] = limit
                out.append(tuple(cut))
            if inb:
                out.append(b)
        pts = out
        if not pts:
            break
    return pts


def clip_open(pts, box) -> list:
    """The parts of a polyline inside the rectangle."""
    from .algorithms.textile import clip_line
    x0, y0, x1, y1 = box
    moved = clip_line([(x - x0, y - y0) for x, y in pts], x1 - x0, y1 - y0)
    return [[(x + x0, y + y0) for x, y in line] for line in moved if len(line) >= 2]


def trim(sk, box) -> int:
    """Cut every shape of the sketch at the rectangle; pictures, texts and the background stay. Returns the number changed."""
    from .core import Item
    x0, y0, x1, y1 = box
    out, changed = [], 0
    for it in sk.items:
        subs = flatten(it, sk.width, sk.height) if it.kind in ("path", "rect", "ellipse") else None
        if not subs or all(x0 <= x <= x1 and y0 <= y <= y1 for pts, _ in subs for x, y in pts):
            out.append(it)
            continue
        changed += 1
        weight = it.style.weight * (_scale_of(it.matrix) if it.matrix else 1.0)

        def put(lines, closed, style):
            if lines:
                data = {"subpaths": [[("M", *p[0])] + [("L", *q) for q in p[1:]] for p in lines],
                        "closed": [closed] * len(lines), "evenodd": bool(it.data.get("evenodd"))}
                out.append(Item("path", data, style, None, it.layer, it.tag))
        if it.style.fill is not None:
            fill = it.style.fill.average() if hasattr(it.style.fill, "average") else it.style.fill
            put([r for r in (clip_ring(list(pts), box) for pts, _ in subs if len(pts) > 2) if len(r) > 2], True,
                replace(it.style, fill=fill, stroke=None))
        if it.style.stroke is not None:
            put([line for pts, closed in subs for line in clip_open(pts + pts[:1] if closed else pts, box)], False,
                replace(it.style, fill=None, weight=weight))
    sk.items = out
    return changed
