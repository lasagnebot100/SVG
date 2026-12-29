"""Execute sketch source code and collect the result."""
from __future__ import annotations

import inspect
import io
import math
import random
import sys
import time
import traceback
from contextlib import redirect_stderr, redirect_stdout
from functools import wraps
from pathlib import Path

from .color import Color, Gradient
from .core import CATEGORIES, Sketch
from .errorcodes import code_for
from .errors import explain
from .render_svg import render_svg
from .tools import TOOLS
from . import algorithms  # noqa: F401,E402  (registers growth/simulation/pattern tools)

SKETCH_FILE = "<skizze>"
EXAMPLES_DIR = Path(__file__).parent / "examples"
MAX_LOG = 20_000

BLEND_MODES = {
    "NORMAL": "normal", "BLEND": "normal", "MULTIPLY": "multiply", "SCREEN": "screen",
    "OVERLAY": "overlay", "DARKEN": "darken", "LIGHTEN": "lighten", "DIFFERENCE": "difference",
    "EXCLUSION": "exclusion", "ADD": "plus-lighter", "COLOR_DODGE": "color-dodge",
    "COLOR_BURN": "color-burn", "HARD_LIGHT": "hard-light", "SOFT_LIGHT": "soft-light",
    "HUE": "hue", "SATURATION": "saturation", "COLOR": "color", "LUMINOSITY": "luminosity",
}

CONSTANTS = {
    "PI": math.pi, "TAU": math.tau, "TWO_PI": math.tau, "HALF_PI": math.pi / 2,
    "QUARTER_PI": math.pi / 4, "CLOSE": True,
    "CENTER": "center", "CORNER": "corner", "CORNERS": "corners", "RADIUS": "radius",
    "LEFT": "left", "RIGHT": "right", "TOP": "top", "BOTTOM": "bottom", "BASELINE": "baseline",
    "ROUND": "round", "SQUARE": "square", "PROJECT": "project", "MITER": "miter", "BEVEL": "bevel",
    "OPEN": "open", "CHORD": "chord", "PIE": "pie", "POINTS": "points", "LINES": "lines",
    "RGB": "rgb", "HSB": "hsb", "BOLD": "bold", "ITALIC": "italic", "BOLDITALIC": "bold italic",
    "BLUR": "blur", "SHARPEN": "sharpen", "EDGES": "edges", "EMBOSS": "emboss", "GRAY": "gray",
    "INVERT": "invert", "POSTERIZE": "posterize", "THRESHOLD": "threshold", "CONTRAST": "contrast",
    "BRIGHTNESS": "brightness", "SATURATION": "saturation", "PIXELATE": "pixelate", "GRAIN": "grain",
    "DITHER": "dither", "SEPIA": "sepia", "LEVELS": "levels",
    **BLEND_MODES,
}
CONSTANTS["NORMAL"] = "normal"

# mouse & keyboard (updated per frame in live mode); camelCase aliases like p5.js / py5
INPUT_DEFAULTS = {"mouse_x": 0.0, "mouse_y": 0.0, "pmouse_x": 0.0, "pmouse_y": 0.0, "mouse_is_pressed": False,
                  "mouse_button": None, "key": "", "key_code": 0, "key_is_pressed": False, "wheel": 0.0}
INPUT_ALIASES = {"mouseX": "mouse_x", "mouseY": "mouse_y", "pmouseX": "pmouse_x", "pmouseY": "pmouse_y",
                 "mouseIsPressed": "mouse_is_pressed", "mouseButton": "mouse_button", "keyCode": "key_code",
                 "keyIsPressed": "key_is_pressed"}
INPUT_CALLBACKS = ("mouse_pressed", "mouse_released", "mouse_clicked", "mouse_moved", "mouse_dragged",
                   "mouse_wheel", "key_pressed", "key_released", "key_typed")
INTERACTIVE_HINTS = ("mouse_", "pmouse_", "key_", "mouseX", "mouseY", "mouseIsPressed", "keyIsPressed",
                     "orbit_control", "orbitControl", "live_image(", "osc(", "midi(", "webcam", "sensor(", "wheel")


