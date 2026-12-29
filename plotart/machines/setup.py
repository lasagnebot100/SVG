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
    order       [3, 1, 2] = numbers of the pens in the order of drawing
    pen_settings {"2": {"name": "Gelstift weiß", "color": "#ffffff", "speed": 20, "down": 25, "repeat": 2, "with": 1}}
    sheet       paper, margin, drawing area: see prepare.sheet_for · tidy: see prepare.tidy
    source      {"kind": "svg", "text": "<svg …"} draws a file instead of the sketch
                {"kind": "pixel", "spacing", "levels", "bend", "color"} turns its picture into lines (an approximation)
    test        "massstab" | "breite" | "tempo" | "hoehe": a test sheet instead (testsheet.py)
    laser       cut, score, cut_all, engrave, kerf, line_distance, text_font and for every operation
                {"schneiden": {"power": 80, "speed": 5, "passes": 2}}
"""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from ..core import Drawing
from . import MachineError, prepare
from .job import Job, build_job
from .profiles import MACHINES, Machine, profile

PEN_OPTIONS = ("pen_width", "fill", "fill_spacing", "fill_angle", "fills", "text_font", "hidden_lines", "outline_fills",
               "pens", "pen_colors", "by_layer", "in_order")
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
    pens = {k: o[k] for k in PEN_OPTIONS if o.get(k) is not None}
    sheet, tidy, source = (options.get(k) or {} for k in ("sheet", "tidy", "source"))
    if not all(isinstance(v, dict) for v in (sheet, tidy, source)):
        raise MachineError("„sheet“, „tidy“ und „source“ müssen Objekte sein")
    width = float(pens.get("pen_width") or 0.45)
    if options.get("test"):
        from .testsheet import test_sheet
        f = 1.0 if sk.unit == "mm" else 25.4 / 96
        s = prepare.sheet_for(sheet, sk.width * f, sk.height * f, sk.unit == "mm")
        return test_sheet(str(options["test"]), s["width"], s["height"], width)
    own = sk.unit == "mm" and source.get("kind") != "svg"      # an SVG rarely knows its size on paper
    notes = []
    if source.get("kind") == "svg":
        sk = prepare.from_svg(str(source.get("text") or ""))
    elif source.get("kind") == "pixel":
        sk = prepare.from_pixels(sk, source, width)
        notes.append(prepare.finding("hinweis", "annaeherung", "Annäherung: Die Linien sind aus den Pixeln des Bilds berechnet, "
                                     "nicht aus den Formen des Werks."))
    elif source:
        raise MachineError("Unbekannte Quelle. Möglich: svg, pixel")
    if not (sheet or tidy):                        # just the sketch as it is
        d = to_plotter(sk, **pens)
        d.report = {"findings": notes + prepare.check_work(sk, pens, width)}
        return d, {n: {"name": v} for n, v in d.names.items()}
    return _on_paper(sk, pens, sheet, tidy, notes, width, own)


def _on_paper(sk, pens: dict, options: dict, tidy: dict, notes: list, width: float, own: bool) -> tuple[Drawing, dict]:
    """The work placed on a sheet with margins, in tidy lines, with a report about both."""
    from ..sketch.export import to_plotter
    f = 1.0 if sk.unit == "mm" else 25.4 / 96
    sheet = prepare.sheet_for(options, sk.width * f, sk.height * f, own)
    box = (0.0, 0.0, sk.width * f, sk.height * f)
    if sheet["fit"] == "zeichnung":                # first without fillings, only to see how far the lines reach
        rough = to_plotter(sk, **{k: v for k, v in pens.items() if k not in ("fill", "fills", "hidden_lines")}, optimize=False)
        box = prepare.bounds(rough) or box
    s, dx, dy = prepare.place(sheet, box)
    keep = tidy.get("order") == "werk"
    d = to_plotter(sk, **pens, scale=s, clip=False, optimize=False)
    prepare.clip(d, (0, 0, sk.width * f * s, sk.height * f * s))              # the canvas cuts, as on the screen
    d.width, d.height = sheet["width"], sheet["height"]
    d.layers = {n: [[(x + dx, y + dy) for x, y in p] for p in paths] for n, paths in d.layers.items()}
    cut = prepare.clip(d, sheet["area"])
    d.layers = {n: paths for n, paths in d.layers.items() if paths}
    if len(d.layers) > prepare.PENS_MANY and not (keep or any(pens.get(k) for k in ("pens", "pen_colors", "by_layer", "in_order"))):
        from ..sketch.export import _share_pens
        notes.append(prepare.finding("hinweis", "farben", f"{len(d.layers)} Farben im Werk, zusammengelegt auf {prepare.PENS_AUTO} Stifte.",
                                     "Unter „Stifte“ die Anzahl selbst festlegen."))
        _share_pens(d, prepare.PENS_AUTO)
    if len(d.layers) > prepare.PASSES_MAX:
        raise MachineError(f"Das wären {len(d.layers)} Stiftdurchgänge. " + ("Bitte „Reihenfolge der Farben wie im Werk“ ausschalten oder "
                           if pens.get("in_order") else "Bitte ") + "ähnliche Farben auf wenige Stifte zusammenlegen (Stifte höchstens)")
    saved = prepare.tidy(d, {**tidy, "order": "werk" if keep else "kurz"})
    d.report = {"findings": notes + prepare.check_work(sk, pens, width) + prepare.check_lines(d, cut, sheet), "saved": saved,
                "sheet": {k: sheet[k] for k in ("name", "width", "height", "margin", "area")} | {"scale": round(s * 100, 1)}}
    return d, {n: {"name": v} for n, v in d.names.items()}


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
        order = [int(n) for n in options.get("order") or ()]
        pens = {int(k): v for k, v in (options.get("pen_settings") or {}).items()}
    except (TypeError, ValueError, IndexError, AttributeError):
        raise MachineError("Verschiebung oder Stiftauswahl ist ungültig") from None
    return build_job(d, machine, options.get("rotate"), offset, only, settings, title,
                     bool(options.get("light_first")), bool(options.get("marks")), repeat, first, order, pens)


def pen_drawing(d: Drawing, settings: dict, machine: Machine, options: dict) -> Drawing:
    """The sheet as a file: pens in order, with their names and colours, whatever machine it is for."""
    table = replace(machine, width=1e6, height=1e6, origin="oben")
    job = job_for(d, settings, table, {**options, "rotate": False, "offset": None, "first_line": None})
    out = Drawing(d.width, d.height, margin=0, pen_width=d.pen_width)
    out.meta = dict(d.meta)
    out.colors = {i: la.color for i, la in enumerate(job.layers, 1)}
    out.names = {i: la.name for i, la in enumerate(job.layers, 1)}
    out.layers = {i: la.paths for i, la in enumerate(job.layers, 1)}
    return out


def sketch_job(sk, options: dict, title: str = "plotart", files: bool = True) -> Job:
    m = machine_for(options, files)
    d, settings = drawing_for(sk, m.tool, options)
    return job_for(d, settings, m, options, title)


# ------------------------------------------------------- between the sketch process and the server
def drawing_to_json(d: Drawing) -> dict:
    return {"width": d.width, "height": d.height, "pen_width": d.pen_width,
            "colors": {str(k): v for k, v in d.colors.items()}, "names": {str(k): v for k, v in d.names.items()},
            "paper": d.meta.get("paper"), "report": d.report,
            "layers": {str(k): [[c for p in path for c in p] for path in paths] for k, paths in d.layers.items()}}


def drawing_from_json(data: dict) -> Drawing:
    d = Drawing(data["width"], data["height"], margin=0, pen_width=data["pen_width"])
    if data.get("paper"):
        d.meta["paper"] = str(data["paper"])
    d.report = dict(data.get("report") or {})
    d.colors = {int(k): str(v) for k, v in data["colors"].items()}
    d.names = {int(k): str(v) for k, v in (data.get("names") or {}).items()}
    for k, paths in data["layers"].items():
        d.layers[int(k)] = [list(zip(p[::2], p[1::2])) for p in paths]
    return d
