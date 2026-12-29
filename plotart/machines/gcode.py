"""G-code (GRBL dialect) for pen plotters and lasers – as a file or line by line for the driver."""
from __future__ import annotations

from .job import Job, Layer


def num(v: float) -> str:
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def feed(speed: float) -> str:
    return "F" + num(speed * 60)                       # mm/s → mm/min


def pen_lines(job: Job, down: bool, layer: Layer | None = None) -> list[str]:
    """Lift or lower the pen and wait until it has settled."""
    m = job.machine
    v = job.down(layer) if down else m.pen_up
    if m.pen_mode == "z":
        move = f"G1 Z{num(v)} F3000" if m.protocol == "drawcore" else f"G0 Z{num(v)}"
    elif v <= 0:
        move = "M5"
    else:
        move = f"M3 S{num(v)}"
    return [move, f"G4 P{num(m.pen_time)}"] if m.pen_time > 0 else [move]


def laser_on(job: Job, layer: Layer, s_max: float) -> str:
    """M4 = power follows the speed, and the beam is off whenever the head stands still."""
    return f"M4 S{num(s_max * job.power(layer) / 100)}"


def header(job: Job) -> list[str]:
    # G92: wherever the head stands now is the zero point
    first = ["M5"] if job.machine.tool == "laser" else []
    return first + ["G21", "G90", "G94", "G17", "G92 X0 Y0"]


def footer() -> list[str]:
    return ["G92.1"]


def travel(job: Job, p, laser: bool) -> str:
    x, y = job.to_machine(*p)
    if laser:                                           # G0 always switches the beam off
        return f"G0 X{num(x)} Y{num(y)}"
    return f"G1 X{num(x)} Y{num(y)} {feed(job.machine.travel_speed)}"


def draw(job: Job, layer: Layer, p) -> str:
    x, y = job.to_machine(*p)
    return f"G1 X{num(x)} Y{num(y)} {feed(job.speed(layer))}"


def to_gcode(job: Job, s_max: float = 1000.0) -> str:
    """The whole job as a file. Pen changes are M0 (program pause); s_max is GRBL's setting $30."""
    laser = job.machine.tool == "laser"
    out = [f"; plotart - {_comment(job.title)}", f"; {_comment(job.machine.title)}",
           f"; {job.width:g} x {job.height:g} mm, ca. {_comment(str(job.summary()['time']))}",
           "; Nullpunkt = Position des Kopfs beim Start"]
    if laser:
        out += ["; ACHTUNG Laser: nur mit $32=1 (Laser-Modus) starten, nie unbeaufsichtigt laufen lassen",
                f"; S-Werte fuer $30={num(s_max)}"]
    out += header(job)
    if not laser:
        out += pen_lines(job, False)
    for i, la in enumerate(job.layers):
        out.append(f"; --- {_comment(la.name)} {la.color}, {len(la.paths)} Linien")
        if i and not laser and la.change:
            out.append("M0")
        if laser:
            out.append("M5")
            out.append(laser_on(job, la, s_max))
        for draws, pts in job.moves(la):
            if not draws:
                out.append(travel(job, pts[-1], laser))
                continue
            if not laser:
                out += pen_lines(job, True, la)
            out += [draw(job, la, p) for p in pts[1:]]
            if not laser:
                out += pen_lines(job, False)
        if laser:
            out.append("M5")
        out.append("G0 X0 Y0" if laser else f"G1 X0 Y0 {feed(job.machine.travel_speed)}")
    out += footer() + ["M2"]
    return "\n".join(out) + "\n"


def _comment(text: str) -> str:
    """Comments must stay on one line; machines only read ASCII safely."""
    table = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss", "–": "-"})
    return "".join(c if 32 <= ord(c) < 127 and c not in "();" else " " for c in str(text).translate(table))
