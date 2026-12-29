"""Vorschau von Animationen: Bilder der Reihe nach (anim_frames) oder von mehreren Prozessen zugleich (anim_part).

Zugleich geht es nur, wenn ein Bild nicht vom vorigen abhängt. Das wird dreifach geprüft:
independent() liest den Code (merkt sich draw() etwas?), Runner beobachtet den Zufall, und das Studio vergleicht an
den Nahtstellen, ob zwei Prozesse dasselbe Bild liefern. Passt etwas nicht, wird der Reihe nach gerechnet.
Exporte rechnen immer der Reihe nach.
"""
from __future__ import annotations

import ast
import json
import random
import sys
import time

from . import png
from .animation import Animation
from .runner import INPUT_CALLBACKS, is_interactive

# building a value: the result belongs to the frame, changing it does no harm
_FRESH = (ast.List, ast.Dict, ast.Set, ast.Tuple, ast.ListComp, ast.DictComp, ast.SetComp, ast.Constant, ast.BinOp,
          ast.Compare, ast.UnaryOp, ast.JoinedStr)
_DEFS = (ast.FunctionDef, ast.AsyncFunctionDef)


def _root(node):
    while isinstance(node, (ast.Attribute, ast.Subscript, ast.Starred)):
        node = node.value
    return node.id if isinstance(node, ast.Name) else None


def _fresh_names(fn) -> set[str]:
    """Local names that only ever hold values made in this call."""
    good, bad = set(), {a.arg for a in ast.walk(fn.args) if isinstance(a, ast.arg)}
    for node in ast.walk(fn):
        if isinstance(node, ast.Assign):
            pairs = [(t, node.value) for t in node.targets]
        elif isinstance(node, (ast.AnnAssign, ast.NamedExpr)) and node.value is not None:
            pairs = [(node.target, node.value)]
        elif isinstance(node, (ast.For, ast.comprehension)):
            pairs = [(node.target, None)]
        elif isinstance(node, ast.withitem) and node.optional_vars is not None:
            pairs = [(node.optional_vars, None)]
        else:
            continue
        for target, value in pairs:
            ok = isinstance(value, _FRESH) or isinstance(value, ast.Call) and isinstance(value.func, ast.Name)
            names = {n.id for n in ast.walk(target) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
            (good if ok and isinstance(target, ast.Name) else bad).update(names)
    return good - bad


def _keeps_state(fn, modules: set[str]) -> bool:
    """Does this function change anything that outlives the call?"""
    mine = _fresh_names(fn)
    for node in ast.walk(fn):
        if isinstance(node, (ast.Global, ast.Nonlocal, ast.Yield, ast.YieldFrom)):
            return True
        if isinstance(node, (ast.Attribute, ast.Subscript)) and not isinstance(node.ctx, ast.Load) and _root(node) not in mine:
            return fn.name != "__init__" or _root(node) != "self"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("next", "setattr", "exec", "globals"):
            return True
        # x.append(…), system.step() on its own line: done for its effect
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Attribute) \
                and _root(node.value.func) not in mine | modules:
            return True
    return False


