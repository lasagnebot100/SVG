"""JSON-level interface shared by the local web server and the in-browser (Pyodide) app."""
from __future__ import annotations

import base64
import json

from .api import GLOBAL_PARAMS, new_seed, random_params, render
from .generators import REGISTRY
from .svg import to_svg


def schema() -> dict:
    return {
        "generators": [g.to_json() for g in REGISTRY.values()],
        "settings": [p.to_json() for p in GLOBAL_PARAMS],
    }


def render_request(req: dict):
    """Returns (drawing, svg) for a request {generator, params, seed, settings}."""
    d = render(req["generator"], req.get("params"), req.get("seed"), req.get("settings"))
    return d, to_svg(d)


def render_response(req: dict) -> dict:
    d, svg = render_request(req)
    return {"svg": svg, "stats": d.stats(), "seed": d.meta["seed"]}


def random_response(req: dict) -> dict:
    return {"params": random_params(req["generator"], new_seed()), "seed": new_seed()}


# ---------------------------------------------------------------------------- sketches
# Errors inside the user's sketch are returned as data ("sketch_error"), so the
# editor can mark the line; "error" is reserved for failures of the tool itself.

def _execute(req: dict):
    from .sketch import execute
    return execute(req.get("source", ""), req.get("params"), int(req.get("seed") or 1))


def sketch_run(req: dict) -> dict:
    from .sketch import run_sketch
    out = run_sketch(req.get("source", ""), req.get("params"), int(req.get("seed") or 1), inspect_calls=bool(req.get("inspect")))
    out["sketch_error"] = out.pop("error")
    return out


def sketch_plotter(req: dict) -> dict:
    from .sketch import to_plotter
    sk, log, err, _ = _execute(req)
    if err:
        return {"sketch_error": err}
    d = to_plotter(sk, pen_width=float(req.get("pen_width") or 0.45),
                   outline_fills=bool(req.get("outline_fills", True)),
                   hidden_lines=bool(req.get("hidden_lines")), fill=req.get("fill") or None,
                   fill_spacing=req.get("fill_spacing") or None, fill_angle=float(req.get("fill_angle", 45)),
                   fills=req.get("fills"), text_font=req.get("text_font") or None,
                   pens=req.get("pens") or None)
    return {"svg": to_svg(d), "stats": d.stats()}


def plot_options(req: dict) -> dict:
    """Everything a dialog for machines offers: devices, fill styles, single-line fonts, sets of pens."""
    from .machines.profiles import MACHINES
    from .sketch.fills import STYLES
    from .sketch.pens import PEN_SETS
    from .sketch.strokefont import fonts
    from .core import PAPER_SIZES
    from .machines.prepare import FITS
    from .machines.testsheet import SHEETS
    return {"machines": [m.to_json() for m in MACHINES.values()], "fills": STYLES, "fonts": fonts(),
            "papers": PAPER_SIZES, "fits": FITS, "tests": SHEETS,
            "pen_sets": [p.to_json() for p in PEN_SETS.values()]}


def sketch_plot(req: dict) -> dict:
    """Job for a machine: {"options": …} (see machines/setup.py), "format": summary | timeline | html | gcode | drawing | svg | svg-stifte."""
    from .machines import MachineError
    from .machines.gcode import to_gcode
    from .machines.player import player_html
    from .machines.setup import drawing_for, drawing_to_json, job_for, machine_for, pen_drawing
    sk, log, err, _ = _execute(req)
    if err:
        return {"sketch_error": err}
    options, fmt = req.get("options") or {}, req.get("format") or "summary"
    try:
        machine = machine_for(options, files=False)
        d, settings = drawing_for(sk, machine.tool, options)
        if fmt == "drawing":                       # the server builds the job itself, see web.py
            return {"drawing": drawing_to_json(d), "settings": settings}
        if fmt in ("svg", "svg-stifte"):
            sheet = pen_drawing(d, settings, machine, options)
            return {"svg": to_svg(sheet)} if fmt == "svg" else {"zip_base64": base64.b64encode(_svg_per_pen(sheet)).decode()}
        job = job_for(d, settings, machine, options, str(req.get("title") or "plotart"))
        out = {"summary": job.summary(),            # pens: all of the work, also those left out or drawn with another
               "pens": [{"number": n, "color": d.colors.get(n, "#000000"), "name": d.names.get(n, ""), "paths": len(d.layers[n])}
                        for n in sorted(d.layers) if d.layers[n]]}
        if fmt == "timeline":
            out["timeline"] = job.timeline()
        elif fmt == "html":
            out["html"] = player_html(job)
        elif fmt == "gcode":
            if machine.protocol == "ebb":
                return {"error": "AxiDraw-Geräte verstehen keinen G-Code"}
            out["gcode"] = to_gcode(job)
        return out
    except MachineError as exc:
        return {"error": str(exc)}


