"""Solid things that move: rigid bodies with collisions in 2D, particles and springs in 3D. Pure Python.

RigidWorld   boxes, balls and convex polygons that fall, tip over, stack and swing on pins, like Box2D: contacts by the
             separating axis theorem, solved with sequential impulses – Erin Catto, GDC 2006,
             https://box2d.org/files/ErinCatto_SequentialImpulses_GDC2006.pdf (written from scratch)
Physics3D    Verlet particles and springs in space, like toxiclibs' verletphysics; cloth over solids –
             Thomas Jakobsen 2001, https://gamedeveloper.com/programming/advanced-character-physics
convex_hull  the rubber band around a set of points (Andrew's monotone chain)
"""
from __future__ import annotations

import math

from ..tools import tool


@tool("Werkzeuge")
def convex_hull(points):
    """Konvexe Hülle: das Gummiband um alle Punkte → Eckpunkte der Reihe nach."""
    pts = sorted({(float(p[0]), float(p[1])) for p in points})
    if len(pts) < 3:
        return pts

    def half(seq):
        out = []
        for p in seq:
            while len(out) > 1 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                                    - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return half(pts) + half(pts[::-1])


# ---------------------------------------------------------------------------- rigid bodies
_NEAR = 0.5     # contacts already count this far apart, so that resting faces keep both of their points


class RigidBody:
    """Ein starrer Körper: x, y, angle, vx, vy, spin (Drehung je Bild), .points (Ecken), .r (Radius bei Kugeln)."""

    def __init__(self, x, y, angle, local, radius, fixed, density, bounce, friction):
        self.x, self.y, self.angle = float(x), float(y), float(angle)
        self.vx = self.vy = self.spin = 0.0
        self.local, self.r = local, float(radius)
        self.fixed, self.bounce, self.friction = bool(fixed), float(bounce), float(friction)
        self.touching: set = set()
        self.data = None                                     # anything the sketch wants to remember, e.g. a colour
        if local is None:
            area, second = math.pi * self.r ** 2, math.pi * self.r ** 4 / 2
        else:
            area = second = 0.0
            for (ax, ay), (bx, by) in zip(local, local[1:] + local[:1]):
                c = ax * by - ay * bx
                area += c / 2
                second += c * (ax * ax + ax * bx + bx * bx + ay * ay + ay * by + by * by) / 12
            self.r = max(math.hypot(*p) for p in local)
        self.mass = area * density
        self.im = 0.0 if fixed else 1 / self.mass
        self.ii = 0.0 if fixed else 1 / (second * density)
        self._place()

    @property
    def is_circle(self):
        """True bei Kugeln."""
        return self.local is None

    def _place(self):
        if self.local is not None:
            c, s = math.cos(self.angle), math.sin(self.angle)
            self.points = [(self.x + x * c - y * s, self.y + x * s + y * c) for x, y in self.local]
        else:
            self.points = [(self.x, self.y)]

    def push(self, fx, fy, x=None, y=None):
        """Stoß in Richtung (fx, fy), auf Wunsch an der Stelle (x, y): Dann dreht sich der Körper mit."""
        self.vx += fx * (self.im * self.mass)                # the same push moves big and small things alike
        self.vy += fy * (self.im * self.mass)
        if x is not None and y is not None:
            self.spin += ((x - self.x) * fy - (y - self.y) * fx) * self.mass * self.ii
        return self

    def contains(self, x, y):
        """Liegt der Punkt im Körper? (z. B. für die Maus)"""
        if self.local is None:
            return math.hypot(x - self.x, y - self.y) <= self.r
        p = self.points
        return all((bx - ax) * (y - ay) - (by - ay) * (x - ax) >= 0 for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]))


def _faces(p):
    """Outward normals of a polygon that runs clockwise on the screen (positive area with y down)."""
    out = []
    for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
        ex, ey = bx - ax, by - ay
        d = math.hypot(ex, ey)
        out.append((ey / d, -ex / d))
    return out


