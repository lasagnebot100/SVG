"""Frame-by-frame execution of animated sketches (p5.js semantics).

setup() runs once, draw() once per frame. Variables persist between frames, the
canvas is NOT cleared automatically – call background() in draw() for a fresh
frame, or a translucent background for trails. Transformations are reset before
every frame, styles persist (like p5).
"""
from __future__ import annotations

import ast
import io
import math
import time
import types
from contextlib import redirect_stderr, redirect_stdout

from .color import Color, Gradient
from .core import Item, Sketch
from .render_svg import render_svg
from .runner import (INPUT_CALLBACKS, INPUT_DEFAULTS, MAX_LOG, SKETCH_FILE, _error_info, _seed_libraries,
                     _track_state, build_namespace, set_input_vars)


def _is_opaque_background(it: Item) -> bool:
    if it.kind != "background" or it.style.blend not in ("normal", "blend") or it.layer is not None and not it.layer.plain:
        return False
    p = it.data["paint"]
    if isinstance(p, Color):
        return p.a >= 0.999
    if isinstance(p, Gradient):
        return all(c.a >= 0.999 for _, c in p.stops)
    return False


def trim_frame(items: list[Item]) -> tuple[list[Item], bool]:
    """Drop everything hidden by the last opaque background. Returns (items, clears_canvas)."""
    for k in range(len(items) - 1, -1, -1):
        if _is_opaque_background(items[k]):
            return items[k:], True
    return items, False


class _Event(dict):
    """Event passed to callbacks that take an argument: ev.x, ev.key, ev["button"] …"""
    __getattr__ = dict.get


# ---------------------------------------------------------------------------- live coding (hot swap)
_SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef, ast.ListComp, ast.SetComp,
           ast.DictComp, ast.GeneratorExp)


def _bound_names(stmt: ast.stmt) -> set[str]:
    """Names a top-level statement binds in the module namespace."""
    if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return {stmt.name}
    if isinstance(stmt, (ast.Import, ast.ImportFrom)):
        return {(a.asname or a.name).split(".")[0] for a in stmt.names if a.name != "*"}
    names, todo = set(), [stmt]
    while todo:
        node = todo.pop()
        for child in ast.iter_child_nodes(node):
            if isinstance(child, _SCOPES):
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    names.add(child.name)
                continue
            if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
                names.add(child.id)
            todo.append(child)
    return names


def _statements(source: str) -> list[tuple[str, set, set, bool, bool]]:
    """(fingerprint, bound names, read names, calls param(), is a def/class) per top-level statement."""
    out = []
    for st in ast.parse(source).body:
        is_def = isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        reads = set() if is_def else {n.id for n in ast.walk(st) if isinstance(n, ast.Name)
                                      and isinstance(n.ctx, ast.Load)}
        has_param = any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("param", "handle", "handles")
                        for n in ast.walk(st))
        out.append((ast.dump(st), _bound_names(st), reads, has_param, is_def))
    return out


def _rebind(fn: types.FunctionType, ns: dict) -> types.FunctionType:
    new = types.FunctionType(fn.__code__, ns, fn.__name__, fn.__defaults__, fn.__closure__)
    new.__kwdefaults__ = fn.__kwdefaults__
    new.__dict__.update(fn.__dict__)
    new.__qualname__ = fn.__qualname__
    return new


def _rebind_class(cls: type, old: dict, ns: dict):
    """Methods of a class defined in the sandbox namespace look up globals in the live namespace."""
    for attr, v in list(vars(cls).items()):
        if isinstance(v, types.FunctionType) and v.__globals__ is old:
            setattr(cls, attr, _rebind(v, ns))
        elif isinstance(v, (staticmethod, classmethod)) and isinstance(v.__func__, types.FunctionType) \
                and v.__func__.__globals__ is old:
            setattr(cls, attr, type(v)(_rebind(v.__func__, ns)))
        elif isinstance(v, property):
            parts = [_rebind(f, ns) if isinstance(f, types.FunctionType) and f.__globals__ is old else f
                     for f in (v.fget, v.fset, v.fdel)]
            setattr(cls, attr, property(*parts, v.__doc__))