def _svg_per_pen(sheet) -> bytes:
    """One SVG per pen, all with the same sheet, so that they fit on top of each other."""
    import io
    import re
    import zipfile
    from .core import Drawing
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for n, paths in sheet.layers.items():
            d = Drawing(sheet.width, sheet.height, margin=0, pen_width=sheet.pen_width)
            d.layers, d.colors, d.names, d.meta = {n: paths}, {n: sheet.colors[n]}, {n: sheet.names[n]}, sheet.meta
            z.writestr(f"{n:02d}_{re.sub(r'[^0-9A-Za-zÄÖÜäöüß]+', '-', sheet.names[n]).strip('-') or 'Stift'}.svg", to_svg(d))
    return buf.getvalue()


def sketch_laser(req: dict) -> dict:
    """SVG for a laser cutter, or with "cutter": true for a cutting plotter. "options": keywords of the function."""
    from .sketch.laser import cutter_svg, laser_svg, plan_laser
    sk, log, err, _ = _execute(req)
    if err:
        return {"sketch_error": err}
    title, options = str(req.get("title") or "plotart"), dict(req.get("options") or {})
    if req.get("cutter"):
        svg, stats = cutter_svg(sk, title=title, **options)
        return {"svg": svg, "stats": stats}
    plan = plan_laser(sk, title=title, **options)
    return {"svg": laser_svg(plan), "stats": plan.stats()}


def sketch_stl(req: dict) -> dict:
    """STL for 3D printing (base64): the 3D shapes, or with "relief": true the picture as a relief."""
    from .sketch.stl import mesh_stl, relief_stl
    sk, log, err, _ = _execute(req)
    if err:
        return {"sketch_error": err}
    data, info = (relief_stl if req.get("relief") else mesh_stl)(sk, **(req.get("options") or {}))
    return {"stl_base64": base64.b64encode(data).decode(), "info": info}


def sketch_png(req: dict) -> dict:
    from .sketch import render_png
    sk, log, err, _ = _execute(req)
    if err:
        return {"sketch_error": err}
    png = render_png(sk, scale=req.get("scale"))
    return {"png_base64": base64.b64encode(png).decode()}


def print_preview(req: dict) -> dict:
    """The print as a picture, with sizes and checks (see prints/job.py)."""
    from .prints import PrintJobError
    from .prints.job import preview
    try:
        return preview(req)
    except PrintJobError as exc:
        return {"error": str(exc)}


def sketch_3d(req: dict) -> dict:
    """3D shapes of the sketch as .glb (default) or .obj + .mtl (base64)."""
    from .sketch.export3d import to_glb, to_obj
    sk, log, err, _ = _execute(req)
    if err:
        return {"sketch_error": err}
    if not sk.meshes3d:
        return {"error": "Die Skizze enthält keine 3D-Formen (box, sphere, …)."}
    scale = float(req.get("scale") or 0.01)
    if req.get("format") == "obj":
        obj, mtl = to_obj(sk.meshes3d, sk.width, sk.height, scale, name=req.get("name") or "plotart")
        return {"obj_base64": base64.b64encode(obj.encode()).decode(),
                "mtl_base64": base64.b64encode(mtl.encode()).decode(), "meshes": len(sk.meshes3d)}
    return {"glb_base64": base64.b64encode(to_glb(sk.meshes3d, sk.width, sk.height, scale)).decode(),
            "meshes": len(sk.meshes3d)}


