"""3D models from files: STL (binary and text), OBJ and OFF, for example from OpenSCAD, Blender or a 3D scanner."""
from __future__ import annotations

import math
import struct

from ..data import DataError, resolve
from ..tools import tool

MAX_TRIANGLES = 400_000
# what OpenSCAD writes for faces without color(): no colour of their own
OPENSCAD_PLAIN = (["249", "215", "44"], ["157", "203", "81"])


class Model(tuple):
    """(points, faces) for mesh(); additionally .colors: one "#rrggbb" per face or None."""
    colors = None

    def __new__(cls, points, faces, colors=None):
        self = super().__new__(cls, (points, faces))
        self.colors = colors
        return self


def _hex(rgb) -> str:
    if any("." in str(c) for c in rgb):                  # OFF allows 0 … 1 as well
        rgb = [float(c) * 255 for c in rgb]
    return "#" + "".join(f"{max(0, min(255, round(float(c)))):02x}" for c in rgb)


def parse_off(text: str) -> Model:
    lines = [l.split("#")[0].split() for l in text.splitlines()]
    words = [l for l in lines if l]
    if not words or not words[0][0].upper().endswith("OFF"):
        raise ValueError("keine OFF-Datei")
    head = words[0][1:] or words[1]
    rows = words[1:] if words[0][1:] else words[2:]
    nv, nf = int(head[0]), int(head[1])
    if len(rows) < nv + nf:
        raise ValueError("die Datei ist unvollständig")
    points = [tuple(float(c) for c in r[:3]) for r in rows[:nv]]
    faces, colors = [], []
    for r in rows[nv:nv + nf]:
        n = int(r[0])
        faces.append([int(i) for i in r[1:1 + n]])
        rest = r[1 + n:]
        colors.append(_hex(rest[:3]) if len(rest) >= 3 and rest[:3] not in OPENSCAD_PLAIN else None)
    return Model(points, faces, colors if any(colors) else None)


def parse_obj(text: str) -> Model:
    points, faces = [], []
    for line in text.splitlines():
        w = line.split()
        if not w:
            continue
        if w[0] == "v":
            points.append(tuple(float(c) for c in w[1:4]))
        elif w[0] == "f":
            idx = [int(x.split("/")[0]) for x in w[1:]]
            faces.append([i - 1 if i > 0 else len(points) + i for i in idx])
    return Model(points, faces)


def parse_stl(data: bytes) -> Model:
    count = struct.unpack_from("<I", data, 80)[0] if len(data) >= 84 else -1
    index, points, faces = {}, [], []

    def corner(p):
        key = tuple(round(c, 5) for c in p)              # STL repeats every corner, join them again
        if key not in index:
            index[key] = len(points)
            points.append(key)
        return index[key]
    if len(data) == 84 + 50 * count:                     # binary (some start with "solid" as well)
        if count > MAX_TRIANGLES:
            raise ValueError(f"{count:,} Dreiecke sind zu viele (höchstens {MAX_TRIANGLES:,})".replace(",", "."))
        for k in range(count):
            v = struct.unpack_from("<9f", data, 84 + 50 * k + 12)
            faces.append([corner(v[0:3]), corner(v[3:6]), corner(v[6:9])])
    else:
        run = []
        for line in data.decode("utf-8", "replace").splitlines():
            w = line.split()
            if w[:1] == ["vertex"]:
                run.append(corner(tuple(float(c) for c in w[1:4])))
            elif w[:1] == ["endfacet"]:
                faces.append(run)
                run = []
    return Model(points, [f for f in faces if len(set(f)) == len(f) >= 3])


def _split_long(points, faces, colors, limit):
    """Halve edges longer than limit. Neighbours halve a shared edge in the same place, so no gaps appear."""
    points, middle = list(points), {}
    out, out_colors = [], []
    stack = []
    for k, f in enumerate(faces):
        for j in range(1, len(f) - 1):
            stack.append((f[0], f[j], f[j + 1], colors[k] if colors else None))
    while stack:
        a, b, c, col = stack.pop()
        d = [math.dist(points[a], points[b]), math.dist(points[b], points[c]), math.dist(points[c], points[a])]
        k = d.index(max(d))
        if d[k] <= limit or len(stack) + len(out) > MAX_TRIANGLES:
            out.append([a, b, c])
            out_colors.append(col)
            continue
        a, b, c = ((a, b, c), (b, c, a), (c, a, b))[k]
        key = (min(a, b), max(a, b))
        if key not in middle:
            middle[key] = len(points)
            points.append(tuple((p + q) / 2 for p, q in zip(points[a], points[b])))
        m = middle[key]
        stack += [(a, m, c, col), (m, b, c, col)]
    return points, out, out_colors if colors else None


@tool("3D")
def load_mesh(path, size=None, max_edge=None, center=True, up="z"):
    """3D-Modell aus einer STL-, OBJ- oder OFF-Datei: punkte, flaechen = load_mesh("teil.stl", 400); size = längste
    Seite, max_edge teilt lange Kanten (weniger Fehler beim Verdecken), up="y" für Modelle mit y nach oben."""
    text = str(path)
    try:
        if text.lstrip()[:3].upper() == "OFF" and "\n" in text:         # the model itself instead of a file
            model = parse_off(text.strip())
        else:
            file = resolve(path)
            kind = file.suffix.lower()
            if kind == ".stl":
                model = parse_stl(file.read_bytes())
            elif kind in (".obj", ".off"):
                model = (parse_obj if kind == ".obj" else parse_off)(file.read_text(encoding="utf-8", errors="replace"))
            else:
                raise DataError(f"'{file.name}': möglich sind STL, OBJ und OFF")
        points, faces = model
        if any(not 0 <= i < len(points) for f in faces for i in f):
            raise ValueError("eine Fläche nennt einen Punkt, den es nicht gibt")
    except DataError:
        raise
    except (ValueError, IndexError, struct.error) as exc:
        raise DataError(f"3D-Modell '{text[:60]}' ist nicht lesbar: {exc}") from exc
    if not faces:
        raise DataError(f"3D-Modell '{text[:60]}' enthält keine Flächen")
    # canvas: y points down and z to the viewer; both turns keep the outside outside
    if up == "y":
        points = [(x, -y, -z) for x, y, z in points]
    else:
        points = [(x, -z, y) for x, y, z in points]
    lo = [min(p[k] for p in points) for k in range(3)]
    hi = [max(p[k] for p in points) for k in range(3)]
    mid = [(a + b) / 2 for a, b in zip(lo, hi)] if center else [0, 0, 0]
    longest = max(b - a for a, b in zip(lo, hi)) or 1.0
    s = float(size) / longest if size else 1.0
    points = [tuple((c - m) * s for c, m in zip(p, mid)) for p in points]
    colors = model.colors
    if max_edge:
        points, faces, colors = _split_long(points, faces, colors, max(float(max_edge), longest * s / 500))
    return Model(points, faces, colors)
