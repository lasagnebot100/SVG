"""Building and reshaping solids: polyhedra, Conway operators, domes, subdivision, lattices, minimal surfaces.

polyhedron()       the five Platonic solids
conway()           John Conway's operator notation ("tI" = football), after George W. Hart,
                   https://www.georgehart.com/virtual-polyhedra/conway_notation.html
geodesic()         geodesic spheres and domes: subdivided icosahedron, class I
subdivide_mesh()   Catmull & Clark 1978, https://doi.org/10.1016/0010-4485(78)90110-0
smooth_mesh()      Laplacian smoothing without shrinking, Taubin 1995, https://doi.org/10.1145/218380.218473
extrude_faces()    push faces outwards; lattice() turns a skin into struts; mesh_edges() for wire frames
minimal_surface()  Enneper, catenoid/helicoid, Bour, Scherk; gyroid and Schwarz P/D (these need numpy)

A mesh is always (points, faces), faces counter-clockwise seen from outside – ready for mesh(). Pure Python.
"""
from __future__ import annotations

import math
import re

from ..tools import tool
from .organic import _numpy, isosurface

MAX_FACES = 60_000


# ---------------------------------------------------------------------------- small vector helpers
def _add(a, b):
    return a[0] + b[0], a[1] + b[1], a[2] + b[2]


def _sub(a, b):
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def _mul(a, s):
    return a[0] * s, a[1] * s, a[2] * s


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _mix(a, b, t):
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t


def _unit(a):
    d = math.sqrt(_dot(a, a))
    return _mul(a, 1 / d) if d > 1e-12 else (0.0, 0.0, 0.0)


def _center(pts):
    n = len(pts)
    return sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n, sum(p[2] for p in pts) / n


def _normal(pts):
    """Unit normal of a (not necessarily flat) polygon, Newell's method; points outwards for our winding."""
    x = y = z = 0.0
    for (x0, y0, z0), (x1, y1, z1) in zip(pts, pts[1:] + pts[:1]):
        x += (y0 - y1) * (z0 + z1)
        y += (z0 - z1) * (x0 + x1)
        z += (x0 - x1) * (y0 + y1)
    return _unit((x, y, z))


def _mesh_arg(m, name):
    try:
        verts, faces = m
        verts = [(float(x), float(y), float(z)) for x, y, z in verts]
        faces = [[int(i) for i in f] for f in faces]
    except (TypeError, ValueError):
        raise ValueError(f"{name}(): Erwartet wird ein Körper (punkte, flächen), z. B. von polyhedron()") from None
    if any(len(f) < 3 or min(f) < 0 or max(f) >= len(verts) for f in faces):
        raise ValueError(f"{name}(): Jede Fläche braucht mindestens drei gültige Punktnummern")
    return verts, faces


def _limit(count, name):
    if count > MAX_FACES:
        raise ValueError(f"{name}(): Das ergäbe {count} Flächen, erlaubt sind {MAX_FACES}. Bitte weniger Schritte.")


def _vertex_normals(verts, faces):
    out = [(0.0, 0.0, 0.0)] * len(verts)
    for f in faces:
        n = _normal([verts[i] for i in f])
        for i in f:
            out[i] = _add(out[i], n)
    return [_unit(n) for n in out]


# ---------------------------------------------------------------------------- polyhedra
def _outward(verts, faces):
    """Turn every face of a star-shaped solid around the origin so that it looks outwards."""
    out = []
    for f in faces:
        pts = [verts[i] for i in f]
        out.append(list(f) if _dot(_normal(pts), _center(pts)) > 0 else list(f)[::-1])
    return verts, out