def _track_state(entry: dict) -> dict:
    """Compact recorded entry {"x", "y", "p", "b", "k", "kc", "kp", "w"} → input state."""
    return {"mouse_x": entry.get("x", 0.0), "mouse_y": entry.get("y", 0.0), "mouse_is_pressed": bool(entry.get("p")),
            "mouse_button": entry.get("b"), "key": entry.get("k", ""), "key_code": entry.get("kc", 0),
            "key_is_pressed": bool(entry.get("kp")), "wheel": entry.get("w", 0.0)}


def set_input_vars(ns: dict, state: dict):
    for k, v in state.items():
        if k in INPUT_DEFAULTS:
            ns[k] = v
    for alias, name in INPUT_ALIASES.items():
        ns[alias] = ns.get(name)


def is_interactive(source: str) -> bool:
    return any(h in source for h in INTERACTIVE_HINTS)


MATH_NAMES = ["sin", "cos", "tan", "asin", "acos", "atan", "atan2", "sqrt", "floor", "ceil",
              "exp", "log", "hypot", "fmod", "copysign", "isclose"]


def _api_members(sk: Sketch):
    for name, fn in inspect.getmembers(type(sk), predicate=inspect.isfunction):
        cat = getattr(fn, "_api_category", None)
        if cat:
            yield name, getattr(sk, name), cat


def build_namespace(sk: Sketch) -> dict:
    ns: dict = {"__name__": "__skizze__", "__builtins__": __builtins__}
    for name, bound, _ in _api_members(sk):
        ns[name] = bound
    for name, (fn, _, needs_rng) in TOOLS.items():
        if needs_rng:
            ns[name] = _bind_rng(fn, sk)
        else:
            ns[name] = fn
    for name in MATH_NAMES:
        ns[name] = getattr(math, name)
    ns.update(CONSTANTS)
    ns.update({"math": math, "Color": Color, "Gradient": Gradient,
               "width": int(sk.width), "height": int(sk.height), "seed": sk.seed,
               "frame_count": 1, "t": 0.0, "time": 0.0, "frames": sk.anim_frames, "fps": sk.anim_fps,
               "bpm": sk.bpm, "beat": 0.0, "beat_phase": 0.0, "bar": 0})
    set_input_vars(ns, {**INPUT_DEFAULTS, **sk.input})
    add_p5_aliases(ns, sk)
    return ns


def _camel(name: str) -> str:
    head, *rest = name.split("_")
    return head + "".join(w[:1].upper() + w[1:] for w in rest)


def add_p5_aliases(ns: dict, sk: Sketch):
    """camelCase names like in p5.js / py5: noFill(), strokeWeight(), rotateX(), orbitControl() …

    Code ported from p5.js or py5 then runs mostly unchanged (Python syntax assumed).
    """
    for name in list(ns):
        if "_" in name.strip("_") and callable(ns[name]) and not name.startswith("_"):
            ns.setdefault(_camel(name), ns[name])
    t0 = time.perf_counter()

    def create_canvas(w, h=None, renderer=None):
        """createCanvas(w, h[, WEBGL]) – wie size(); 3D geht in plotart immer."""
        sk.size(w, h)
        ns.update(width=int(sk.width), height=int(sk.height))

    ns.setdefault("createCanvas", create_canvas)
    ns.setdefault("createVector", lambda x=0.0, y=0.0, z=None: ns["Vector"](x, y) if "Vector" in ns else (x, y))
    ns.setdefault("millis", lambda: (ns.get("time", 0.0) or 0.0) * 1000 if ns.get("frame_count", 1) > 1
                  else (time.perf_counter() - t0) * 1000)
    ns.setdefault("frameCount", ns.get("frame_count", 1))
    for const in ("WEBGL", "P2D", "P3D"):
        ns.setdefault(const, const.lower())


def _bind_rng(fn, sk):
    @wraps(fn)
    def bound(*args, **kw):
        kw.setdefault("rng", sk.rng)
        return fn(*args, **kw)
    return bound


def _seed_libraries(seed: int, source: str):
    random.seed(seed)
    if "numpy" not in sys.modules and "numpy" in source:
        try:
            import numpy  # noqa: F401
        except ImportError:
            pass
    np = sys.modules.get("numpy")
    if np is not None:
        np.random.seed(seed % (2 ** 32))


def _error_info(exc: BaseException) -> dict:
    """{"message", "line", "trace", "code"}: message in plain German if errors.explain() knows the case,
    code is the number to look it up (errorcodes.py)."""
    info = _describe(exc)
    return {**info, "code": code_for(info["message"], info["trace"], "python")}