class Frame:
    __slots__ = ("index", "items", "clears", "log", "error", "ms", "meshes")

    def __init__(self, index, items, clears, log, error, ms, meshes=None):
        self.index = index
        self.meshes = meshes or []          # world-space 3D meshes of this frame (glTF/OBJ/Blender)
        self.items = items
        self.clears = clears
        self.log = log
        self.error = error
        self.ms = ms


class Animation:
    """Runs a sketch; call next_frame() repeatedly (frames are produced strictly in order)."""

    def __init__(self, source: str, params: dict | None = None, seed: int = 1,
                 frames: int | None = None, fps: float | None = None, endless: bool = False):
        self.source = source
        self.endless = endless         # live mode: never ends, t keeps looping
        self._input = dict(INPUT_DEFAULTS)
        self._events: list = []
        self._live_input = False
        self._tempo = None             # live clock from the Studio: {"bpm", "beat"}
        self._last_beat = None         # for on_beat()
        self.sk = sk = Sketch(seed, params)
        sk.apply_keys(1)
        self.ns = ns = build_namespace(sk)
        sk.ns = ns
        self.frame = 0                 # frames produced so far
        self.error = None
        self.log = ""
        _seed_libraries(sk.seed, source)
        ns.update(frame_count=1, t=0.0, time=0.0, frames=sk.anim_frames, fps=sk.anim_fps)
        buf = io.StringIO()
        self._stmts: list = []           # top-level statements, for hot_swap()
        try:
            code = compile(source, SKETCH_FILE, "exec")
            self._stmts = _statements(source)
            with redirect_stdout(buf), redirect_stderr(buf):
                exec(code, ns)
                setup = ns.get("setup")
                if callable(setup):
                    setup()
        except Exception as exc:
            self.error = _error_info(exc)
        self.log = buf.getvalue()[:MAX_LOG]
        self.draw = ns.get("draw") if callable(ns.get("draw")) else None
        sk.finalize_timing()
        if frames is not None:
            sk.anim_frames = max(1, int(frames))
        if fps is not None:
            sk.anim_fps = float(fps)
        self.animated = self.draw is not None and sk.looping
        self.total = sk.anim_frames if self.animated else 1
        self.fps = sk.anim_fps
        self._pending_setup_items = sk.items     # drawn before the first draw()
        sk.items = []
        sk._flush3d()
        self._pending_setup_items += sk.items
        sk.items = []
        self._pending_setup_meshes = sk.meshes3d

    @classmethod
    def adopt(cls, source: str, sk: Sketch):
        """Go on with a sketch that runner.execute() has just drawn: (animation, its first frame) or None."""
        ns = sk.ns
        if sk.input_track or not callable(ns.get("draw")) or not sk.looping:
            return None                    # recorded input is replayed from the start
        self = cls.__new__(cls)
        self.source, self.endless, self.sk, self.ns = source, False, sk, ns
        self._input, self._events, self._live_input, self._tempo, self._last_beat = dict(INPUT_DEFAULTS), [], False, None, 0
        self.error, self.log, self._stmts = None, "", _statements(source)
        self.draw, self.animated, self.total, self.fps = ns["draw"], True, sk.anim_frames, sk.anim_fps
        self._pending_setup_items, self._pending_setup_meshes, self.frame = [], [], 1
        items, _ = trim_frame(sk.items)
        first = Frame(0, items, True, "", None, 0.0, sk.meshes3d)
        sk.items, sk._hid_background, sk.input = [], False, dict(INPUT_DEFAULTS)
        return self, first

    # -------------------------------------------------------------- info
    @property
    def width(self):
        return self.sk.width

    @property
    def height(self):
        return self.sk.height

    @property
    def done(self) -> bool:
        if self.error is not None:
            return True
        return False if self.endless else self.frame >= self.total

    # -------------------------------------------------------------- input (live mode)
    def set_input(self, state: dict | None = None, events: list | None = None):
        """Mouse/keyboard state for the next frame (canvas units) plus events since the last frame.

        events: [{"type": "mouse_pressed", "x": …, "y": …, "button": "left"}, {"type": "key_pressed",
        "key": "a", "key_code": 65}, {"type": "mouse_wheel", "delta": 120}, …]
        """
        self._live_input = True
        if state:
            self._input.update({k: v for k, v in state.items() if k in INPUT_DEFAULTS or k == "midi"})
            tempo = state.get("tempo")
            if isinstance(tempo, dict) and "bpm" in tempo and "beat" in tempo:
                self._tempo = {"bpm": float(tempo["bpm"]), "beat": float(tempo["beat"])}
            elif "tempo" in state:
                self._tempo = None
        if events:
            self._events.extend(events)

    def _apply_tempo(self, i: int):
        """bpm, beat, beat_phase, bar for frame i: the live clock if the Studio sends one, else from time."""
        sk = self.sk
        if self._tempo is not None:
            bpm, beat = self._tempo["bpm"], self._tempo["beat"]
        else:
            bpm = sk.bpm
            beat = i / self.fps * bpm / 60.0
        sk.beat = beat
        values = {"bpm": bpm, "beat": beat, "beat_phase": beat % 1.0, "bar": int(beat // sk.beats_per_bar)}
        user = {n for s in self._stmts for n in s[1]}       # never overwrite the sketch's own variables
        self.ns.update({k: v for k, v in values.items() if k not in user})
        whole = math.floor(beat)
        if self._last_beat is None:
            self._last_beat = whole - 1 if beat - whole < 1e-9 else whole
        if whole > self._last_beat:
            self._last_beat = whole
            fn = self.ns.get("on_beat")
            if callable(fn):
                try:
                    takes_arg = fn.__code__.co_argcount > 0
                except AttributeError:
                    takes_arg = False
                fn(whole) if takes_arg else fn()

    def _apply_input(self, i: int):
        sk, ns = self.sk, self.ns
        if not self._live_input and i < len(sk.input_track):            # replay a recording
            entry = sk.input_track[i] or {}
            self._input.update(_track_state(entry))
            if entry.get("m"):
                self._input["midi"] = entry["m"]
            self._events.extend(entry.get("e") or [])
        prev = sk.input
        state = dict(self._input)
        state["pmouse_x"] = prev.get("mouse_x", state["mouse_x"])
        state["pmouse_y"] = prev.get("mouse_y", state["mouse_y"])
        events, self._events = self._events, []
        sk.input_events = events
        for ev in events:                        # p5 calls event handlers between frames
            typ = ev.get("type")
            if typ not in INPUT_CALLBACKS:
                continue
            if "x" in ev:
                ns.update(pmouse_x=ns.get("mouse_x", 0.0), pmouse_y=ns.get("mouse_y", 0.0),
                          mouse_x=ev["x"], mouse_y=ev["y"])
            if typ == "mouse_pressed":
                ns.update(mouse_is_pressed=True, mouse_button=ev.get("button", "left"))
            elif typ == "mouse_released":
                ns["mouse_is_pressed"] = False
            elif typ in ("key_pressed", "key_typed"):
                ns.update(key=ev.get("key", ""), key_code=ev.get("key_code", 0), key_is_pressed=True)
                if typ == "key_pressed":
                    sk.keys_down.add(str(ev.get("key", "")).lower())
            elif typ == "key_released":
                ns.update(key=ev.get("key", ""), key_code=ev.get("key_code", 0), key_is_pressed=False)
                sk.keys_down.discard(str(ev.get("key", "")).lower())
            set_input_vars(ns, {})                # refresh camelCase aliases
            fn = ns.get(typ)
            if callable(fn):
                try:
                    takes_arg = fn.__code__.co_argcount > 0
                except AttributeError:
                    takes_arg = False
                if takes_arg:
                    fn(ev.get("delta", 0.0) if typ == "mouse_wheel" else _Event(ev))
                else:
                    fn()
        sk.input = state
        set_input_vars(ns, state)

    def info(self) -> dict:
        return {"animated": self.animated, "frames": self.total, "fps": self.fps,
                "width": self.sk.width, "height": self.sk.height, "unit": self.sk.unit,
                "params": [p.to_json() for p in self.sk.param_specs]}

    # -------------------------------------------------------------- live coding
    def hot_swap(self, source: str, refresh_params: bool = False) -> dict:
        """Take over changed code while running – the state (variables, frame_count) stays.

        The new code runs once in a sandbox. Functions and classes are replaced; a top-level variable
        is only replaced when its statement changed, reads a replaced variable or (refresh_params=True)
        calls param(). setup() does not run again.
        → {"ok": True} · {"restart": True} (canvas size changed) · {"error": {…}} (old code keeps running)
        """
        try:
            code = compile(source, SKETCH_FILE, "exec")
            stmts = _statements(source)
        except SyntaxError as exc:
            return {"error": _error_info(exc)}
        sk2 = Sketch(self.sk.seed, dict(self.sk._param_values))
        sk2._param_keys = self.sk._param_keys
        sk2.apply_keys(1)
        sandbox = build_namespace(sk2)
        sk2.ns = sandbox
        sandbox.update(frame_count=1, t=0.0, time=0.0, frames=sk2.anim_frames, fps=sk2.anim_fps)
        buf = io.StringIO()
        try:
            with redirect_stdout(buf), redirect_stderr(buf):
                exec(code, sandbox)
        except Exception as exc:
            return {"error": _error_info(exc)}
        sk2.finalize_timing()
        if (sk2.width, sk2.height, sk2.unit) != (self.sk.width, self.sk.height, self.sk.unit):
            return {"restart": True}
        old = {s[0] for s in self._stmts}
        changed: set[str] = set()
        for fp, bound, reads, has_param, _ in stmts:
            if fp not in old or reads & changed or (refresh_params and has_param):
                changed |= bound
        ns = self.ns
        for _fp, bound, _reads, _p, _is_def in stmts:
            for name in bound:
                if name not in sandbox:
                    continue
                value = sandbox[name]
                if isinstance(value, types.FunctionType) and value.__globals__ is sandbox:
                    ns[name] = _rebind(value, ns)
                elif isinstance(value, type) and name in changed:
                    _rebind_class(value, sandbox, ns)
                    ns[name] = value
                elif name in changed:
                    ns[name] = value
        self.source, self._stmts = source, stmts
        self.draw = ns.get("draw") if callable(ns.get("draw")) else None
        self.sk.param_specs = sk2.param_specs
        self.sk.bpm = sk2.bpm
        self.fps = self.sk.anim_fps = sk2.anim_fps
        self.error = None
        self.log = buf.getvalue()[:MAX_LOG]
        return {"ok": True}

    # -------------------------------------------------------------- stepping
    def next_frame(self) -> Frame | None:
        """Produce the next frame, or None when finished / after an error."""
        if self.done:
            return None
        sk, ns, i = self.sk, self.ns, self.frame
        sk.items = self._pending_setup_items
        self._pending_setup_items = []
        sk.layer()                            # like transformations, a layer ends with the frame
        sk.reset_matrix()                     # p5 resets transformations (and lights) every frame
        sk._stack.clear()
        sk.meshes3d = self._pending_setup_meshes
        self._pending_setup_meshes = []
        sk.begin_frame3d()
        sk.apply_keys(i + 1)                  # animated sliders
        ns.update(frame_count=i + 1, frameCount=i + 1, t=(i % self.total) / self.total, time=i / self.fps,
                  frames=self.total, fps=self.fps)
        buf = io.StringIO()
        err = None
        t0 = time.perf_counter()
        if self.draw is not None:
            try:
                with redirect_stdout(buf), redirect_stderr(buf):
                    self._apply_input(i)
                    self._apply_tempo(i)
                    self.draw()
                    if sk._shape is not None:
                        sk.end_shape()
                    sk._flush3d()
            except Exception as exc:
                err = _error_info(exc)
                self.error = err
        # a hidden or see-through background layer must not turn the animation into trails
        cleared = sk._hid_background or bool(sk.layers) and any(_is_opaque_background(it) for it in sk.items)
        sk._hid_background = False
        items, clears = trim_frame(sk.arranged())
        if i == 0 or cleared:
            clears = True                     # the first frame always starts on an empty canvas
        meshes, sk.items = sk.meshes3d, []
        self.frame += 1
        return Frame(i, items, clears, buf.getvalue()[:MAX_LOG], err, (time.perf_counter() - t0) * 1000, meshes)

    def skip_to(self, index: int):
        """Advance (without keeping items) until the next produced frame is `index`."""
        while self.frame < index and not self.done:
            self.next_frame()

    def jump(self, index: int):
        """Make `index` the next frame without drawing the ones between (only for frames that stand alone, see preview.py)."""
        if index != self.frame:
            if index > 0:
                self._pending_setup_items, self._pending_setup_meshes = [], []
            self.frame = index

    def frame_svg(self, frame: Frame) -> str:
        return render_svg(self.sk, items=frame.items)