def _deepest(p, q):
    """Face of p along which q sticks out least → (separation, face number, normal)."""
    best = (-math.inf, 0, (0.0, 0.0))
    for i, (nx, ny) in enumerate(_faces(p)):
        c = p[i][0] * nx + p[i][1] * ny
        s = min(x * nx + y * ny for x, y in q) - c
        if s > best[0]:
            best = (s, i, (nx, ny))
            if s > _NEAR:
                return best
    return best


def _contacts(a, b):
    """Touching points → (nx, ny, [(x, y, depth), …]), the normal points from a to b; None = apart."""
    if a.local is None and b.local is None:
        dx, dy = b.x - a.x, b.y - a.y
        d = math.hypot(dx, dy)
        if d >= a.r + b.r + _NEAR:
            return None
        nx, ny = (dx / d, dy / d) if d > 1e-9 else (0.0, -1.0)
        return nx, ny, [(a.x + nx * a.r, a.y + ny * a.r, a.r + b.r - d)]
    if b.local is None:                                      # polygon and ball
        p = a.points
        s, i, (nx, ny) = _deepest_ball(p, b)
        if s >= b.r + _NEAR:
            return None
        (ax, ay), (bx, by) = p[i], p[(i + 1) % len(p)]
        ex, ey = bx - ax, by - ay
        t = ((b.x - ax) * ex + (b.y - ay) * ey) / (ex * ex + ey * ey)
        if s > 0 and not 0 <= t <= 1:                        # past the end of the face: the corner decides
            cx, cy = (ax, ay) if t < 0 else (bx, by)
            d = math.hypot(b.x - cx, b.y - cy)
            if d >= b.r + _NEAR:
                return None
            nx, ny, s = (b.x - cx) / d, (b.y - cy) / d, d
        return nx, ny, [(b.x - nx * s, b.y - ny * s, b.r - s)]
    if a.local is None:
        hit = _contacts(b, a)
        return hit and (-hit[0], -hit[1], hit[2])
    sa, ia, na = _deepest(a.points, b.points)
    if sa > _NEAR:
        return None
    sb, ib, nb = _deepest(b.points, a.points)
    if sb > _NEAR:
        return None
    flip = sb > sa + 0.05                                    # a small preference keeps stacks from flickering
    p, q, i, (nx, ny) = (b.points, a.points, ib, nb) if flip else (a.points, b.points, ia, na)
    k = min(range(len(q)), key=lambda j: _faces_dot(q, j, nx, ny))
    u, v = q[k], q[(k + 1) % len(q)]                         # the face of q that looks at p
    (ax, ay), (bx, by) = p[i], p[(i + 1) % len(p)]
    tx, ty = -ny, nx
    low, high = sorted((ax * tx + ay * ty, bx * tx + by * ty))
    for limit, sign in ((low, 1), (high, -1)):               # cut it to the width of the other face
        du = (u[0] * tx + u[1] * ty - limit) * sign
        dv = (v[0] * tx + v[1] * ty - limit) * sign
        if du < 0 and dv < 0:
            return None
        if du < 0 or dv < 0:
            t = du / (du - dv)
            m = (u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t)
            u, v = (m, v) if du < 0 else (u, m)
    c = ax * nx + ay * ny
    pts = [(x, y, c - x * nx - y * ny) for x, y in (u, v)]
    pts = [h for h in pts if h[2] >= -_NEAR]
    return ((-nx, -ny, pts) if flip else (nx, ny, pts)) if pts else None


def _faces_dot(q, j, nx, ny):
    (ax, ay), (bx, by) = q[j], q[(j + 1) % len(q)]
    ex, ey = bx - ax, by - ay
    return (ey * nx - ex * ny) / math.hypot(ex, ey)


def _deepest_ball(p, ball):
    best = (-math.inf, 0, (0.0, 0.0))
    for i, (nx, ny) in enumerate(_faces(p)):
        s = (ball.x - p[i][0]) * nx + (ball.y - p[i][1]) * ny
        if s > best[0]:
            best = (s, i, (nx, ny))
    return best