def _describe(exc: BaseException) -> dict:
    if isinstance(exc, SyntaxError) and exc.filename == SKETCH_FILE:
        return {"message": f"Syntaxfehler: {explain(exc) or exc.msg}", "line": exc.lineno,
                "trace": "".join(traceback.format_exception_only(type(exc), exc))}
    frames = [f for f in traceback.extract_tb(exc.__traceback__) if f.filename == SKETCH_FILE]
    line = frames[-1].lineno if frames else None
    # trace limited to the sketch's own frames + the final error
    trace = "".join(traceback.format_list(frames)) + "".join(traceback.format_exception_only(type(exc), exc))
    names, tb = {}, exc.__traceback__
    while tb is not None:                      # names visible in the sketch where it went wrong
        if tb.tb_frame.f_code.co_filename == SKETCH_FILE:
            names = {**tb.tb_frame.f_globals, **tb.tb_frame.f_locals}
        tb = tb.tb_next
    return {"message": explain(exc, names) or f"{type(exc).__name__}: {exc}", "line": line, "trace": trace}


def _first_beat(ns: dict, sk: Sketch, source: str):
    """Frame 1 like in animation.Animation: bpm from tempo(), on_beat() for beat 0."""
    from .animation import _statements
    if "bpm" not in {n for s in _statements(source) for n in s[1]}:
        ns["bpm"] = sk.bpm
    fn = ns.get("on_beat")
    if callable(fn):
        try:
            takes_arg = fn.__code__.co_argcount > 0
        except AttributeError:
            takes_arg = False
        fn(0) if takes_arg else fn()


def execute(source: str, params: dict | None = None, seed: int = 1, trace=None) -> tuple[Sketch, str, dict | None, float]:
    """Run a sketch once (setup + first draw). Returns (sketch, output, error or None, ms).

    For animated sketches this is the first frame; see animation.Animation for all frames.
    `trace(sk, ns)` may change the namespace before the code runs (codeedit.Tracer).
    """
    sk = Sketch(seed, params)
    sk.apply_keys(1)
    ns = build_namespace(sk)
    sk.ns = ns
    if trace is not None:
        trace(sk, ns)
    _seed_libraries(sk.seed, source)
    buf = io.StringIO()
    err = None
    t0 = time.perf_counter()
    try:
        code = compile(source, SKETCH_FILE, "exec")
        with redirect_stdout(buf), redirect_stderr(buf):
            exec(code, ns)
            for hook in ("setup", "draw"):
                fn = ns.get(hook)
                if callable(fn):
                    if hook == "draw":                 # like p5: fresh transform per frame
                        sk.finalize_timing()
                        if sk.input_track:
                            set_input_vars(ns, _track_state(sk.input_track[0]))
                        sk.reset_matrix()
                        sk.layer()
                        sk._stack.clear()
                        sk.begin_frame3d()
                        _first_beat(ns, sk, source)
                    fn()
            if sk._shape is not None:
                sk.end_shape()
                print("Hinweis: end_shape() fehlte und wurde ergänzt.")
            sk._flush3d()
        sk.items = sk.arranged()
    except Exception as exc:   # report everything to the editor
        err = _error_info(exc)
    log = buf.getvalue()
    if len(log) > MAX_LOG:
        log = log[:MAX_LOG] + f"\n… ({len(log) - MAX_LOG} Zeichen gekürzt)"
    return sk, log, err, (time.perf_counter() - t0) * 1000


def run_sketch(source: str, params: dict | None = None, seed: int = 1, inspect_calls: bool = False) -> dict:
    """Run a sketch and return everything the editor needs (JSON-serialisable).

    inspect_calls=True also says which line of the code drew which shape: "calls", in the SVG data-c="…"."""
    tracer = None

    def trace(sk, ns):
        nonlocal tracer
        from .codeedit import Tracer
        tracer = Tracer(sk, source, SKETCH_FILE)
        tracer.wrap(ns)
    sk, log, err, ms = execute(source, params, seed, trace if inspect_calls else None)
    return sketch_result(sk, log, err, ms, source, params, tracer)