def _hull_faces(verts):
    """Faces of a small convex solid with regular faces: planes with every point on one side."""
    n, faces, seen = len(verts), [], set()
    for a in range(n):
        for b in range(a + 1, n):
            for c in range(b + 1, n):
                nrm = _normal([verts[a], verts[b], verts[c]])
                d = _dot(nrm, verts[a])
                side = [_dot(nrm, v) - d for v in verts]
                if max(side) > 1e-6 and min(side) < -1e-6:
                    continue
                on = tuple(i for i in range(n) if abs(side[i]) < 1e-6)
                if on in seen:
                    continue
                seen.add(on)
                m = _center([verts[i] for i in on])
                u = _unit(_sub(verts[on[0]], m))
                w = (nrm[1] * u[2] - nrm[2] * u[1], nrm[2] * u[0] - nrm[0] * u[2], nrm[0] * u[1] - nrm[1] * u[0])
                faces.append(sorted(on, key=lambda i: math.atan2(_dot(_sub(verts[i], m), w), _dot(_sub(verts[i], m), u))))
    return _outward(verts, faces)


def _platonic(letter):
    g = (1 + math.sqrt(5)) / 2
    signs = (-1.0, 1.0)
    if letter == "T":
        v = [(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)]
    elif letter == "C":
        v = [(x, y, z) for x in signs for y in signs for z in signs]
    elif letter == "O":
        v = [(s, 0, 0) for s in signs] + [(0, s, 0) for s in signs] + [(0, 0, s) for s in signs]
    elif letter == "I":
        v = [p for a in signs for b in (-g, g) for p in ((0, a, b), (a, b, 0), (b, 0, a))]
    else:
        v = [(x, y, z) for x in signs for y in signs for z in signs]
        v += [p for a in (-1 / g, 1 / g) for b in (-g, g) for p in ((0, a, b), (a, b, 0), (b, 0, a))]
    return _hull_faces([_unit(tuple(map(float, p))) for p in v])


def _seed(letter, n):
    """T C O D I or P3, A5, Y4 = prism, antiprism, pyramid."""
    if letter in "TCODI":
        return _platonic(letter)
    if n is None or not 3 <= n <= 40:
        raise ValueError(f"conway(): Hinter {letter} gehört eine Eckenzahl von 3 bis 40, z. B. {letter}6")
    side = 2 * math.sin(math.pi / n)
    ring = [(math.cos(math.tau * k / n), math.sin(math.tau * k / n)) for k in range(n)]
    if letter == "Y":
        v = [(x, 0.4, z) for x, z in ring] + [(0.0, -0.9, 0.0)]
        f = [list(range(n))] + [[k, (k + 1) % n, n] for k in range(n)]
    elif letter == "P":
        h = side / 2
        v = [(x, h, z) for x, z in ring] + [(x, -h, z) for x, z in ring]
        f = [list(range(n)), list(range(n, 2 * n))] + [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)]
    else:
        turn = math.pi / n
        h = math.sqrt(max(0.01, side ** 2 - (2 * math.sin(turn / 2)) ** 2)) / 2
        v = [(x, h, z) for x, z in ring]
        v += [(math.cos(math.tau * k / n + turn), -h, math.sin(math.tau * k / n + turn)) for k in range(n)]
        f = [list(range(n)), list(range(n, 2 * n))]
        f += [[k, (k + 1) % n, n + k] for k in range(n)] + [[n + k, n + (k + 1) % n, (k + 1) % n] for k in range(n)]
    return _outward(v, f)


NAMES = {"tetraeder": "T", "wuerfel": "C", "würfel": "C", "oktaeder": "O", "dodekaeder": "D", "ikosaeder": "I"}


@tool("3D")
def polyhedron(name="ikosaeder", size=200.0):
    """Platonischer Körper → (punkte, flächen) für mesh().

    name: "tetraeder", "wuerfel", "oktaeder", "dodekaeder" oder "ikosaeder"; size: Abstand der Ecken von der Mitte.
    mesh(*polyhedron("dodekaeder", 200), True)
    """
    if str(name).lower() not in NAMES:
        raise ValueError(f"polyhedron(): Unbekannter Körper {name!r}. Möglich: "
                         "tetraeder, wuerfel, oktaeder, dodekaeder, ikosaeder")
    v, f = _platonic(NAMES[str(name).lower()])
    return [_mul(p, float(size)) for p in v], f