def sketch_thumb(req: dict) -> dict:
    """Small preview of one seed (for the variants grid): PNG if Pillow is there, else SVG."""
    from .sketch import render_svg
    sk, log, err, ms = _execute(req)
    if err:
        return {"seed": int(req.get("seed") or 1), "sketch_error": err}
    size = float(req.get("size") or 260)
    out = {"seed": sk.seed, "ms": round(ms, 1), "params": req.get("params") or {}}
    try:
        from .sketch import render_png
        out["png_base64"] = base64.b64encode(
            render_png(sk, scale=size / max(sk.width, sk.height), engine="pillow")).decode()
    except ImportError:
        out["svg"] = render_svg(sk)
    return out


def sketch_examples(req: dict) -> dict:
    from .languages import list_examples as language_examples
    from .sketch import list_examples
    return {"examples": list_examples(), "pde": language_examples(".pde"), "p5": language_examples(".js"),
            "r": language_examples(".R"), "kotlin": language_examples(".kt"),
            "more": {"hydra": language_examples(".hydra.js"), "openscad": language_examples(".scad"),
                     "openframeworks": language_examples(".cpp"),
                     "typescript": language_examples(".ts"), "three": language_examples(".three.js")}}


def scad_prepare(req: dict) -> dict:
    """Sliders and definitions of an OpenSCAD model (computed by the browser or by scad_run in the desktop server)."""
    from .languages.scad import prepare
    return prepare(req.get("source", ""), req.get("params") or {}, int(req.get("seed") or 1))


def sketch_reference(req: dict) -> dict:
    from .sketch import api_reference
    from .sketch.color import PALETTES
    return {"reference": api_reference(), "palettes": PALETTES}


# The running animation is kept between calls, so the editor can stream frames chunk by
# chunk. Asking for an earlier frame (or other code/params/seed) restarts it.
_ANIM: dict = {"key": None, "anim": None}


def anim_frames(req: dict) -> dict:
    import time
    from .sketch.animation import Animation

    source, params, seed = req.get("source", ""), req.get("params") or {}, int(req.get("seed") or 1)
    start = int(req.get("start") or 0)
    count = max(1, int(req.get("count") or 10))
    budget = float(req.get("budget_ms") or 400) / 1000
    key = (source, json.dumps(params, sort_keys=True), seed)
    anim = _ANIM["anim"]
    if anim is None or _ANIM["key"] != key or anim.frame > start:
        anim = Animation(source, params, seed)
        _ANIM.update(key=key, anim=anim)
    anim.skip_to(start)
    out, logs, err = [], [], anim.error
    t0 = time.perf_counter()
    while len(out) < count and not anim.done:
        fr = anim.next_frame()
        if fr is None:
            break
        if fr.log:
            logs.append(fr.log)
        if fr.error:
            err = fr.error
            break
        out.append({"svg": anim.frame_svg(fr), "clears": fr.clears, "ms": round(fr.ms, 1)})
        if time.perf_counter() - t0 > budget:
            break
    return {"start": start, "frames": out, "next": anim.frame, "total": anim.total, "fps": anim.fps,
            "animated": anim.animated, "done": anim.done, "log": "".join(logs)[-20000:],
            "sketch_error": err}


_LIVE: dict = {"seed": None, "anim": None, "params": None, "failed": None, "failed_error": None}


