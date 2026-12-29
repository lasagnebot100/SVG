"""From a sketch and a few options to a job – shared by the command line, the server and the browser.

Options (all optional), as they come from the command line or as JSON from the Studio:

    device      key of a profile ("axidraw-a3") or a settings file ("mein-plotter.json")
    machine     changes to the profile: {"width": 420, "height": 300, "draw_speed": 30, "pen_down": 25 …}
    rotate      true / false; missing = only if the sheet does not fit otherwise
    offset      [x, y] in mm · only: [1, 3] = numbers of the pens
    pens        pen_width, fill, fill_spacing, fill_angle, fills, text_font, hidden_lines, pens (see to_plotter)
                pen_set: a set from sketch/pens.py gives the pen width; set_colors: true = only the colours of this set
    light_first true = brightest pen first · marks: true = registration crosses · repeat: 2 = every line there and back
    first_line  go on at this line of the first pen
    laser       cut, score, cut_all, engrave, kerf, line_distance, text_font and for every operation
                {"schneiden": {"power": 80, "speed": 5, "passes": 2}}
"""
from __future__ import annotations

import json
from pathlib import Path

from ..core import Drawing
from . import MachineError
from .job import Job, build_job
from .profiles import MACHINES, Machine, profile

PEN_OPTIONS = ("pen_width", "fill", "fill_spacing", "fill_angle", "fills", "text_font", "hidden_lines", "outline_fills",
               "pens", "pen_colors")
LASER_OPTIONS = ("cut", "score", "cut_all", "engrave", "kerf", "text_font")
OPERATIONS = ("gravieren", "ritzen", "schneiden")


def read_machine_file(path: str | Path) -> tuple[str, dict]:
    """A settings file for one's own machine: {"basis": "grbl-servo", "title": "Mein Plotter", "width": 420, …}."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))      # Windows editors add a BOM
    except OSError as exc:
        raise MachineError(f"Die Gerätedatei {path} lässt sich nicht lesen: {exc.strerror or exc}") from None
    except ValueError as exc:
        raise MachineError(f"Die Gerätedatei {path} ist kein gültiges JSON: {exc}") from None
    if not isinstance(data, dict) or data.get("basis") not in MACHINES:
        raise MachineError(f"In der Gerätedatei {path} fehlt „basis“ mit einem dieser Geräte: {', '.join(MACHINES)}")
    return data.pop("basis"), data


def machine_for(options: dict, files: bool = True) -> Machine:
    """files=False: only built-in profiles (requests over the network must not read files)."""
    device, changes = str(options.get("device") or "axidraw-a4"), {}
    if device.lower().endswith(".json") and files:
        device, changes = read_machine_file(device)
    extra = options.get("machine") or {}
    if not isinstance(extra, dict):
        raise MachineError("Die Geräte-Einstellungen („machine“) müssen ein Objekt sein")
    return profile(device, **{**changes, **{k: v for k, v in extra.items() if v is not None}})


def drawing_for(sk, tool: str, options: dict) -> tuple[Drawing, dict]:
    """The strokes of a sketch for a pen plotter or a laser, and the settings per layer."""
    if tool == "laser":
        from ..sketch.laser import laser_drawing, plan_laser
        o = options.get("laser") or {}
        plan = plan_laser(sk, **{k: o[k] for k in LASER_OPTIONS if o.get(k) is not None})
        d, names = laser_drawing(plan, float(o.get("line_distance") or 0.15))
        return d, {n: {"name": name} for n, name in names.items()}
    from ..sketch.export import to_plotter
    o = dict(options.get("pens") or {})
    if o.get("pen_set"):
        from ..sketch.pens import pen_set
        try:
            kit = pen_set(str(o["pen_set"]))
        except ValueError as exc:
            raise MachineError(str(exc)) from None
        o["pen_width"] = o.get("pen_width") or kit.width
        if o.get("set_colors"):
            o["pen_colors"] = [c for _n, c in kit.colors]
    return to_plotter(sk, **{k: o[k] for k in PEN_OPTIONS if o.get(k) is not None}), {}


def job_for(d: Drawing, settings: dict, machine: Machine, options: dict, title: str = "plotart") -> Job:
    settings = {int(k): dict(v) for k, v in settings.items()}
    laser = options.get("laser") or {}
    unknown = [k for k in laser if k not in (*LASER_OPTIONS, *OPERATIONS, "line_distance")]
    if unknown:
        raise MachineError(f"Unbekannte Laser-Einstellung: {', '.join(unknown)}")
    if machine.tool == "laser":
        for s in settings.values():
            for k, v in (laser.get(s.get("name")) or {}).items():
                if k not in ("power", "speed", "passes") or isinstance(v, bool) or not isinstance(v, (int, float)):
                    raise MachineError(f"Laser, {s['name']}: power, speed und passes müssen Zahlen sein")
                s[k] = v
    first, repeat = (1 if options.get(k) is None else options[k] for k in ("first_line", "repeat"))
    offset = options.get("offset") or (0, 0)
    try:
        offset = (float(offset[0]), float(offset[1]))
        only = None if options.get("only") is None else [int(n) for n in options["only"]]
    except (TypeError, ValueError, IndexError):
        raise MachineError("Verschiebung oder Stiftauswahl ist ungültig") from None
    return build_job(d, machine, options.get("rotate"), offset, only, settings, title,
                     bool(options.get("light_first")), bool(options.get("marks")), repeat, first)


def sketch_job(sk, options: dict, title: str = "plotart", files: bool = True) -> Job:
    m = machine_for(options, files)
    d, settings = drawing_for(sk, m.tool, options)
    return job_for(d, settings, m, options, title)


# ------------------------------------------------------- between the sketch process and the server
def drawing_to_json(d: Drawing) -> dict:
    return {"width": d.width, "height": d.height, "pen_width": d.pen_width,
            "colors": {str(k): v for k, v in d.colors.items()}, "paper": d.meta.get("paper"),
            "layers": {str(k): [[c for p in path for c in p] for path in paths] for k, paths in d.layers.items()}}


def drawing_from_json(data: dict) -> Drawing:
    d = Drawing(data["width"], data["height"], margin=0, pen_width=data["pen_width"])
    if data.get("paper"):
        d.meta["paper"] = str(data["paper"])
    d.colors = {int(k): str(v) for k, v in data["colors"].items()}
    for k, paths in data["layers"].items():
        d.layers[int(k)] = [list(zip(p[::2], p[1::2])) for p in paths]
    return d
