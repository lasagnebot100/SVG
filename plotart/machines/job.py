"""A drawing placed on a machine: strokes in order, checked against the work area, with exact times."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from ..core import Drawing
from . import MachineError
from .motion import Plan, clean
from .profiles import EBB_MAX_STEP_RATE, EBB_STEPS_PER_MM, Machine

DOT = 0.05               # mm; a single point becomes a tiny stroke
EPS = 0.01               # mm; tolerated beyond the edge of the work area (rounding)


@dataclass
class Layer:
    """Everything drawn with one pen (or one laser setting)."""
    name: str
    color: str
    paths: list                      # paper coordinates in mm: x to the right, y down
    power: float | None = None       # laser: percent, None = value of the machine
    speed: float | None = None       # mm/s, None = value of the machine
    passes: int | None = None
    number: int = 0                  # number of the pen in the drawing, whatever the order
    first: int = 0                   # strokes left out at the start, because they are already on the paper
    draw_mm: float = 0.0
    travel_mm: float = 0.0
    seconds: float = 0.0


@dataclass
class Job:
    machine: Machine
    width: float                     # paper as it lies on the machine
    height: float
    layers: list[Layer]
    title: str = "plotart"
    rotated: bool = False
    pen_width: float = 0.45
    paper: str = "#ffffff"
    warnings: list[str] = field(default_factory=list)

    # ------------------------------------------------------------- figures
    @property
    def seconds(self) -> float:
        """Without the time a person needs to change pens."""
        return sum(la.seconds for la in self.layers)

    def speed(self, layer: Layer) -> float:
        return layer.speed or self.machine.draw_speed

    def passes(self, layer: Layer) -> int:
        return int(layer.passes or self.machine.laser_passes) if self.machine.tool == "laser" else 1

    def power(self, layer: Layer) -> float:
        return self.machine.laser_power if layer.power is None else layer.power

    def bounds(self) -> tuple[float, float, float, float]:
        pts = [p for la in self.layers for path in la.paths for p in path]
        return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))

    def summary(self) -> dict:
        return {"machine": self.machine.key, "machine_title": self.machine.title, "tool": self.machine.tool,
                "width": round(self.width, 2), "height": round(self.height, 2), "rotated": self.rotated,
                "pen_width": self.pen_width, "paper": self.paper,
                "seconds": round(self.seconds, 1), "time": clock(self.seconds), "warnings": list(self.warnings),
                "bounds": [round(v, 2) for v in self.bounds()],
                "layers": [{"name": la.name, "number": la.number, "color": la.color, "paths": len(la.paths),
                            "draw_mm": round(la.draw_mm, 1), "travel_mm": round(la.travel_mm, 1),
                            "seconds": round(la.seconds, 1), "time": clock(la.seconds),
                            **({"power": self.power(la), "speed": self.speed(la), "passes": self.passes(la)}
                               if self.machine.tool == "laser" else {})} for la in self.layers]}

    # ------------------------------------------------------------- the way of the tool
    @property
    def zero(self) -> tuple[float, float]:
        """The zero point of the machine in paper coordinates."""
        return (0.0, self.height) if self.machine.origin == "unten" else (0.0, 0.0)

    def moves(self, layer: Layer):
        """(draws, points, layer) in order: travel to a stroke, the stroke, …; ends at the last stroke."""
        pos = self.zero
        for path in layer.paths:
            for _ in range(self.passes(layer)):
                if math.dist(pos, path[0]) > 1e-6:
                    yield False, [pos, path[0]]
                yield True, path
                pos = path[-1]

    def measure(self):
        """Fill in lengths and times. Every pen starts and ends at the zero point."""
        m = self.machine
        for la in self.layers:
            la.draw_mm = la.travel_mm = la.seconds = 0.0
            pos = self.zero
            for draws, pts in self.moves(la):
                plan = Plan(pts, self.speed(la) if draws else m.travel_speed, m.accel)
                la.seconds += plan.seconds + (2 * m.pen_time if draws else 0)
                if draws:
                    la.draw_mm += plan.length
                else:
                    la.travel_mm += plan.length
                pos = pts[-1]
            home = Plan([pos, self.zero], m.travel_speed, m.accel)
            la.travel_mm += home.length
            la.seconds += home.seconds

    def timeline(self, max_points: int = 200_000) -> dict:
        """The job as a film: every move with start time, duration and points (for the simulation)."""
        m, t, out, points = self.machine, 0.0, [], 0
        for i, la in enumerate(self.layers):
            pos = self.zero
            for draws, pts in self.moves(la):
                if draws:
                    t += m.pen_time
                plan = Plan(pts, self.speed(la) if draws else m.travel_speed, m.accel)
                out.append({"t": round(t, 3), "d": round(plan.seconds, 3), "pen": int(draws), "layer": i,
                            "p": [round(c, 2) for p in pts for c in p]})
                points += len(pts)
                t += plan.seconds + (m.pen_time if draws else 0)
                pos = pts[-1]
            if math.dist(pos, self.zero) > 1e-6:
                d = Plan([pos, self.zero], m.travel_speed, m.accel).seconds
                out.append({"t": round(t, 3), "d": round(d, 3), "pen": 0, "layer": i,
                            "p": [round(c, 2) for c in (*pos, *self.zero)]})
                t += d
        if points > max_points:
            raise MachineError(f"Die Zeichnung hat {points} Punkte, die Simulation schafft höchstens {max_points}")
        return {**self.summary(), "zero": list(self.zero), "moves": out}

    def to_machine(self, x: float, y: float) -> tuple[float, float]:
        """Paper → machine coordinates, measured from the zero point."""
        if self.machine.origin == "unten":
            return x, self.height - y
        return (x, -y) if self.machine.origin == "oben-negativ" else (x, y)


def clock(seconds: float) -> str:
    s = int(round(seconds))
    if s < 60:
        return f"{s} s"
    if s < 3600:
        return f"{s // 60} min {s % 60:02d} s"
    return f"{s // 3600} h {s % 3600 // 60:02d} min"


def _again(path, times: int) -> list:
    """The same line several times without lifting the pen: rings go round again, open lines there and back."""
    out, way = list(path), list(path)
    for _ in range(times - 1):
        way = way if math.dist(path[0], path[-1]) < 1e-6 else way[::-1]
        out += way[1:]
    return out


def _rotate(paths, height):
    """90° clockwise: a portrait sheet lies on a landscape machine."""
    return [[(height - y, x) for x, y in p] for p in paths]


def light(color: str) -> float:
    """Brightness of a colour "#rrggbb", 0 … 1."""
    return sum(w * int(color[i:i + 2], 16) for w, i in ((0.2126, 1), (0.7152, 3), (0.0722, 5))) / 255


def _crosses(w: float, h: float, box) -> list:
    """Registration crosses in the four corners of the drawing, just outside of it where the sheet allows."""
    x0, y0, x1, y1 = box
    r, gap = 2.0, 4.0
    left, right = max(r + 1, x0 - gap), min(w - r - 1, x1 + gap)
    top, bottom = max(r + 1, y0 - gap), min(h - r - 1, y1 + gap)
    return [line for x, y in ((left, top), (right, top), (right, bottom), (left, bottom))
            for line in ([(x - r, y), (x + r, y)], [(x, y - r), (x, y + r)])]


SOAK_CELL, SOAK_LIMIT = 2.0, 3.0      # mm; how many full coats of ink the paper takes in one place


def _soaked(layers, pen_width: float) -> tuple[float, float, float] | None:
    """The place with the most ink, if it is too much for ordinary paper: (coats, x, y)."""
    ink: dict[tuple[int, int], float] = {}
    for la in layers:
        for path in la.paths:
            for a, b in zip(path, path[1:]):
                d = math.dist(a, b)
                n = max(1, math.ceil(d / (SOAK_CELL / 2)))
                for k in range(n):
                    t = (k + 0.5) / n
                    cell = (int((a[0] + (b[0] - a[0]) * t) // SOAK_CELL), int((a[1] + (b[1] - a[1]) * t) // SOAK_CELL))
                    ink[cell] = ink.get(cell, 0.0) + d / n
    if not ink:
        return None
    cell, most = max(ink.items(), key=lambda kv: kv[1])
    coats = most * pen_width / SOAK_CELL ** 2
    return (coats, (cell[0] + 0.5) * SOAK_CELL, (cell[1] + 0.5) * SOAK_CELL) if coats > SOAK_LIMIT else None


def build_job(d: Drawing, machine: Machine, rotate: bool | None = None, offset=(0.0, 0.0), only=None,
              settings: dict | None = None, title: str = "plotart", light_first: bool = False, marks: bool = False,
              repeat: int = 1, first_line: int = 1) -> Job:
    """Drawing (mm) → Job. rotate: None = only if the sheet does not fit otherwise; offset: sheet on the table.

    only: numbers of the pens to draw (1 = first). settings: {layer number: {"power", "speed", "passes"}}.
    light_first: begin with the brightest pen, so that its tip never picks up dark ink. marks: every pen draws
    registration crosses in the corners. repeat: every line there and back again (covers better with gel pens).
    first_line: go on at this line of the first pen, e.g. after a stop; the lines before are left out.
    Raises MachineError if anything would lie outside the work area – nothing is cut off silently.
    """
    numbers = [n for n in sorted(d.layers) if d.layers[n]]
    if only is not None:
        missing = [n for n in only if n not in numbers]
        if missing:
            raise MachineError(f"Stift {', '.join(map(str, missing))} gibt es nicht. Vorhanden: "
                               + (", ".join(map(str, numbers)) or "keiner"))
        numbers = [n for n in numbers if n in only]
    pen = machine.tool == "stift"
    if isinstance(repeat, bool) or not isinstance(repeat, int) or not 1 <= repeat <= 5:
        raise MachineError("Die Durchgänge je Linie müssen eine ganze Zahl von 1 bis 5 sein")
    if isinstance(first_line, bool) or not isinstance(first_line, int) or first_line < 1:
        raise MachineError("„Ab Linie“ muss eine ganze Zahl ab 1 sein")
    if light_first and pen:
        numbers.sort(key=lambda n: -light(d.colors.get(n, "#000000")))
    layers = []
    for n in numbers:
        paths = []
        for p in d.layers[n]:
            if not all(math.isfinite(c) for q in p for c in q):
                raise MachineError("Die Zeichnung enthält ungültige Koordinaten (nan oder unendlich)")
            q = clean(p)
            if len(q) == 1:
                q = [q[0], (q[0][0] + DOT, q[0][1])]
            if q:
                paths.append(q)
        if paths:
            s = dict((settings or {}).get(n) or {})
            name = s.pop("name", None) or f"{'Vorgang' if machine.tool == 'laser' else 'Stift'} {n}"
            layers.append(Layer(name, d.colors.get(n, "#000000"), paths, number=n, **s))
    if not layers:
        raise MachineError("Es gibt keine Linien zum Zeichnen. Bilder und Shader haben keine Linien; "
                           "Flächen brauchen einen Umriss oder eine Füllung")
    w, h = d.width, d.height
    if pen and marks:
        # around everything, not only the chosen pens: a second run must meet the crosses of the first
        pts = [q for n in d.layers for p in d.layers[n] for q in p]
        cross = _crosses(w, h, (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)))
        for la in layers:
            la.paths = [list(p) for p in cross] + la.paths
    if pen and first_line > 1:
        la = layers[0]
        if first_line > len(la.paths):
            raise MachineError(f"{la.name} hat nur {len(la.paths)} Linien, ab Linie {first_line} ist nichts mehr zu zeichnen")
        la.paths, la.first = la.paths[first_line - 1:], first_line - 1
    if pen and repeat > 1:
        for la in layers:
            la.paths = [_again(p, repeat) for p in la.paths]
    if rotate is None:
        fits = w <= machine.width + EPS and h <= machine.height + EPS
        rotate = not fits and h <= machine.width + EPS and w <= machine.height + EPS
    if rotate:
        for la in layers:
            la.paths = _rotate(la.paths, h)
        w, h = h, w
    dx, dy = float(offset[0]), float(offset[1])                 # always away from the zero point
    if machine.origin == "unten":
        dy = -dy
    if not (math.isfinite(dx) and math.isfinite(dy)):
        raise MachineError("Die Verschiebung ist ungültig")
    if dx or dy:
        for la in layers:
            la.paths = [[(x + dx, y + dy) for x, y in p] for p in la.paths]
    job = Job(machine, w, h, layers, title, bool(rotate), d.pen_width, d.meta.get("paper") or "#ffffff")
    _check(job)
    soaked = _soaked(layers, d.pen_width) if pen else None
    if soaked:
        job.warnings.append(f"Viel Tinte: Bei ({soaked[1]:.0f}, {soaked[2]:.0f}) mm liegen etwa {soaked[0]:.0f} Schichten "
                            "übereinander. Dünnes Papier kann dort aufrauen oder reißen. Festeres Papier nehmen, "
                            "mehr Linienabstand oder einen feineren Stift.")
    job.measure()
    return job


def _check(job: Job) -> None:
    m = job.machine
    x0, y0, x1, y1 = job.bounds()
    if m.origin == "unten":                        # as the machine counts: from the bottom edge of the sheet
        y0, y1 = job.height - y1, job.height - y0
    if x0 < -EPS or y0 < -EPS or x1 > m.width + EPS or y1 > m.height + EPS:
        raise MachineError(f"Die Zeichnung passt nicht auf das Gerät: Sie reicht vom Nullpunkt gemessen von "
                           f"({x0:.1f}, {y0:.1f}) bis ({x1:.1f}, {y1:.1f}) mm, der Arbeitsbereich von „{m.title}“ "
                           f"ist {m.width:g} × {m.height:g} mm")
    if m.tool == "laser":
        for la in job.layers:
            if not 0 < job.power(la) <= 100:
                raise MachineError(f"{la.name}: Die Laserleistung fehlt. Bitte in Prozent angeben (mehr als 0, höchstens 100)")
            if not 0.1 <= job.speed(la) <= 500 or not 1 <= job.passes(la) <= 50:
                raise MachineError(f"{la.name}: Tempo (0,1 bis 500 mm/s) oder Durchgänge (1 bis 50) sind ungültig")
        job.warnings.append("Laser: nie unbeaufsichtigt laufen lassen, Schutzbrille für die Wellenlänge tragen, "
                            "Absaugung einschalten und Löschmittel bereithalten. Kein PVC oder Vinyl schneiden, "
                            "dabei entsteht giftiges und ätzendes Gas.")
    if m.protocol == "ebb":
        limit = EBB_MAX_STEP_RATE / EBB_STEPS_PER_MM / math.sqrt(2)      # one motor does all the work on diagonals
        if max(m.draw_speed, m.travel_speed) > limit:
            raise MachineError(f"Zu schnell für die AxiDraw-Platine: höchstens {limit:.0f} mm/s")