def independent(source: str) -> bool:
    """True if draw() seems to paint every frame from t, time and frame_count alone."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return False
    if is_interactive(source) or "import sys" in source:
        return False
    funcs: dict[str, list] = {}
    modules = {"math", "np", "numpy"}
    for node in ast.walk(tree):
        if isinstance(node, _DEFS):
            funcs.setdefault(node.name, []).append(node)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            modules |= {(a.asname or a.name).split(".")[0] for a in node.names}
        elif isinstance(node, ast.ClassDef):                     # Ding(…) calls __init__
            funcs.setdefault(node.name, []).extend(n for n in node.body if isinstance(n, _DEFS) and n.name == "__init__")
    if "draw" not in funcs or any(n in funcs for n in ("on_beat", *INPUT_CALLBACKS)):
        return False
    todo, seen = ["draw"], {"draw"}
    while todo:
        for fn in funcs.get(todo.pop(), ()):
            if _keeps_state(fn, modules):
                return False
            for node in ast.walk(fn):
                name = node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute) else None
                if name in funcs and name not in seen:
                    seen.add(name)
                    todo.append(name)
    return True


def _dice(sk) -> tuple:
    """State of every random generator a sketch can reach."""
    np = sys.modules.get("numpy")
    return sk.rng.getstate(), random.getstate(), np.random.get_state()[1].tobytes() if np is not None else None


def _grain(before, sk) -> int | None:
    """How often filter() took a random number for its grain since `before`; None if something else did."""
    now = _dice(sk)
    if now[1:] != before[1:]:
        return None
    dice = random.Random()
    dice.setstate(before[0])
    for n in range(9):
        if dice.getstate() == now[0]:
            return n
        dice.randrange(1 << 30)
    return None


class Runner:
    """The animation of one Studio, kept between requests."""

    def __init__(self):
        self.key = self.anim = None
        self.free = False
        self.ahead = None                          # frame 1, when sketch_run() has already drawn it
        self.start = self.grain = None             # random numbers before frame 1, and how many each frame takes

    @staticmethod
    def _key(req):
        return req.get("source", ""), json.dumps(req.get("params") or {}, sort_keys=True), int(req.get("seed") or 1)

    def _open(self, req):
        source, params, seed = req.get("source", ""), req.get("params") or {}, int(req.get("seed") or 1)
        self.key, self.anim, self.ahead = self._key(req), Animation(source, params, seed), None
        self.free = self.anim.animated and not self.anim.sk.input_track and independent(source)
        self.start, self.grain = self.anim.sk.rng.getstate(), None

    def adopt(self, req, sk):
        """Go on from the picture that sketch_run() has just drawn instead of running setup() a second time."""
        made = Animation.adopt(req.get("source", ""), sk)
        if made is None:
            self.key = self.anim = None
            return
        self.anim, self.ahead = made
        self.key, self.free = self._key(req), independent(req.get("source", ""))
        self.start = self.grain = None

    def _next(self, out: list, logs: list):
        """One more frame into out. Returns (error or None, went on?)."""
        anim = self.anim
        if self.ahead is not None:
            fr, self.ahead = self.ahead, None
        else:
            before = _dice(anim.sk) if self.free else None
            fr = anim.next_frame()
            if fr is None:
                return None, False
            if self.free:
                grain = _grain(before, anim.sk)
                if grain is None or self.grain not in (None, grain):
                    self.free = False              # random numbers in draw(): the order matters
                self.grain = grain
        if fr.log:
            logs.append(fr.log)
        if fr.error:
            return fr.error, False
        out.append({"svg": anim.frame_svg(fr), "clears": fr.clears, "ms": round(fr.ms, 1)})
        return None, True

    def _reply(self, req, start, out, logs, err, **more):
        anim = self.anim
        return {"start": start, "frames": out, "next": anim.frame, "total": anim.total, "fps": anim.fps,
                "animated": anim.animated, "done": anim.done, "log": "".join(logs)[-20000:], "sketch_error": err, **more}

    def _jump(self, index: int):
        if index != self.anim.frame:
            self.anim.jump(index)
            if self.grain:
                rng = self.anim.sk.rng
                rng.setstate(self.start)
                for _ in range(self.grain * index):
                    rng.randrange(1 << 30)

    def frames(self, req: dict) -> dict:
        """The next frames in order: {"start", "count", "budget_ms"}. "free": the rest may be computed in parts."""
        start = int(req.get("start") or 0)
        count, budget = max(1, int(req.get("count") or 10)), float(req.get("budget_ms") or 400) / 1000
        at = 0 if self.ahead is not None else self.anim.frame if self.anim else 0
        if self.anim is None or self.key != self._key(req) or at > start:
            self._open(req)
        if start:
            self.ahead = None
        self.anim.skip_to(start)
        out, logs, err = [], [], self.anim.error
        t0 = time.perf_counter()
        with png.quick():
            while len(out) < count and (self.ahead is not None or not self.anim.done):
                err, more = self._next(out, logs)
                if not more or time.perf_counter() - t0 > budget:
                    break
        return self._reply(req, start, out, logs, err, free=self.free and err is None and not self.anim.done)

    def part(self, req: dict) -> dict:
        """Frames start … start + count - 1 without the ones before. "lead" is the frame before start, for comparison."""
        start, count = int(req.get("start") or 0), max(1, int(req.get("count") or 8))
        if self.anim is None or self.key != self._key(req) or self.anim.error:
            self._open(req)
        anim, out, logs, lead, err = self.anim, [], [], [], None
        with png.quick():
            if anim.frame == 0 and start > 0:      # fill(), stroke() … last from frame to frame, so one goes first
                self._next([], [])
            if start > 1 and req.get("check"):
                self._jump(start - 1)
                self._next(lead, [])
            else:
                self._jump(start)
            while len(out) < count and not anim.done and err is None:
                err, _more = self._next(out, logs)
        return self._reply(req, start, out, logs, err, free=self.free, lead=lead[0]["svg"] if lead else None)


RUNNER = Runner()