# ---------------------------------------------------------------------------- Conway operators
def _around(faces, count):
    """For every vertex the faces around it, in order, as (face, next vertex on that face)."""
    owner = {}
    for k, f in enumerate(faces):
        for a, b in zip(f, f[1:] + f[:1]):
            if (a, b) in owner:
                raise ValueError("conway(): Der Körper ist nicht sauber geschlossen")
            owner[a, b] = k
    before = [{b: a for a, b in zip(f, f[1:] + f[:1])} for f in faces]
    start = {}
    for (a, b) in owner:
        start.setdefault(a, b)
    rings = []
    for v in range(count):
        ring, b = [], start.get(v)
        while b is not None:
            k = owner.get((v, b))
            if k is None:
                raise ValueError("conway(): Der Körper hat ein Loch, die Umformung braucht eine geschlossene Oberfläche")
            ring.append((k, b))
            b = before[k][v]                                 # the edge where this face ends is where the next begins
            if b == start[v]:
                break
        rings.append(ring)
    return rings


class _Builder:
    """Collects named points; faces are lists of names."""

    def __init__(self):
        self.index, self.verts, self.faces = {}, [], []

    def point(self, name, p):
        if name not in self.index:
            self.index[name] = len(self.verts)
            self.verts.append(p)
        return name

    def done(self):
        return self.verts, [[self.index[n] for n in f] for f in self.faces]


def _dual(v, f, _n):
    rings = _around(f, len(v))
    return [_center([v[i] for i in g]) for g in f], [[k for k, _ in r] for r in rings if r]


def _kis(v, f, n):
    v, out = list(v), []
    for g in f:
        if n and len(g) != n:
            out.append(g)
            continue
        pts = [v[i] for i in g]
        c = _center(pts)
        reach = math.sqrt(_dot(_sub(pts[0], c), _sub(pts[0], c)))
        v.append(_add(c, _mul(_normal(pts), reach * 0.2)))
        out += [[a, b, len(v) - 1] for a, b in zip(g, g[1:] + g[:1])]
    return v, out


def _ambo(v, f, _n):
    b = _Builder()

    def mid(i, j):
        return b.point((min(i, j), max(i, j)), _mix(v[i], v[j], 0.5))
    for g in f:
        b.faces.append([mid(i, j) for i, j in zip(g, g[1:] + g[:1])])
    for i, ring in enumerate(_around(f, len(v))):
        b.faces.append([mid(i, j) for _, j in ring])
    return b.done()


def _gyro(v, f, _n):
    b = _Builder()
    for k, g in enumerate(f):
        c = b.point(("m", k), _center([v[i] for i in g]))
        for h, i in enumerate(g):
            j, m = g[(h + 1) % len(g)], g[(h + 2) % len(g)]
            b.faces.append([c, b.point((i, j), _mix(v[i], v[j], 1 / 3)), b.point((j, i), _mix(v[j], v[i], 1 / 3)),
                            b.point(j, v[j]), b.point((j, m), _mix(v[j], v[m], 1 / 3))])
    return b.done()


def _whirl(v, f, _n):
    b = _Builder()
    for k, g in enumerate(f):
        c, inner, n = _center([v[i] for i in g]), [], len(g)
        for h, i in enumerate(g):
            p = _mix(c, _mix(v[i], v[g[(h + 1) % n]], 1 / 3), 0.6)
            inner.append(b.point(("w", k, h), p))
        b.faces.append(inner)
        for h, i in enumerate(g):
            j, m = g[(h + 1) % n], g[(h + 2) % n]
            b.faces.append([inner[h], b.point((i, j), _mix(v[i], v[j], 1 / 3)), b.point((j, i), _mix(v[j], v[i], 1 / 3)),
                            b.point(j, v[j]), b.point((j, m), _mix(v[j], v[m], 1 / 3)), inner[(h + 1) % n]])
    return b.done()