@tool("Simulation")
class RigidWorld:
    """Starre Körper, die fallen, kippen, stapeln und zusammenstoßen (wie Box2D).

    w = RigidWorld(gravity=(0, 0.4), bounds=(0, 0, width, height)); w.box(400, 50, 80, 40, 0.3); w.circle(300, 0, 25)
    In draw(): w.step(), dann für jeden Körper k in w.bodies: polygon(k.points) bzw. circle(k.x, k.y, 2 * k.r).
    fixed=True bleibt stehen, bounce: 0 … 1 federnd, friction: 0 … 1 Reibung, density: Dichte.
    """

    def __init__(self, gravity=(0.0, 0.4), bounds=None, substeps=3, iterations=8):
        self.gravity = (float(gravity[0]), float(gravity[1]))
        self.substeps, self.iterations = max(1, int(substeps)), max(1, int(iterations))
        self.bodies: list[RigidBody] = []
        self.pins: list = []                                 # [a, b or None, point in a, point in b]
        self.walls: list[RigidBody] = []
        self._memory: dict = {}                              # forces of the last step per pair: stacks stay calm
        if bounds is not None:
            x0, y0, x1, y1 = map(float, bounds)
            t, w, h = 200.0, x1 - x0, y1 - y0
            for x, y, a, b in ((x0 + w / 2, y1 + t / 2, w + 2 * t, t), (x0 + w / 2, y0 - t / 2 - 4 * h, w + 2 * t, t),
                               (x0 - t / 2, y0 - 2 * h + h / 2, t, 5 * h + t), (x1 + t / 2, y0 - 2 * h + h / 2, t, 5 * h + t)):
                self.walls.append(self._body(x, y, 0, _rect(a, b), 0, True, 1, 0.2, 0.6))

    @staticmethod
    def _body(x, y, angle, local, radius, fixed, density, bounce, friction):
        if density <= 0:
            raise ValueError("RigidWorld: density muss größer als 0 sein")
        return RigidBody(x, y, angle, local, radius, fixed, density, bounce, friction)

    def _add(self, *args):
        self.bodies.append(self._body(*args))
        return self.bodies[-1]

    def box(self, x, y, w, h, angle=0.0, fixed=False, density=1.0, bounce=0.1, friction=0.5):
        """Rechteck mit Mittelpunkt (x, y) → Körper."""
        if w <= 0 or h <= 0:
            raise ValueError("RigidWorld.box(): Breite und Höhe müssen größer als 0 sein")
        return self._add(x, y, angle, _rect(w, h), 0, fixed, density, bounce, friction)

    def circle(self, x, y, r, fixed=False, density=1.0, bounce=0.3, friction=0.5):
        """Kugel mit Radius r → Körper."""
        if r <= 0:
            raise ValueError("RigidWorld.circle(): Der Radius muss größer als 0 sein")
        return self._add(x, y, 0.0, None, r, fixed, density, bounce, friction)

    def polygon(self, points, fixed=False, density=1.0, bounce=0.1, friction=0.5):
        """Vieleck aus Eckpunkten auf der Leinwand (Einbuchtungen werden geschlossen) → Körper."""
        hull = convex_hull(points)
        area = sum(ax * by - ay * bx for (ax, ay), (bx, by) in zip(hull, hull[1:] + hull[:1])) / 2
        if len(hull) < 3 or area < 1e-6:
            raise ValueError("RigidWorld.polygon(): braucht mindestens drei Punkte, die eine Fläche ergeben")
        cx = sum((ax + bx) * (ax * by - ay * bx) for (ax, ay), (bx, by) in zip(hull, hull[1:] + hull[:1])) / 6 / area
        cy = sum((ay + by) * (ax * by - ay * bx) for (ax, ay), (bx, by) in zip(hull, hull[1:] + hull[:1])) / 6 / area
        return self._add(cx, cy, 0.0, [(x - cx, y - cy) for x, y in hull], 0, fixed, density, bounce, friction)

    def wall(self, x1, y1, x2, y2, thickness=10.0, bounce=0.1, friction=0.5):
        """Feste Wand oder Rampe von (x1, y1) nach (x2, y2) → Körper."""
        return self.box((x1 + x2) / 2, (y1 + y2) / 2, math.hypot(x2 - x1, y2 - y1), thickness,
                        math.atan2(y2 - y1, x2 - x1), True, 1.0, bounce, friction)

    def pin(self, a, b, x, y):
        """Verbindet zwei Körper drehbar an der Stelle (x, y); b=None hängt a an der Leinwand auf."""
        def local(k):
            c, s, dx, dy = math.cos(k.angle), math.sin(k.angle), x - k.x, y - k.y
            return dx * c + dy * s, dy * c - dx * s
        self.pins.append([a, b, local(a), (float(x), float(y)) if b is None else local(b)])
        return self.pins[-1]

    def remove(self, body):
        """Nimmt einen Körper samt seinen Verbindungen heraus."""
        self.bodies.remove(body)
        self.pins = [p for p in self.pins if p[0] is not body and p[1] is not body]

    def at(self, x, y):
        """Der oberste Körper an der Stelle (x, y) oder None, z. B. unter der Maus."""
        return next((k for k in reversed(self.bodies) if k.contains(x, y)), None)

    def step(self, n=1):
        """n Bilder weiterrechnen."""
        for _ in range(int(n)):
            everything = self.walls + self.bodies
            for k in everything:
                k.touching = set()
            pairs = self._pairs(everything)
            for _ in range(self.substeps):
                self._substep(pairs, 1 / self.substeps)
        return self

    def _pairs(self, everything):
        """Bodies whose surroundings overlap (sweep along x); pinned partners do not collide."""
        joined = {frozenset((id(p[0]), id(p[1]))) for p in self.pins if p[1] is not None}
        boxes = []
        for k in everything:
            if k.local is None:
                x0, x1, y0, y1 = k.x - k.r, k.x + k.r, k.y - k.r, k.y + k.r
            else:
                xs, ys = [p[0] for p in k.points], [p[1] for p in k.points]
                x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
            m = 2 + abs(k.vx) + abs(k.vy) + abs(k.spin) * k.r + abs(self.gravity[0]) + abs(self.gravity[1])
            boxes.append((x0 - m, x1 + m, y0 - m, y1 + m, k))
        boxes.sort(key=lambda b: b[0])
        order = {id(k): i for i, k in enumerate(everything)}  # always the same body first, so forces can be remembered
        out, active = [], []
        for b in boxes:
            active = [a for a in active if a[1] > b[0]]
            for a in active:
                if (a[4].im or b[4].im) and a[2] < b[3] and b[2] < a[3] and frozenset((id(a[4]), id(b[4]))) not in joined:
                    out.append((a[4], b[4]) if order[id(a[4])] < order[id(b[4])] else (b[4], a[4]))
            active.append(b)
        out.sort(key=lambda p: (order[id(p[0])], order[id(p[1])]))
        return out

    def _substep(self, pairs, h):
        gx, gy = self.gravity[0] * h, self.gravity[1] * h
        for k in self.bodies:
            if k.im:
                k.vx, k.vy = k.vx + gx, k.vy + gy
        jobs, memory = [], {}
        for a, b in pairs:
            hit = _contacts(a, b)
            if not hit:
                continue
            nx, ny, pts = hit
            a.touching.add(b)
            b.touching.add(a)
            bounce, grip = max(a.bounce, b.bounce), math.sqrt(a.friction * b.friction)
            before = self._memory.get((id(a), id(b)), ())
            memory[id(a), id(b)] = now = []
            for x, y, depth in pts:
                ax, ay, bx, by = x - a.x, y - a.y, x - b.x, y - b.y
                an, bn = ax * ny - ay * nx, bx * ny - by * nx
                at, bt = ax * nx + ay * ny, bx * nx + by * ny            # the same for the tangent (−ny, nx)
                im = a.im + b.im
                mn = 1 / (im + an * an * a.ii + bn * bn * b.ii)
                mt = 1 / (im + at * at * a.ii + bt * bt * b.ii)
                vn = ((b.vx - b.spin * by - a.vx + a.spin * ay) * nx + (b.vy + b.spin * bx - a.vy - a.spin * ax) * ny)
                # push overlapping bodies apart; bodies with a gap may still come closer by that gap
                back = min(0.2 * max(0.0, depth - 0.25) / h, 6.0) if depth >= 0 else depth / h
                if vn < -1.5:
                    back = max(back, -bounce * vn)
                jobs.append([a, b, nx, ny, ax, ay, bx, by, an, bn, at, bt, mn, mt, back, grip, 0.0, 0.0, x - a.x, y - a.y])
                now.append(jobs[-1])
                # start with the force that held this point last time (warm starting)
                old = min(before, key=lambda o: abs(o[18] - x + a.x) + abs(o[19] - y + a.y), default=None)
                if old and abs(old[18] - x + a.x) + abs(old[19] - y + a.y) < 3 and old[2] * nx + old[3] * ny > 0.95:
                    before = [o for o in before if o is not old]
                    jobs[-1][16:18] = old[16], old[17]
        self._memory = memory
        for a, b, nx, ny, _, _, _, _, an, bn, at, bt, *_, jn, jt, _, _ in jobs:      # only now, bounces are worked out
            if jn or jt:
                px, py = nx * jn - ny * jt, ny * jn + nx * jt
                a.vx, a.vy, a.spin = a.vx - px * a.im, a.vy - py * a.im, a.spin - (an * jn + at * jt) * a.ii
                b.vx, b.vy, b.spin = b.vx + px * b.im, b.vy + py * b.im, b.spin + (bn * jn + bt * jt) * b.ii
        for _ in range(self.iterations):
            for p in self.pins:
                self._solve_pin(p, h)
            jobs.reverse()                                   # up and down in turn: high stacks settle much faster
            for j in jobs:
                a, b, nx, ny, ax, ay, bx, by, an, bn, at, bt, mn, mt, back, grip, jn, jt = j[:18]
                vx = b.vx - b.spin * by - a.vx + a.spin * ay
                vy = b.vy + b.spin * bx - a.vy - a.spin * ax
                new = max(0.0, jn + (back - vx * nx - vy * ny) * mn)
                d, j[16] = new - jn, new
                a.vx -= nx * d * a.im
                a.vy -= ny * d * a.im
                a.spin -= an * d * a.ii
                b.vx += nx * d * b.im
                b.vy += ny * d * b.im
                b.spin += bn * d * b.ii
                vx = b.vx - b.spin * by - a.vx + a.spin * ay
                vy = b.vy + b.spin * bx - a.vy - a.spin * ax
                t = jt - (vy * nx - vx * ny) * mt
                t = max(-grip * new, min(grip * new, t))
                d, j[17] = t - jt, t
                a.vx += ny * d * a.im
                a.vy -= nx * d * a.im
                a.spin -= at * d * a.ii
                b.vx -= ny * d * b.im
                b.vy += nx * d * b.im
                b.spin += bt * d * b.ii
        for k in self.bodies:
            if k.im:
                k.x, k.y, k.angle = k.x + k.vx * h, k.y + k.vy * h, k.angle + k.spin * h
                k.vx, k.vy, k.spin = k.vx * 0.9995, k.vy * 0.9995, k.spin * 0.998
                k._place()

    @staticmethod
    def _solve_pin(p, h):
        a, b, la, lb = p
        c, s = math.cos(a.angle), math.sin(a.angle)
        ax, ay = la[0] * c - la[1] * s, la[0] * s + la[1] * c
        vx, vy = a.vx - a.spin * ay, a.vy + a.spin * ax
        k11 = k22 = a.im
        k12, bx, by = -a.ii * ax * ay, 0.0, 0.0
        k11, k22 = k11 + a.ii * ay * ay, k22 + a.ii * ax * ax
        if b is None:
            ex, ey = a.x + ax - lb[0], a.y + ay - lb[1]
        else:
            c, s = math.cos(b.angle), math.sin(b.angle)
            bx, by = lb[0] * c - lb[1] * s, lb[0] * s + lb[1] * c
            ex, ey = a.x + ax - b.x - bx, a.y + ay - b.y - by
            vx, vy = vx - b.vx + b.spin * by, vy - b.vy - b.spin * bx
            k11, k22, k12 = k11 + b.im + b.ii * by * by, k22 + b.im + b.ii * bx * bx, k12 - b.ii * bx * by
        rx, ry = -(vx + 0.2 * ex / h), -(vy + 0.2 * ey / h)
        det = k11 * k22 - k12 * k12
        if det < 1e-30:
            return
        jx, jy = (k22 * rx - k12 * ry) / det, (k11 * ry - k12 * rx) / det
        a.vx, a.vy, a.spin = a.vx + jx * a.im, a.vy + jy * a.im, a.spin + (ax * jy - ay * jx) * a.ii
        if b is not None:
            b.vx, b.vy, b.spin = b.vx - jx * b.im, b.vy - jy * b.im, b.spin - (bx * jy - by * jx) * b.ii


