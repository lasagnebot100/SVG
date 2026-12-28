"""STL files for 3D printing: the 3D shapes of a sketch, or a flat picture as a relief.

STL has no unit, slicers read millimetres. The model stands on the print bed (z = 0), up is up.
"""
from __future__ import annotations

import io
import math
import struct
from collections import Counter

from .core import Sketch


class STLError(ValueError):
    pass


def _cross2(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def triangulate(points) -> list[tuple[int, int, int]]:
    """Polygon in space → triangles (indices). Hollow polygons are cut ear by ear."""
    n = len(points)
    if n == 3:
        return [(0, 1, 2)]
    normal = [0.0, 0.0, 0.0]
    for i in range(n):
        a, b = points[i], points[(i + 1) % n]
        for k in range(3):
            normal[k] += (a[(k + 1) % 3] - b[(k + 1) % 3]) * (a[(k + 2) % 3] + b[(k + 2) % 3])
    k = max(range(3), key=lambda i: abs(normal[i]))              # look at it from its broad side
    flat = [(p[(k + 1) % 3], p[(k + 2) % 3]) for p in points]
    if normal[k] < 0:
        flat = [(y, x) for x, y in flat]
        # swapping the axes turns the orientation; the indices keep their order
    idx, out = list(range(n)), []
    while len(idx) > 3:
        for j in range(len(idx)):
            a, b, c = idx[j - 1], idx[j], idx[(j + 1) % len(idx)]
            if _cross2(flat[a], flat[b], flat[c]) <= 1e-12:
                continue
            if any(_cross2(flat[a], flat[b], flat[p]) >= 0 and _cross2(flat[b], flat[c], flat[p]) >= 0
                   and _cross2(flat[c], flat[a], flat[p]) >= 0 for p in idx if p not in (a, b, c)):
                continue
            out.append((a, b, c))
            idx.pop(j)
            break
        else:                                                    # degenerate rest: a simple fan is good enough
            out += [(idx[0], idx[j], idx[j + 1]) for j in range(1, len(idx) - 1)]
            return out
    return out + [tuple(idx)]


def _pack(triangles, name: str) -> bytes:
    head = ("plotart " + name).encode("ascii", "replace")[:80].ljust(80, b" ")
    buf = bytearray(head + struct.pack("<I", len(triangles)))
    for a, b, c in triangles:
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        buf += struct.pack("<12fH", nx / ln, ny / ln, nz / ln, *a, *b, *c, 0)
    return bytes(buf)


def open_edges(triangles) -> int:
    """Edges that do not belong to exactly two triangles in opposite directions; 0 = watertight."""
    count: Counter = Counter()
    for t in triangles:
        k = [tuple(round(c, 4) for c in p) for p in t]
        for i in range(3):
            a, b = k[i], k[(i + 1) % 3]
            if a != b:
                count[(a, b)] += 1
    return sum(1 for (a, b), n in count.items() if count.get((b, a), 0) != n)


def mesh_stl(sk: Sketch, size_mm: float = 80.0, name: str = "") -> tuple[bytes, dict]:
    """All 3D shapes of the sketch as binary STL; size_mm = longest side of the model."""
    if not 1 <= size_mm <= 2000:
        raise STLError("Die Größe muss zwischen 1 und 2000 mm liegen")
    solids = [m for m in sk.meshes3d if not m.get("line") and m.get("faces")]
    if not solids:
        raise STLError("Die Skizze enthält keine 3D-Formen (box, sphere, mesh …). Für ein flaches Bild gibt es das Relief")
    # sketch: x right, y down, z to the viewer → printer: x right, y away, z up
    parts = [([(x, -z, -y) for x, y, z in m["verts"]], m["faces"]) for m in solids]
    pts = [p for verts, _ in parts for p in verts]
    lo = [min(p[k] for p in pts) for k in range(3)]
    size = [max(p[k] for p in pts) - lo[k] for k in range(3)]
    if max(size) <= 0:
        raise STLError("Die 3D-Formen haben keine Ausdehnung")
    s = size_mm / max(size)
    triangles, leaks = [], 0
    for verts, faces in parts:
        verts = [tuple((p[k] - lo[k]) * s for k in range(3)) for p in verts]
        own = []
        for f in faces:
            corner = [verts[i] for i in f]
            if len(corner) >= 3:
                own += [tuple(corner[i] for i in t) for t in triangulate(corner)]
        volume = sum(a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
                     + a[2] * (b[0] * c[1] - b[1] * c[0]) for a, b, c in own)
        if volume < 0:                                           # faces must look outwards
            own = [(a, c, b) for a, b, c in own]
        leaks += open_edges(own) > 0
        triangles += own
    return _pack(triangles, name), {
        "triangles": len(triangles), "shapes": len(parts), "open": leaks,
        "size": [round(v * s, 2) for v in size],
        "warnings": [f"{leaks} von {len(parts)} Formen sind nicht geschlossen. Solche Flächen haben keine Dicke, "
                     "der Slicer kann sie nicht drucken oder muss sie reparieren."] if leaks else []}


def relief_stl(sk: Sketch, width_mm: float = 100.0, height_mm: float = 3.0, base_mm: float = 1.0,
               invert: bool = False, detail: int = 240, name: str = "") -> tuple[bytes, dict]:
    """The picture as a relief: bright = high. invert: dark = thick (lithophane, seen against the light).

    detail = number of steps along the longer side. Needs Pillow.
    """
    from .export import render_png
    if not (5 <= width_mm <= 2000 and 0 < height_mm <= 200 and 0.2 <= base_mm <= 100):
        raise STLError("Relief: Breite 5 bis 2000 mm, Höhe bis 200 mm und Boden 0,2 bis 100 mm")
    detail = int(detail)
    if not 8 <= detail <= 1000:
        raise STLError("Relief: Die Feinheit muss zwischen 8 und 1000 liegen")
    k = detail / max(sk.width, sk.height)
    try:
        from PIL import Image
    except ImportError:
        raise ImportError("Das Relief braucht Pillow: pip install Pillow") from None
    img = Image.open(io.BytesIO(render_png(sk, scale=k, engine="pillow"))).convert("RGBA")
    paper = Image.new("RGBA", img.size, "white")
    paper.alpha_composite(img)
    grey = paper.convert("L")
    nx, ny = max(2, grey.width), max(2, grey.height)
    grey = grey.resize((nx, ny))
    data = grey.tobytes()
    depth_mm = width_mm * sk.height / sk.width

    def top(i, j):
        v = data[j * nx + i] / 255
        return (i / (nx - 1) * width_mm, (1 - j / (ny - 1)) * depth_mm, base_mm + (1 - v if invert else v) * height_mm)

    grid = [[top(i, j) for i in range(nx)] for j in range(ny)]
    tri = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            a, b, c, d = grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]
            tri += [(a, c, b), (a, d, c)]
    rim = (grid[0][:-1] + [r[-1] for r in grid[:-1]] + grid[-1][:0:-1] + [r[0] for r in grid[:0:-1]])   # clockwise from above
    mid = (width_mm / 2, depth_mm / 2, 0.0)
    for p, q in zip(rim, rim[1:] + rim[:1]):
        p0, q0 = (p[0], p[1], 0.0), (q[0], q[1], 0.0)
        tri += [(p, q, q0), (p, q0, p0), (p0, q0, mid)]
    return _pack(tri, name), {"triangles": len(tri), "shapes": 1, "open": int(open_edges(tri) > 0), "warnings": [],
                              "size": [round(width_mm, 2), round(depth_mm, 2),
                                       round(max(p[2] for r in grid for p in r), 2)]}