def sketch_result(sk: Sketch, log: str, err: dict | None, ms: float, source: str, params: dict | None = None, tracer=None) -> dict:
    """What execute() returned, as JSON for an editor (Studio, courses)."""
    meta = {"seed": sk.seed, "params": {p.name: (params or {}).get(p.name, p.default) for p in sk.param_specs}}
    if sk._param_keys:
        meta["keyframes"] = sk._param_keys
    if sk.handles_used:
        meta["handles"] = {n: h["points"] for n, h in sk.handles_used.items()}
    if sk.features:
        meta["features"] = dict(sk.features)
    return {
        **({"calls": tracer.result()} if tracer else {}),
        "svg": render_svg(sk, meta, marks=tracer.marks if tracer else None) if not err else None,
        "params": [p.to_json() for p in sk.param_specs],
        "handles": list(sk.handles_used.values()),
        "layers": sk.layer_info(),
        "features": dict(sk.features),
        "log": log,
        "error": err,
        "seed": sk.seed,
        "width": sk.width,
        "height": sk.height,
        "unit": sk.unit,
        "items": len(sk.items),
        "ms": round(ms, 1),
        "animated": callable((sk.ns or {}).get("draw")) and sk.looping,
        "frames": sk.anim_frames,
        "fps": sk.anim_fps,
        "has3d": bool(sk.meshes3d),
        "interactive": is_interactive(source),
        "audio": list(sk.audio_sources),
    }


def api_reference() -> list[dict]:
    """Functions available in sketches, grouped by category (for the editor's help panel)."""
    sk = Sketch()
    groups: dict[str, list] = {c: [] for c in CATEGORIES}

    def sig(fn, drop=()):
        try:
            s = inspect.signature(fn)
            ps = [p for n, p in s.parameters.items() if n not in drop]
            return "(" + ", ".join(str(p) for p in ps) + ")"
        except (TypeError, ValueError):
            return "(…)"

    for name, bound, cat in _api_members(sk):
        doc = (inspect.getdoc(bound) or "").split("\n")[0]
        groups.setdefault(cat, []).append({"name": name, "sig": sig(bound), "doc": doc})
    for name, (fn, cat, needs_rng) in TOOLS.items():
        doc = (inspect.getdoc(fn) or "").split("\n")[0]
        groups.setdefault(cat, []).append({"name": name, "sig": sig(fn, ("rng",)), "doc": doc})
    groups["Konstanten"] = [{"name": n, "sig": "", "doc": repr(v)} for n, v in CONSTANTS.items()]
    groups["Variablen"] = [
        {"name": "width", "sig": "", "doc": "Breite der Leinwand"},
        {"name": "height", "sig": "", "doc": "Höhe der Leinwand"},
        {"name": "seed", "sig": "", "doc": "aktueller Zufalls-Seed"},
        {"name": "frame_count", "sig": "", "doc": "Nummer des aktuellen Bildes (1, 2, 3 …)"},
        {"name": "t", "sig": "", "doc": "Fortschritt der Animation 0 … 1 (perfekt für Loops)"},
        {"name": "time", "sig": "", "doc": "Zeit in Sekunden seit Beginn"},
        {"name": "frames", "sig": "", "doc": "Anzahl Bilder der Animation"},
        {"name": "fps", "sig": "", "doc": "Bilder pro Sekunde"},
        {"name": "bpm", "sig": "", "doc": "Tempo in Schlägen pro Minute (tempo(), live: Tap oder Ableton Link)"},
        {"name": "beat", "sig": "", "doc": "Schläge seit Beginn als Kommazahl (3.5 = Mitte des vierten Schlags)"},
        {"name": "beat_phase", "sig": "", "doc": "Position im aktuellen Schlag 0 … 1"},
        {"name": "bar", "sig": "", "doc": "Nummer des Takts (0, 1, 2 …)"},
    ]
    return [{"category": c, "entries": sorted(e, key=lambda x: x["name"])} for c, e in groups.items() if e]


def list_examples() -> list[dict]:
    out = []
    for path in sorted(EXAMPLES_DIR.glob("*.py")):
        src = path.read_text(encoding="utf-8")
        title = path.stem
        if src.startswith('"""'):
            title = src[3:].split("\n")[0].strip().rstrip('"').strip() or title
        out.append({"name": path.stem, "title": title, "source": src})
    return out