def _rect(w, h):
    w, h = w / 2, h / 2
    return [(-w, -h), (w, -h), (w, h), (-w, h)]


# ---------------------------------------------------------------------------- particles in space
@tool("Simulation")
class Physics3D:
    """Teilchen und Federn im Raum: Tücher, Netze, Seile, die über Kugeln und Böden fallen.

    w = Physics3D(gravity=(0, 0.4, 0)); w.cloth(500, 500, 24, 24, y=-250); w.sphere(0, 0, 0, 150); w.step()
    mesh(*w.mesh()) zeichnet das Tuch. w.points: Orte aller Teilchen; w.add(x, y, z, pinned), w.spring(a, b) für
    eigene Netze; w.floor = y hält alles über dem Boden (y zeigt nach unten).
    """

    def __init__(self, gravity=(0.0, 0.4, 0.0), drag=0.02, iterations=6, friction=0.4):
        self.gravity, self.drag = tuple(map(float, gravity)), float(drag)
        self.iterations, self.friction = int(iterations), float(friction)
        self.points: list[list[float]] = []
        self._old: list[list[float]] = []
        self.pinned: list[bool] = []
        self.springs: list = []                              # [a, b, length, stiffness]
        self.faces: list = []
        self.spheres: list = []
        self.floor = None
        self._forces: list = []

    def add(self, x, y, z, pinned=False):
        """Neues Teilchen → Nummer."""
        self.points.append([float(x), float(y), float(z)])
        self._old.append([float(x), float(y), float(z)])
        self.pinned.append(bool(pinned))
        return len(self.points) - 1

    def spring(self, a, b, length=None, stiffness=1.0):
        """Feder zwischen zwei Teilchen (Ruhelänge = aktueller Abstand)."""
        d = math.dist(self.points[a], self.points[b]) if length is None else float(length)
        self.springs.append([a, b, d, float(stiffness)])

    def sphere(self, x, y, z, r):
        """Feste Kugel als Hindernis → Liste [x, y, z, r], die sich bewegen lässt."""
        self.spheres.append([float(x), float(y), float(z), float(r)])
        return self.spheres[-1]

    def cloth(self, w, d, cols=20, rows=20, x=0.0, y=0.0, z=0.0, pin="none", stiffness=1.0):
        """Waagrechtes Tuch mit Mitte (x, y, z) → Nummern [zeile][spalte]. pin: "none", "corners", "edge", "center"."""
        cols, rows = int(cols), int(rows)
        if cols < 2 or rows < 2:
            raise ValueError("Physics3D.cloth(): cols und rows müssen mindestens 2 sein")
        if pin not in ("none", "corners", "edge", "center"):
            raise ValueError('Physics3D.cloth(): pin muss "none", "corners", "edge" oder "center" sein')
        ids = []
        for j in range(rows):
            row = []
            for i in range(cols):
                rim_x, rim_y = i in (0, cols - 1), j in (0, rows - 1)
                held = {"none": False, "corners": rim_x and rim_y, "edge": j == 0,
                        "center": i == cols // 2 and j == rows // 2}[pin]
                row.append(self.add(x + (i / (cols - 1) - 0.5) * w, y, z + (j / (rows - 1) - 0.5) * d, held))
                if i:
                    self.spring(row[-2], row[-1], stiffness=stiffness)
                if j:
                    self.spring(ids[-1][i], row[-1], stiffness=stiffness)
                    if i:                                    # diagonals stop it from collapsing sideways
                        self.spring(ids[-1][i - 1], row[-1], stiffness=stiffness * 0.4)
                        self.spring(ids[-1][i], row[-2], stiffness=stiffness * 0.4)
                        self.faces.append([ids[-1][i - 1], ids[-1][i], row[-1], row[-2]])
                if i > 1:                                    # a little resistance against folding
                    self.spring(row[-3], row[-1], stiffness=stiffness * 0.08)
                if j > 1:
                    self.spring(ids[-2][i], row[-1], stiffness=stiffness * 0.08)
            ids.append(row)
        return ids

    def push(self, fx, fy, fz):
        """Kraft auf alle Teilchen für den nächsten Schritt, z. B. Wind."""
        self._forces.append((float(fx), float(fy), float(fz)))
        return self

    def wind(self, f):
        """Wind als Funktion (x, y, z) → (fx, fy, fz) für den nächsten Schritt."""
        self._forces.append(f)
        return self

    def step(self, n=1):
        """n Zeitschritte rechnen."""
        keep = 1 - self.drag
        for _ in range(int(n)):
            forces, self._forces = self._forces, []
            gx, gy, gz = self.gravity
            for f in forces:
                if not callable(f):
                    gx, gy, gz = gx + f[0], gy + f[1], gz + f[2]
            winds = [f for f in forces if callable(f)]
            for p, o, held in zip(self.points, self._old, self.pinned):
                if held:
                    continue
                ax, ay, az = gx, gy, gz
                for f in winds:
                    u, v, w = f(*p)
                    ax, ay, az = ax + u, ay + v, az + w
                x, y, z = p
                p[0], p[1], p[2] = x + (x - o[0]) * keep + ax, y + (y - o[1]) * keep + ay, z + (z - o[2]) * keep + az
                o[0], o[1], o[2] = x, y, z
            pts, held = self.points, self.pinned
            for _ in range(self.iterations):
                for a, b, length, stiff in self.springs:
                    p, q = pts[a], pts[b]
                    dx, dy, dz = q[0] - p[0], q[1] - p[1], q[2] - p[2]
                    d = math.sqrt(dx * dx + dy * dy + dz * dz) or 1e-9
                    free = (not held[a]) + (not held[b])
                    if not free:
                        continue
                    k = (d - length) / d * stiff / free
                    if not held[a]:
                        p[0], p[1], p[2] = p[0] + dx * k, p[1] + dy * k, p[2] + dz * k
                    if not held[b]:
                        q[0], q[1], q[2] = q[0] - dx * k, q[1] - dy * k, q[2] - dz * k
                self._collide()
        return self

    def _collide(self):
        rub = self.friction / self.iterations
        for p, o, held in zip(self.points, self._old, self.pinned):
            if held:
                continue
            hit = False
            for cx, cy, cz, r in self.spheres:
                dx, dy, dz = p[0] - cx, p[1] - cy, p[2] - cz
                d = math.sqrt(dx * dx + dy * dy + dz * dz)
                if d < r:
                    k = r / d if d > 1e-9 else 0.0
                    p[0], p[1], p[2] = cx + dx * k, cy + dy * k if k else cy - r, cz + dz * k
                    hit = True
            if self.floor is not None and p[1] > self.floor:
                p[1], hit = self.floor, True
            if hit:                                          # friction: the old place moves towards the new one
                for i in range(3):
                    o[i] += (p[i] - o[i]) * rub

    def mesh(self):
        """Alle Tücher als (punkte, flächen) für mesh()."""
        return [tuple(p) for p in self.points], [f[:] for f in self.faces]

    @property
    def lines(self):
        """Federn als Paare (punkt, punkt), z. B. für line3d(*a, *b)."""
        return [(tuple(self.points[a]), tuple(self.points[b])) for a, b, *_ in self.springs]
