"""Machine profiles: work area in mm, speeds in mm/s, acceleration in mm/s².

The values are cautious starting points from the published specifications and the firmware
documentation; none of them has been checked on real hardware by plotart. Everything can be changed
per call: profile("axidraw-a3", draw_speed=40, pen_down=25).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields, replace

from . import MachineError


@dataclass(frozen=True)
class Machine:
    key: str
    title: str
    protocol: str                  # ebb | drawcore | grbl
    width: float                   # work area in mm, x × y as the machine sees it
    height: float
    tool: str = "stift"            # stift | laser
    # where the zero point is, and so in which direction y runs:
    #   "oben"  = back/top left, y counts down like on paper
    #   "oben-negativ" = the same corner, but y becomes negative towards the front (iDraw)
    #   "unten" = front/bottom left, y counts up (usual for GRBL)
    origin: str = "oben"
    draw_speed: float = 40.0
    travel_speed: float = 100.0
    accel: float = 800.0
    pen_mode: str = "servo"        # servo (EBB: percent, GRBL: M3 S…) | z (G1 Z…)
    pen_up: float = 60.0
    pen_down: float = 30.0
    pen_time: float = 0.25         # seconds per lift or drop, including settling
    baud: int = 115200
    laser_power: float = 0.0       # percent; the user must choose it, there is no safe default
    laser_passes: int = 1

    def to_json(self) -> dict:
        return asdict(self)


MACHINES: dict[str, Machine] = {m.key: m for m in (
    Machine("axidraw-a4", "AxiDraw V3 / SE A4", "ebb", 300, 218, baud=9600),
    Machine("axidraw-a3", "AxiDraw V3 A3 / SE A3", "ebb", 430, 297, baud=9600),
    Machine("axidraw-a2", "AxiDraw SE A2", "ebb", 594, 432, baud=9600),
    Machine("axidraw-a1", "AxiDraw SE A1", "ebb", 864, 594, baud=9600),
    Machine("axidraw-xlx", "AxiDraw V3 XLX", "ebb", 595, 218, baud=9600),
    Machine("axidraw-mini", "AxiDraw MiniKit", "ebb", 160, 101, baud=9600),
    Machine("idraw-a4", "iDraw 2.0 / H A4 (DrawCore)", "drawcore", 210, 297, origin="oben-negativ",
            pen_mode="z", pen_up=0, pen_down=5),
    Machine("idraw-a3", "iDraw 2.0 / H A3 (DrawCore)", "drawcore", 290, 420, origin="oben-negativ",
            pen_mode="z", pen_up=0, pen_down=5),
    Machine("grbl-stift", "Plotter mit GRBL, Stift über Z-Achse", "grbl", 300, 200, origin="unten",
            draw_speed=30, travel_speed=60, accel=300, pen_mode="z", pen_up=5, pen_down=0, pen_time=0.4),
    Machine("grbl-servo", "Plotter mit GRBL, Stift über Servo (M3 S…)", "grbl", 300, 200, origin="unten",
            draw_speed=30, travel_speed=60, accel=300, pen_mode="servo", pen_up=0, pen_down=500, pen_time=0.3),
    Machine("grbl-laser", "Laser mit GRBL 1.1", "grbl", 400, 400, tool="laser", origin="unten",
            draw_speed=10, travel_speed=50, accel=300, pen_mode="laser", pen_time=0.0),
)}
ORIGINS = ("oben", "oben-negativ", "unten")
EBB_STEPS_PER_MM = 80.0            # 2032 steps per inch at 1/16 microstepping
EBB_MAX_STEP_RATE = 25000.0        # per motor, limit of the firmware


def profile(key: str, **changes) -> Machine:
    """A machine by name, with some values replaced (None = keep the default)."""
    if key not in MACHINES:
        raise MachineError(f"Unbekanntes Gerät {key!r}. Möglich: {', '.join(MACHINES)}")
    known = {f.name for f in fields(Machine)} - {"key", "protocol", "tool"}
    changes = {k: v for k, v in changes.items() if v is not None}
    if set(changes) - known:
        raise MachineError(f"Unbekannte Geräte-Einstellung: {', '.join(sorted(set(changes) - known))}")
    m = replace(MACHINES[key], **changes)
    check(m)
    return m


def check(m: Machine) -> None:
    def number(name, lo, hi, what):
        v = getattr(m, name)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:   # NaN fails as well
            raise MachineError(f"{what} muss zwischen {lo:g} und {hi:g} liegen (ist {v!r})")

    number("width", 10, 5000, "Die Arbeitsbreite in mm")
    number("height", 10, 5000, "Die Arbeitshöhe in mm")
    number("draw_speed", 0.1, 500, "Die Zeichengeschwindigkeit in mm/s")
    number("travel_speed", 0.1, 500, "Das Tempo der Leerfahrten in mm/s")
    number("accel", 10, 20000, "Die Beschleunigung in mm/s²")
    number("pen_time", 0, 10, "Die Zeit für Heben und Senken in s")
    if m.origin not in ORIGINS:
        raise MachineError(f"Unbekannter Nullpunkt {m.origin!r}. Möglich: {', '.join(ORIGINS)}")
    if m.pen_mode not in ("servo", "z", "laser") or (m.pen_mode == "laser") != (m.tool == "laser"):
        raise MachineError(f"Die Stiftsteuerung {m.pen_mode!r} passt nicht zu diesem Gerät")
    if m.protocol == "ebb":
        if m.pen_mode != "servo" or m.origin != "oben":
            raise MachineError("AxiDraw-Geräte haben einen Stift-Servo und den Nullpunkt oben links")
        number("pen_up", 0, 100, "Die Stifthöhe oben in Prozent")
        number("pen_down", 0, 100, "Die Stifthöhe unten in Prozent")
    elif m.tool == "stift":
        number("pen_up", -100, 10000, "Der Wert für Stift oben")
        number("pen_down", -100, 10000, "Der Wert für Stift unten")
    if m.tool == "stift" and m.pen_up == m.pen_down:
        raise MachineError("Stift oben und Stift unten sind gleich, der Stift würde sich nie heben")
    if m.tool == "laser":
        number("laser_power", 0, 100, "Die Laserleistung in Prozent")
        number("laser_passes", 1, 50, "Die Anzahl der Durchgänge")