def anim_live(req: dict) -> dict:
    """Live mode: one frame per call with the current mouse/keyboard/MIDI/tempo state.

    The animation keeps running (state persists) until the seed changes or {"restart": true} is
    sent. A changed source restarts it – unless {"hot": true}: then the new code is taken over
    while running (Animation.hot_swap); broken code is reported as "hot_error" and the old code
    keeps running. Sliders update without a restart – param() calls inside draw() see the new
    values immediately, with "hot" also top-level param() variables.
    """
    from .sketch.animation import Animation
    from .sketch.layers import clean as clean_layers

    source, params, seed = req.get("source", ""), dict(req.get("params") or {}), int(req.get("seed") or 1)
    params.pop("__input__", None)                  # live input replaces a recording
    keys = params.pop("__keys__", None)
    layer_set = clean_layers(params.pop("__layers__", None))
    hot = bool(req.get("hot"))
    anim = _LIVE["anim"]
    info, extra = None, {}
    restart = (anim is None or _LIVE["seed"] != seed or bool(req.get("restart"))
               or (source != anim.source and not hot))
    if not restart:
        anim.sk._param_values.update(params)
        params_changed = hot and params != _LIVE["params"]
        if source == _LIVE["failed"]:
            extra["hot_error"] = _LIVE["failed_error"]
        elif hot and (source != anim.source or params_changed):
            res = anim.hot_swap(source, refresh_params=params_changed)
            if res.get("restart"):
                restart = True
            elif res.get("error"):
                _LIVE.update(failed=source, failed_error=res["error"])
                extra["hot_error"] = res["error"]
            else:
                _LIVE.update(failed=None, failed_error=None)
                extra["swapped"] = True
                info = anim.info()
                info["log"] = anim.log
    if restart:
        anim = Animation(source, params, seed, endless=True)
        _LIVE.update(seed=seed, anim=anim, failed=None, failed_error=None)
        info = anim.info()
        info["log"] = anim.log
    _LIVE["params"] = params
    anim.sk._param_values.update(params)
    if keys is not None:
        anim.sk._param_keys = keys
    anim.sk._layer_set = layer_set
    anim.set_input(req.get("input"), req.get("events"))
    out = {"info": info, "sketch_error": anim.error, **extra}
    if anim.error:
        return out
    fr = anim.next_frame()
    if fr is None:
        return {**out, "sketch_error": anim.error}
    osc_out, anim.sk._osc_out = anim.sk._osc_out, []
    sk = anim.sk
    beat_info = {"bpm": anim._tempo["bpm"] if anim._tempo else sk.bpm, "beat": sk.beat,
                 "bar": int(sk.beat // sk.beats_per_bar), "beats_per_bar": sk.beats_per_bar}
    if req.get("video") is not None:               # NDI / Spout ({"kind": None} switches it off)
        from .videoout import VideoOutError, video_for
        try:
            vo = video_for(req["video"])
            if vo is not None and fr.error is None:
                vo.send(sk, fr, anim.fps)
        except VideoOutError as exc:
            out["video_error"] = str(exc)
    if req.get("live") is not None and fr.error is None:      # cables, TouchDesigner (see plotart/live)
        from .live.stream import STREAMER
        try:
            out["live"] = STREAMER.frame(sk, fr, req["live"])
        except ImportError as exc:                 # Pillow is missing: values still work, pictures do not
            out["live_error"] = str(exc)
    return {**out, "frame": {"index": fr.index, "svg": "" if req.get("headless") else anim.frame_svg(fr),
                             "clears": fr.clears, "ms": round(fr.ms, 1)},
            "log": fr.log, "sketch_error": fr.error, "osc_out": osc_out, "tempo": beat_info}


def sketch_layered(req: dict) -> dict:
    """SVG with named layers and numbered shapes for Inkscape, Illustrator, Affinity, Figma (see sketch/layered.py)."""
    from .sketch.core import SketchError
    from .sketch.layered import layered_svg
    sk, log, err, _ = _execute(req)
    if err:
        return {"sketch_error": err}
    try:
        return {"svg": layered_svg(sk), "shapes": len(sk.items)}
    except SketchError as exc:
        return {"error": str(exc)}


def pde_convert(req: dict) -> dict:
    """A Processing (.pde) sketch as plotart Python: {"source", "warnings"}."""
    from .languages.pde_convert import convert_pde
    return convert_pde(req.get("source", ""), req.get("title") or "")


def p5_convert(req: dict) -> dict:
    """A p5.js sketch as plotart Python: {"source", "warnings", "ok"}."""
    from .languages.p5_convert import convert_p5
    return convert_p5(req.get("source", ""), req.get("title") or "")


def node_catalog(req: dict) -> dict:
    """All building blocks of the node editor."""
    from .nodes import catalog
    return catalog()


def node_compile(req: dict) -> dict:
    """Node graph → sketch source: {"source", "lines", "animated", "warnings"} or {"graph_error", "node"}."""
    from .nodes import compile_graph
    return compile_graph(req.get("graph"))


def node_open(req: dict) -> dict:
    """The node graph stored in a sketch, if there is one: {"graph", "modified"}."""
    from .nodes import open_source
    return open_source(req.get("source", ""))


def edition_features(req: dict) -> dict:
    """Traits (feature()) of many seeds for the rarity overview – in chunks: {"seeds": [...], "budget_ms"}."""
    from .sketch.edition import collect_features
    entries, done = collect_features(req.get("source", ""), req.get("seeds") or [], req.get("params"),
                                     float(req.get("budget_ms") or 1500) / 1000)
    return {"entries": entries, "done": done}


def audio_data(req: dict) -> dict:
    """An audio file of the sketch for playback in the browser (base64)."""
    from .sketch.audio import audio_file
    path = audio_file(str(req.get("name", "")))
    mime = {".wav": "audio/wav", ".mp3": "audio/mpeg", ".ogg": "audio/ogg", ".flac": "audio/flac",
            ".m4a": "audio/mp4", ".aac": "audio/aac", ".opus": "audio/ogg"}.get(path.suffix.lower(),
                                                                                  "application/octet-stream")
    if path.stat().st_size > 60 * 1024 * 1024:
        return {"error": "Audiodatei zu groß für die Wiedergabe im Browser (max. 60 MB)"}
    return {"mime": mime, "base64": base64.b64encode(path.read_bytes()).decode()}


def viewer_html(req: dict) -> dict:
    """The sketch as a stand-alone web page (Pyodide, seed navigation, sliders, downloads)."""
    from .viewer import build_viewer
    return {"html": build_viewer(req.get("source", ""), int(req.get("seed") or 1), req.get("params") or {},
                                 title=req.get("title") or None)}


def embed_package(req: dict) -> dict:
    """Everything to embed the sketch in a website as ZIP: {"name", "zip_base64"}; "react": true = whole project."""
    from . import embed
    source, seed, params = req.get("source", ""), int(req.get("seed") or 1), req.get("params") or {}
    title = req.get("title") or None
    try:
        if req.get("react"):
            files = embed.build_react_project(source, seed, params, title)
        else:
            files = embed.build_embed(source, seed, params, title, url=req.get("url"))
    except embed.EmbedError as exc:
        return {"error": str(exc)}
    name = embed.folder_name(title or embed.sketch_doc(source)[0]) + ("_react" if req.get("react") else "_einbetten")
    return {"name": name, "zip_base64": base64.b64encode(embed.to_zip(files, name)).decode()}


def sketch_export(req: dict) -> dict:
    """Render a whole animation to a file (used by the CLI-less desktop export jobs)."""
    from .sketch.video import export_animation
    return export_animation(req["source"], req["out_path"], req.get("format", "mp4"),
                            req.get("params"), int(req.get("seed") or 1), req.get("scale"),
                            req.get("frames"), req.get("fps"))


def export_capabilities(req: dict) -> dict:
    from .sketch.video import FORMATS, capabilities
    return {"formats": FORMATS, "available": capabilities()}


def changelog_response(req: dict) -> dict:
    """„Was ist neu“: the installed version and everything from CHANGELOG.md."""
    from . import __version__, changelog
    return {"version": __version__, "releases": changelog.releases()}


def learn_run(req: dict) -> dict:
    """Run an exercise of a course (Python, Processing) and say which goals it reaches."""
    from .learn import run
    return run(req)


def learn_check(req: dict) -> dict:
    """Goals of an exercise that ran elsewhere (p5.js, shader, R …): only reads the code, runs nothing."""
    from .learn import check, find
    from .learn.look import look_for
    item = find(str(req.get("course")), str(req.get("lesson")))
    if item is None:
        return {"error": "Diese Lektion gibt es nicht"}
    return check(item.course.key, item.key, look_for(item.course.lang, str(req.get("source") or ""), req.get("report")))


def learn_project(req: dict) -> dict:
    """The code of an exercise as a project of its own: {"lang", "source", "title", "panel", "note"}."""
    from .learn.project import make_project
    return make_project(req)


def _project(name: str):
    """Commands for project files (.plotart): project_pack, project_read, project_install."""
    def run(req: dict) -> dict:
        from . import project
        try:
            return getattr(project, name)(req)
        except project.ProjectError as exc:
            return {"error": str(exc)}
    return run


def code_edit(req: dict) -> dict:
    """Changes to the code after moving a shape with the mouse: {"edits": [...]} or {"edit_error": "…"}."""
    from .sketch.codeedit import EditError, edit
    try:
        return edit(req.get("source", ""), req.get("op") or {})
    except EditError as exc:
        return {"edit_error": str(exc)}


COMMANDS = {
    "project_pack": _project("pack_request"),
    "project_read": _project("read_request"),
    "project_install": _project("install_request"),
    "code_edit": code_edit,
    "learn_run": learn_run,
    "learn_check": learn_check,
    "learn_project": learn_project,
    "schema": lambda req: schema(),
    "render": render_response,
    "random": random_response,
    "sketch_run": sketch_run,
    "sketch_view": sketch_run,          # the same for a second picture; does not disturb the one being edited
    "sketch_plotter": sketch_plotter,
    "sketch_png": sketch_png,
    "print_preview": print_preview,
    "sketch_examples": sketch_examples,
    "scad_prepare": scad_prepare,
    "sketch_reference": sketch_reference,
    "anim_frames": anim_frames,
    "sketch_thumb": sketch_thumb,
    "sketch_3d": sketch_3d,
    "anim_live": anim_live,
    "edition_features": edition_features,
    "pde_convert": pde_convert,
    "p5_convert": p5_convert,
    "node_catalog": node_catalog,
    "node_compile": node_compile,
    "node_open": node_open,
    "audio_data": audio_data,
    "viewer_html": viewer_html,
    "embed_package": embed_package,
    "export_capabilities": export_capabilities,
    "changelog": changelog_response,
    "plot_options": plot_options,
    "sketch_plot": sketch_plot,
    "sketch_laser": sketch_laser,
    "sketch_stl": sketch_stl,
    "sketch_layered": sketch_layered,
}
# commands that execute user code (the server runs them in a separate process)
USER_CODE_COMMANDS = {"sketch_run", "sketch_view", "learn_run", "learn_project", "sketch_plotter", "sketch_png", "print_preview", "anim_frames", "sketch_thumb", "sketch_3d",
                      "anim_live", "audio_data", "edition_features", "embed_package",
                      "sketch_plot", "sketch_laser", "sketch_stl", "sketch_layered"}


def apply_context(req: dict):
    """What a sketch may use besides its code: own palettes, camera picture, sensor values (sent by the Studio)."""
    if "palettes" in req:
        from .sketch.palettes import set_user
        set_user(req["palettes"])
    if "camera" in req:
        from .sketch.live_inputs import set_camera
        set_camera(req["camera"])
    if "sensors" in req:
        from .sketch.live_inputs import set_sensors
        set_sensors(req["sensors"])


def dispatch(cmd: str, req: dict) -> dict:
    fn = COMMANDS.get(cmd)
    if fn is None:
        return {"error": f"unbekannter Befehl {cmd!r}"}
    apply_context(req)
    if "asset_dirs" in req:            # where load_image("foto.jpg") & co. look for files
        from .sketch import data
        data.ASSET_DIRS[:] = [str(d) for d in req["asset_dirs"]]
    if "osc" in req:                   # latest OSC values from the server's receiver
        from .sketch.core import OSC_VALUES
        OSC_VALUES.clear()
        OSC_VALUES.update({str(k): list(v) for k, v in (req["osc"] or {}).items()})
    if "live_images" in req:           # pictures from cables, TouchDesigner & co. for live_image()
        from .live.stream import LIVE_IMAGES
        LIVE_IMAGES.clear()
        LIVE_IMAGES.update(req["live_images"] or {})
    return fn(req)


def call_json(cmd: str, arg_json: str) -> str:
    """Entry point for the browser worker: JSON string in, JSON string out."""
    try:
        out = dispatch(cmd, json.loads(arg_json or "{}"))
    except Exception as exc:  # surface errors in the UI
        out = {"error": f"{type(exc).__name__}: {exc}"}
    from .sketch.errorcodes import mark
    return json.dumps(mark(out, cmd), ensure_ascii=False)