def _chamfer(v, f, _n):
    b, seen = _Builder(), {}
    for k, g in enumerate(f):
        c = _center([v[i] for i in g])
        b.faces.append([b.point((k, i), _mix(v[i], c, 0.4)) for i in g])
        for i, j in zip(g, g[1:] + g[:1]):
            if (j, i) in seen:
                o = seen[j, i]
                b.faces.append([b.point(i, v[i]), (o, i), (o, j), b.point(j, v[j]), (k, j), (k, i)])
            seen[i, j] = k
    return b.done()


_BASIC = {"d": _dual, "k": _kis, "a": _ambo, "g": _gyro, "w": _whirl, "c": _chamfer}
# everything else is a combination, read from right to left; N is where a number goes
_COMBINED = {"t": "dkNd", "j": "da", "n": "kNd", "z": "dkN", "e": "aa", "o": "daa", "b": "dkda", "m": "kda", "s": "dgd"}
OPERATORS = "".join(sorted([*_BASIC, *_COMBINED]))


def _canonical(v, f, steps):
    """Flat faces, edges touching one sphere (Hart's reciprocal iteration)."""
    def reciprocal(points, polys):
        out = []
        for g in polys:
            pts = [points[i] for i in g]
            c, n = _center(pts), _normal(pts)
            reach = 0.0                                      # how far the edges are from the middle
            for p, q in zip(pts, pts[1:] + pts[:1]):
                e = _sub(q, p)
                s = _dot(e, e)
                foot = _sub(p, _mul(e, _dot(p, e) / s)) if s > 1e-18 else p
                reach += math.sqrt(_dot(foot, foot))
            h = _dot(c, n)
            if abs(h) < 1e-9:
                return None
            out.append(_mul(n, (1 + reach / len(pts)) / 2 / h))
        return out
    dual_faces = [[k for k, _ in r] for r in _around(f, len(v))]
    for _ in range(steps):
        w = reciprocal(v, f)
        new = reciprocal(w, dual_faces) if w else None
        far = [math.sqrt(_dot(p, p)) for p in new] if new else [math.inf]
        if not max(far) < 2.5 * min(far):                    # it runs away on some twisted solids: keep the last good one
            break
        v = new
    return v


@tool("3D")
def conway(notation, size=200.0, start=None, relax=40):
    """Vielflächner aus einer Kurzschrift nach John Conway → (punkte, flächen) für mesh().

    Hinten steht der Ausgangskörper: T Tetraeder, C Würfel, O Oktaeder, D Dodekaeder, I Ikosaeder, P6 Prisma,
    A5 Antiprisma, Y4 Pyramide. Davor die Umformungen, von rechts nach links: t Ecken abschneiden, k Pyramiden
    aufsetzen, d Gegenkörper, a Kantenmitten, e auseinanderziehen, s verdrehen, g Fünfecke, w Wirbel, c abkanten,
    j, o, b, m, n, z. Eine Zahl beschränkt k und t: "k5D". "tI" = Fußball, "wD" = Wirbel, "ktI" = Kugel aus Dreiecken.
    start: eigener geschlossener Körper statt des letzten Buchstabens, relax: Schritte zum Glätten der Form (0 = aus).
    """
    text = str(notation).replace(" ", "")
    parts = re.findall(r"([A-Za-z])(\d*)", text)
    if not parts and start is None or "".join(a + b for a, b in parts) != text:
        raise ValueError(f"conway(): {notation!r} verstehe ich nicht. Beispiel: conway(\"tI\")")
    if start is None:
        letter, number = parts.pop()
        if letter not in "TCODIPAY":
            raise ValueError("conway(): Am Ende steht der Ausgangskörper: T, C, O, D, I, P6, A5 oder Y4")
        v, f = _seed(letter, int(number) if number else None)
    else:
        v, f = _mesh_arg(start, "conway")
        m = _center(v)
        far = max(math.dist(p, m) for p in v) or 1.0
        v = [_mul(_sub(p, m), 1 / far) for p in v]
    steps = []
    for letter, number in reversed(parts):
        if letter in _COMBINED:
            steps += [(op, number) for op in reversed(re.findall(r"[a-z]N?", _COMBINED[letter]))]
        elif letter in _BASIC:
            steps.append((letter + "N", number))
        else:
            raise ValueError(f"conway(): Unbekannte Umformung {letter!r}. Möglich: {', '.join(OPERATORS)}")
    for op, number in steps:
        _limit(sum(map(len, f)), "conway")
        v, f = _BASIC[op[0]](v, f, int(number) if number and op.endswith("N") else 0)
        if start is None:                                    # back onto the sphere, keeps long chains round
            far = max(math.sqrt(_dot(p, p)) for p in v)
            v = [_mix(_mul(p, 1 / far), _unit(p), 0.5) for p in v]
    if relax and start is None:
        v = _canonical(v, f, max(1, min(int(relax), 200_000 // (len(v) + 1))))
    far = max(math.sqrt(_dot(p, p)) for p in v)
    return [_mul(p, float(size) / far) for p in v], f


@tool("3D")
def geodesic(detail=3, size=200.0, dome=False):
    """Geodätische Kugel nach Buckminster Fuller → (punkte, flächen) für mesh().

    detail: in wie viele Teile jede Kante des Ikosaeders geteilt wird. dome=True: nur die obere Hälfte
    (Kuppel; mit gerader Zahl steht sie eben auf dem Boden).
    """
    n = int(detail)
    if not 1 <= n <= 40:
        raise ValueError("geodesic(): detail muss zwischen 1 und 40 liegen")
    v, f = _platonic("I")
    top = max(v, key=lambda p: p[1])                         # one corner to the very top: a level rim for the dome
    turn = math.atan2(top[0], top[1])
    a, b = math.cos(turn), math.sin(turn)
    v = [(x * a - y * b, x * b + y * a, z) for x, y, z in v]
    top = max(v, key=lambda p: p[1])
    turn = math.atan2(top[2], top[1])
    a, b = math.cos(turn), math.sin(turn)
    v = [(x, z * b + y * a, z * a - y * b) for x, y, z in v]
    index, verts, faces = {}, [], []

    def point(p):
        p = _unit(p)
        key = tuple(round(c, 6) + 0.0 for c in p)
        if key not in index:
            index[key] = len(verts)
            verts.append(p)
        return index[key]
    for i, j, k in f:
        rows = [[point(_add(_add(_mul(v[i], n - r), _mul(v[j], r - c)), _mul(v[k], c))) for c in range(r + 1)]
                for r in range(n + 1)]
        for r in range(n):
            for c in range(r + 1):
                faces.append([rows[r][c], rows[r + 1][c], rows[r + 1][c + 1]])
                if c < r:
                    faces.append([rows[r][c], rows[r + 1][c + 1], rows[r][c + 1]])
    if dome:                                                 # y points down on the canvas
        faces = [g for g in faces if sum(verts[i][1] for i in g) / 3 < 0.02]
        used = sorted({i for g in faces for i in g})
        new = {i: k for k, i in enumerate(used)}
        verts, faces = [verts[i] for i in used], [[new[i] for i in g] for g in faces]
    return [_mul(p, float(size)) for p in verts], faces


# ---------------------------------------------------------------------------- reshaping
@tool("3D")
def mesh_edges(body):
    """Alle Kanten eines Körpers, jede einmal → Liste von (punkt, punkt), z. B. für line3d(*a, *b)."""
    v, f = _mesh_arg(body, "mesh_edges")
    seen = dict.fromkeys((min(a, b), max(a, b)) for g in f for a, b in zip(g, g[1:] + g[:1]))
    return [(v[a], v[b]) for a, b in seen]


@tool("3D")
def subdivide_mesh(body, steps=1, smooth=True):
    """Unterteilt jede Fläche in Vierecke → (punkte, flächen). smooth: dabei runden (Catmull-Clark), sonst nur teilen.

    Aus einem kantigen Grundkörper wird so nach zwei bis drei Schritten eine weiche Form.
    """
    v, f = _mesh_arg(body, "subdivide_mesh")
    for _ in range(int(steps)):
        _limit(sum(map(len, f)), "subdivide_mesh")
        middle = [_center([v[i] for i in g]) for g in f]
        sides = {}
        for k, g in enumerate(f):
            for a, b in zip(g, g[1:] + g[:1]):
                sides.setdefault((min(a, b), max(a, b)), []).append(k)
        number, edge_points = {}, []
        for (a, b), ks in sides.items():
            number[a, b] = len(v) + len(edge_points)
            p = _mix(v[a], v[b], 0.5)
            if smooth and len(ks) == 2:
                p = _mix(p, _mix(middle[ks[0]], middle[ks[1]], 0.5), 0.5)
            edge_points.append(p)
        moved = list(v)
        if smooth:
            faces_at, mids_at, rim_at = [[] for _ in v], [[] for _ in v], [[] for _ in v]
            for k, g in enumerate(f):
                for i in g:
                    faces_at[i].append(middle[k])
            for (a, b), ks in sides.items():
                m = _mix(v[a], v[b], 0.5)
                for i in (a, b):
                    mids_at[i].append(m)
                    if len(ks) != 2:
                        rim_at[i].append(m)
            for i, p in enumerate(v):
                if rim_at[i]:                                # the rim only follows the rim
                    moved[i] = _mix(p, _center(rim_at[i]), 0.5)
                elif faces_at[i]:
                    n = len(faces_at[i])
                    q, r = _center(faces_at[i]), _center(mids_at[i])
                    moved[i] = _mul(_add(_add(q, _mul(r, 2)), _mul(p, n - 3)), 1 / n)
        base = len(v) + len(edge_points)
        new = []
        for k, g in enumerate(f):
            for h, i in enumerate(g):
                a, b = g[h - 1], g[(h + 1) % len(g)]
                new.append([i, number[min(i, b), max(i, b)], base + k, number[min(a, i), max(a, i)]])
        v, f = moved + edge_points + middle, new
    return v, f


@tool("3D")
def smooth_mesh(body, steps=10, amount=0.5):
    """Glättet einen Körper, ohne dass er merklich schrumpft (Laplace-Glättung nach Taubin) → (punkte, flächen)."""
    v, f = _mesh_arg(body, "smooth_mesh")
    amount = max(0.0, min(1.0, float(amount)))
    near = [set() for _ in v]
    for g in f:
        for a, b in zip(g, g[1:] + g[:1]):
            near[a].add(b)
            near[b].add(a)
    near = [sorted(s) for s in near]
    for _ in range(int(steps)):
        for w in (amount, -amount / (1 - 0.1 * amount) if amount else 0.0):   # in, and a little further out again
            v = [_add(p, _mul(_sub(_center([v[j] for j in s]), p), w)) if s else p for p, s in zip(v, near)]
    return v, f


@tool("3D")
def extrude_faces(body, height, scale=0.6, twist=0.0):
    """Zieht Flächen aus dem Körper heraus → (punkte, flächen).

    height: Höhe für alle, eine Liste (eine Höhe je Fläche) oder eine Funktion (nummer, mitte) → Höhe;
    0 oder None lässt eine Fläche, wie sie ist, negativ drückt hinein. scale: Größe des Deckels, twist: Drehung
    des Deckels (Bogenmaß). Die ersten Flächen im Ergebnis sind die Deckel, in der alten Reihenfolge.
    """
    v, f = _mesh_arg(body, "extrude_faces")
    if not callable(height) and not isinstance(height, (int, float)):
        height = list(height)
        if len(height) != len(f):
            raise ValueError(f"extrude_faces(): {len(f)} Flächen, aber {len(height)} Höhen")
    caps, walls = [], []
    c_t, s_t = math.cos(twist), math.sin(twist)
    for k, g in enumerate(f):
        pts = [v[i] for i in g]
        c, n = _center(pts), _normal(pts)
        h = height(k, c) if callable(height) else height if isinstance(height, (int, float)) else height[k]
        if not h:
            caps.append(g)
            continue
        lift, first = _add(c, _mul(n, float(h))), len(v)
        for p in pts:
            d = _sub(p, c)
            if twist:                                        # Rodrigues' rotation around the normal
                x = (n[1] * d[2] - n[2] * d[1], n[2] * d[0] - n[0] * d[2], n[0] * d[1] - n[1] * d[0])
                d = _add(_add(_mul(d, c_t), _mul(x, s_t)), _mul(n, _dot(n, d) * (1 - c_t)))
            v.append(_add(lift, _mul(d, scale)))
        top = list(range(first, len(v)))
        caps.append(top)
        walls += [[g[q], g[(q + 1) % len(g)], top[(q + 1) % len(g)], top[q]] for q in range(len(g))]
    return v, caps + walls


@tool("3D")
def lattice(body, width=0.25, depth=12.0):
    """Macht aus einer Oberfläche ein Gitter aus Stegen mit echten Öffnungen → (punkte, flächen).

    width: Stegbreite von 0 (fast nichts) bis 1 (geschlossen), depth: Dicke der Stege nach innen.
    """
    v, f = _mesh_arg(body, "lattice")
    width = float(width)
    if not 0 < width < 1 or depth <= 0:
        raise ValueError("lattice(): width muss zwischen 0 und 1 liegen, depth größer als 0 sein")
    _limit(3 * sum(map(len, f)), "lattice")
    n = len(v)
    normals = _vertex_normals(v, f)
    out = v + [_sub(p, _mul(q, depth)) for p, q in zip(v, normals)]
    faces, edges = [], {(a, b) for g in f for a, b in zip(g, g[1:] + g[:1])}
    for g in f:
        first, m = len(out), len(g)
        for shift in (0, n):                                 # the hole on the outside, then on the inside
            pts = [out[i + shift] for i in g]
            c = _center(pts)
            out += [_mix(p, c, width) for p in pts]
        for h, a in enumerate(g):
            b, q = g[(h + 1) % m], (h + 1) % m
            faces += [[a, b, first + q, first + h],
                      [b + n, a + n, first + m + h, first + m + q],
                      [first + h, first + q, first + m + q, first + m + h]]
            if (b, a) not in edges:                          # rim of an open surface
                faces.append([b, a, a + n, b + n])
    return out, faces


# ---------------------------------------------------------------------------- minimal surfaces
def _patch(f, u0, u1, v0, v1, nu, nv, wrap=False):
    cols = nu if wrap else nu + 1
    pts = [f(u0 + (u1 - u0) * i / nu, v0 + (v1 - v0) * j / nv) for j in range(nv + 1) for i in range(cols)]
    quads = [[j * cols + i, j * cols + (i + 1) % cols, (j + 1) * cols + (i + 1) % cols, (j + 1) * cols + i]
             for j in range(nv) for i in range(nu)]
    return pts, quads


def _enneper(u, v):
    x, y = u * math.cos(v), u * math.sin(v)
    return x - x ** 3 / 3 + x * y * y, (x * x - y * y), y - y ** 3 / 3 + y * x * x


def _bour(r, a):
    return (r * math.cos(a) - r * r / 2 * math.cos(2 * a), 4 / 3 * r ** 1.5 * math.cos(1.5 * a),
            -r * math.sin(a) - r * r / 2 * math.sin(2 * a))


PERIODIC = {
    "gyroid": lambda np, x, y, z: np.sin(x) * np.cos(y) + np.sin(y) * np.cos(z) + np.sin(z) * np.cos(x),
    "schwarz_p": lambda np, x, y, z: np.cos(x) + np.cos(y) + np.cos(z),
    "schwarz_d": lambda np, x, y, z: (np.sin(x) * np.sin(y) * np.sin(z) + np.sin(x) * np.cos(y) * np.cos(z)
                                      + np.cos(x) * np.sin(y) * np.cos(z) + np.cos(x) * np.cos(y) * np.sin(z)),
}
SURFACES = ("enneper", "katenoid", "helikoid", "bour", "scherk", *PERIODIC)


@tool("3D")
def minimal_surface(name="gyroid", size=400.0, detail=40, morph=0.0, cells=2.0, thickness=0.25, ball=False):
    """Minimalfläche, wie sie eine Seifenhaut bildet → (punkte, flächen) für mesh().

    name: "enneper", "katenoid", "helikoid", "bour", "scherk" (offene Flächen: mesh(…) ohne True) oder
    "gyroid", "schwarz_p", "schwarz_d" (räumliche Gitter mit Wandstärke: mesh(…, True), braucht numpy).
    size: größte Ausdehnung. morph: 0 … 1 verwandelt Katenoid und Helikoid ineinander. Nur für die Gitter:
    cells = Wiederholungen, thickness = Wandstärke (bei grobem detail wird sie von selbst dicker),
    ball = als Kugel statt als Würfel.
    """
    detail = int(detail)
    if name not in SURFACES:
        raise ValueError(f"minimal_surface(): Unbekannte Fläche {name!r}. Möglich: {', '.join(SURFACES)}")
    if not 4 <= detail <= 160 or size <= 0:
        raise ValueError("minimal_surface(): detail muss zwischen 4 und 160 liegen, size größer als 0 sein")
    if name in PERIODIC:
        np = _numpy("minimal_surface")
        k, f = math.tau * cells / size, PERIODIC[name]
        # both sides of the wall must never fall into the same grid cell, that would leave a rough patch
        thickness = max(float(thickness), 1.8 * math.tau * cells / detail)

        def solid(x, y, z):
            field = thickness - np.abs(f(np, x * k, y * k, z * k))
            if ball:
                field = np.minimum(field, (size / 2 - np.sqrt(x * x + y * y + z * z)) * k)
            return field
        if ball:                                             # room around it, the ball must not touch the grid's walls
            return isosurface(solid, size * (detail + 4) / detail, detail + 4)
        return isosurface(solid, size, detail)
    n = detail
    if name in ("katenoid", "helikoid"):
        turn = (morph if name == "katenoid" else 1 - morph) * math.pi / 2
        c, s = math.cos(turn), math.sin(turn)

        def f(u, v):
            return (c * math.cosh(v) * math.cos(u) + s * math.sinh(v) * math.sin(u), c * v + s * u,
                    -c * math.cosh(v) * math.sin(u) + s * math.sinh(v) * math.cos(u))
        pts, quads = _patch(f, -math.pi, math.pi, -1.4, 1.4, 2 * n, n)
    elif name == "enneper":
        pts, quads = _patch(lambda a, r: _enneper(r, a), 0, math.tau, 0.0, 1.7, 2 * n, n, True)
    elif name == "bour":
        pts, quads = _patch(lambda a, r: _bour(r, a), 0, 2 * math.tau, 0.0, 1.6, 4 * n, n, True)
    else:
        e = math.pi / 2 * 0.96
        pts, quads = _patch(lambda x, y: (x, math.log(math.cos(y) / math.cos(x)), y), -e, e, -e, e, n, n)
    m = _center([tuple(min(p[k] for p in pts) for k in range(3)), tuple(max(p[k] for p in pts) for k in range(3))])
    far = 2 * max(abs(c - q) for p in pts for c, q in zip(p, m))
    if name in ("katenoid", "helikoid"):
        far = 2 * math.pi                                    # the same scale at every stage of the change
    return [_mul(_sub(p, m), size / far) for p in pts], quads
