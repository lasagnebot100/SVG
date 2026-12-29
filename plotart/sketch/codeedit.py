"""Formen im Bild mit der Maus bearbeiten: Welcher Aufruf hat welche Form gezeichnet, und wie ändert sich der Code?

Tracer umhüllt die Zeichenfunktionen einer Skizze und merkt sich zu jeder Form die Stelle im Code. edit() rechnet eine
Mausbewegung in eine möglichst kleine Änderung um: circle(400, 200, 90) wird zu circle(420, 180, 90), circle(cx, cy, 90)
zu circle(cx + 20, cy - 20, 90). Der Code wird dafür nur gelesen (ast), nie ausgeführt.
"""
from __future__ import annotations

import ast
import inspect
import math
import sys
from functools import wraps
from itertools import islice

# Punkte (Namen der x- und y-Angaben), Größen und Punktlisten der Formen
SHAPES = {
    "circle": ([("x", "y")], ["d"]), "ellipse": ([("x", "y")], ["w", "h"]), "arc": ([("x", "y")], ["w", "h"]),
    "rect": ([("x", "y")], ["w", "h"]), "square": ([("x", "y")], ["s"]), "point": ([("x", "y")], []),
    "line": ([("x1", "y1"), ("x2", "y2")], []),
    "triangle": ([("x1", "y1"), ("x2", "y2"), ("x3", "y3")], []),
    "quad": ([("x1", "y1"), ("x2", "y2"), ("x3", "y3"), ("x4", "y4")], []),
    "bezier": ([("x1", "y1"), ("cx1", "cy1"), ("cx2", "cy2"), ("x2", "y2")], []),
    "text": ([("x", "y")], []), "stroke_text": ([("x", "y")], ["size"]), "image": ([("x", "y")], ["w", "h"]),
    "draw_svg": ([("x", "y")], ["w", "h"]), "polygon": ("points", []), "polyline": ("points", []), "curve": ("points", []),
}
MAX_CALLS = 3000
MAX_POINTS = 80


class EditError(Exception):
    pass


def _arg_names(name: str) -> list[str]:
    from .core import Sketch
    return [p for p in inspect.signature(getattr(Sketch, name)).parameters if p != "self"]


# ------------------------------------------------------------------------------- which call drew which shape
class Tracer:
    def __init__(self, sk, source: str, file_name: str):
        self.sk, self.file = sk, file_name
        self.lines = source.splitlines()
        self.calls: dict[tuple, dict] = {}
        self.marks: dict[int, int] = {}            # id(item) → number of the call
        self.keep = []                             # the items themselves, so their id() stays unique

    def wrap(self, ns: dict):
        for name in SHAPES:
            for alias in {name, *(k for k, v in ns.items() if v == ns.get(name))}:
                ns[alias] = self._wrapped(name, ns[name])

    def _wrapped(self, name, fn):
        params = _arg_names(name)

        @wraps(fn)
        def call(*args, **kw):
            frame = sys._getframe(1)
            n = len(self.sk.items)
            out = fn(*args, **kw)
            new = self.sk.items[n:]
            if new and frame.f_code.co_filename == self.file:
                key = next(islice(frame.f_code.co_positions(), frame.f_lasti // 2, None), None)
                if key and None not in key and (key in self.calls or len(self.calls) < MAX_CALLS):
                    self._note(name, key, params, args, kw, new)
            return out
        return call

    def _note(self, name, key, params, args, kw, items):
        entry = self.calls.get(key)
        if entry is None:
            line, end_line, col, end_col = key
            values = {**dict(zip(params, args)), **kw}
            entry = self.calls[key] = {
                "id": len(self.calls), "fn": name, "at": [line, col, end_line, end_col], "count": 0, "line": line,
                "code": " ".join(self._text(line, col, end_line, end_col).split())[:80],
                "points": self._points(name, values), "size": self._size(name, values)}
        entry["count"] += 1
        for it in items:
            self.marks[id(it)] = entry["id"]
        self.keep.extend(items)

    def _text(self, line, col, end_line, end_col) -> str:
        part = [ln.encode() for ln in self.lines[line - 1:end_line]]
        if not part:
            return ""
        part[-1] = part[-1][:end_col]
        part[0] = part[0][col:]
        return b"\n".join(part).decode("utf-8", "replace")

    @staticmethod
    def _points(name, values) -> list:
        where = SHAPES[name][0]
        try:
            if isinstance(where, str):
                pts = [[float(p[0]), float(p[1])] for p in islice(values[where], MAX_POINTS + 1)]
                return pts if len(pts) <= MAX_POINTS else []
            pts = [[float(values.get(x, 0)), float(values.get(y, 0))] for x, y in where]
            return pts if all(math.isfinite(v) for p in pts for v in p) else []
        except (TypeError, ValueError, KeyError, IndexError):
            return []

    @staticmethod
    def _size(name, values) -> dict:
        return {k: float(values[k]) for k in SHAPES[name][1]
                if isinstance(values.get(k), (int, float)) and not isinstance(values.get(k), bool)}

    def result(self) -> list[dict]:
        return sorted(self.calls.values(), key=lambda c: c["id"])


# ------------------------------------------------------------------------------- change the code
def _num(value: float, like: str = "") -> str:
    """A tidy number: whole pixels stay whole, 0.25 keeps its decimals."""
    digits = len(like.split(".")[1]) if "." in like and "e" not in like.lower() else 0
    if abs(value) < 20 and digits == 0 and abs(value - round(value)) > 0.05:
        digits = 1
    text = f"{round(value, min(6, digits)):.{min(6, digits)}f}"
    if "." in text and "." not in like:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


class _Editor:
    def __init__(self, source: str):
        self.source = source
        try:
            self.tree = ast.parse(source)
        except SyntaxError:
            raise EditError("Der Code hat gerade einen Fehler. Bitte zuerst beheben.") from None
        self.lines = source.split("\n")
        self.parent = {c: p for p in ast.walk(self.tree) for c in ast.iter_child_nodes(p)}
        self.edits: list[dict] = []

    # positions: ast counts bytes, CodeMirror counts UTF-16 units
    def ch(self, line: int, col: int) -> int:
        return len(self.lines[line - 1].encode()[:col].decode("utf-8", "ignore").encode("utf-16-le")) // 2

    def text(self, node) -> str:
        return ast.get_source_segment(self.source, node) or ""

    def replace(self, node, text: str):
        self.edits.append({"line": node.lineno - 1, "ch": self.ch(node.lineno, node.col_offset),
                           "end_line": node.end_lineno - 1, "end_ch": self.ch(node.end_lineno, node.end_col_offset), "text": text})

    def insert_after(self, node, text: str):
        line, ch = node.end_lineno - 1, self.ch(node.end_lineno, node.end_col_offset)
        self.edits.append({"line": line, "ch": ch, "end_line": line, "end_ch": ch, "text": text})

    def result(self) -> dict:
        seen, out = set(), []
        for e in sorted(self.edits, key=lambda e: (e["line"], e["ch"]), reverse=True):      # last place first
            key = (e["line"], e["ch"], e["end_line"], e["end_ch"])
            if key not in seen:
                seen.add(key)
                out.append(e)
        return {"edits": out}

    def call_at(self, at) -> ast.Call:
        at = tuple(int(v) for v in at)
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Call) and (node.lineno, node.col_offset, node.end_lineno, node.end_col_offset) == at:
                return node
        raise EditError("Der Code hat sich inzwischen geändert. Bitte noch einmal versuchen.")

    def args(self, call: ast.Call, name: str) -> dict:
        if any(isinstance(a, ast.Starred) for a in call.args) or any(k.arg is None for k in call.keywords):
            raise EditError("Der Ort steht hier als *Liste im Code und lässt sich nicht direkt verschieben.")
        return {**dict(zip(_arg_names(name), call.args)), **{k.arg: k.value for k in call.keywords}}

    # one number of the code
    def plus(self, node, delta: float) -> str:
        """The expression with delta added, as short as possible."""
        text = self.text(node)
        value = self.number(node)
        if value is not None:
            return _num(value + delta, text)
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub)):
            right = self.number(node.right)                       # cx + 12 → cx + 20
            if right is not None:
                total = (right if isinstance(node.op, ast.Add) else -right) + delta
                shown = _num(abs(total), self.text(node.right))
                left = self.source_until(node, node.right)
                if float(shown) == 0:
                    return left
                return f"{left} {'+' if total > 0 else '-'} {shown}"
        shown = _num(abs(delta))
        if float(shown) == 0:
            return text
        if not isinstance(node, (ast.Name, ast.Attribute, ast.Subscript, ast.Call, ast.BinOp, ast.UnaryOp)) \
                or isinstance(node, ast.BinOp) and isinstance(node.op, (ast.BitAnd, ast.BitOr, ast.BitXor, ast.LShift, ast.RShift)):
            text = f"({text})"
        return f"{text} {'+' if delta > 0 else '-'} {shown}"

    def source_until(self, node, right) -> str:
        """Text of a sum without its last operand and operator: brackets around the left side stay."""
        full = self.text(node)
        tail = self.text(right)
        head = full[:full.rindex(tail)].rstrip(" (\t\n")
        return head[:-1].rstrip()

    @staticmethod
    def number(node) -> float | None:
        sign = 1
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            sign, node = (-1 if isinstance(node.op, ast.USub) else 1), node.operand
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return sign * node.value
        return None

    def add(self, call, args, name, delta, default=0.0):
        if abs(delta) < 1e-9:
            return
        if name in args:
            self.replace(args[name], self.plus(args[name], delta))
        elif call.args or call.keywords:
            last = max([*call.args, *(k.value for k in call.keywords)], key=lambda n: (n.end_lineno, n.end_col_offset))
            self.insert_after(last, f", {name}={_num(default + delta)}")

    # lists of points
    def move_list(self, node, dx, dy, only: int | None = None):
        pairs = self.pairs(node)
        if pairs is not None:
            if only is not None:
                if not 0 <= only < len(pairs):
                    raise EditError("Diesen Punkt gibt es im Code nicht einzeln.")
                pairs = pairs[only:only + 1]
            for x, y in pairs:
                self.shift(x, dx)
                self.shift(y, dy)
            return
        if only is not None:
            raise EditError("Dieser Punkt wird im Code berechnet. Verschieben lässt sich nur die ganze Form.")
        if isinstance(node, (ast.ListComp, ast.GeneratorExp)) and self.pair(node.elt):
            x, y = self.pair(node.elt)
            self.shift(x, dx)
            self.shift(y, dy)
            return
        sx, sy = (f" {'+' if d > 0 else '-'} {_num(abs(d))}" if float(_num(abs(d))) else "" for d in (dx, dy))
        if sx or sy:
            self.replace(node, f"[(x{sx}, y{sy}) for x, y in {self.text(node)}]")

    def shift(self, node, delta):
        if abs(delta) >= 1e-9:
            self.replace(node, self.plus(node, delta))

    @staticmethod
    def pair(node):
        ok = isinstance(node, (ast.Tuple, ast.List)) and len(node.elts) == 2 \
            and not any(isinstance(e, ast.Starred) for e in node.elts)
        return node.elts if ok else None

    def pairs(self, node):
        if not isinstance(node, (ast.List, ast.Tuple)):
            return None
        out = [self.pair(e) for e in node.elts]
        return out if out and all(out) else None

    def list_node(self, node):
        """pts → the list assigned to it, if the name is assigned exactly once and used nowhere else."""
        if isinstance(node, ast.Name):
            uses = [n for n in ast.walk(self.tree) if isinstance(n, ast.Name) and n.id == node.id]
            stores = [n for n in uses if isinstance(n.ctx, ast.Store)]
            if len(stores) == 1 and len(uses) == 2 and isinstance(self.parent[stores[0]], ast.Assign):
                value = self.parent[stores[0]].value
                if isinstance(value, (ast.List, ast.Tuple)):
                    return value
        return node

    def statement(self, call) -> ast.Expr:
        node = self.parent.get(call)
        if not isinstance(node, ast.Expr):
            raise EditError("Diese Form steht im Code nicht als eigene Zeile.")
        return node


def edit(source: str, op: dict) -> dict:
    """op: {"do": "move" | "point" | "size" | "copy" | "delete" | "handle", "at": […], "fn": "circle", "dx", "dy", …}"""
    ed = _Editor(source)
    do = op.get("do")
    if do == "handle":
        return _bake(ed, op)
    call = ed.call_at(op.get("at") or [])
    name = op.get("fn")
    if name not in SHAPES:
        raise EditError("Diese Form lässt sich nicht mit der Maus bearbeiten.")
    if do == "delete":
        return _delete(ed, ed.statement(call))
    dx, dy = float(op.get("dx") or 0), float(op.get("dy") or 0)
    if not (math.isfinite(dx) and math.isfinite(dy)):
        raise EditError("Ungültige Bewegung")
    if do == "copy":
        return _copy(ed, ed.statement(call), name, dx, dy)
    args, where = ed.args(call, name), SHAPES[name][0]
    if do == "move":
        if isinstance(where, str):
            if where in args:
                ed.move_list(ed.list_node(args[where]), dx, dy)
        else:
            for x, y in where:
                ed.add(call, args, x, dx)
                ed.add(call, args, y, dy)
    elif do == "point":
        i = int(op.get("index") or 0)
        if isinstance(where, str):
            if where in args:
                ed.move_list(ed.list_node(args[where]), dx, dy, i)
        elif 0 <= i < len(where):
            ed.add(call, args, where[i][0], dx)
            ed.add(call, args, where[i][1], dy)
    elif do == "size":
        now = op.get("size") or {}
        for key, new in (op.get("to") or {}).items():
            if key in SHAPES[name][1] and key in now:
                ed.add(call, args, key, float(new) - float(now[key]), float(now[key]))
    else:
        raise EditError("Unbekannte Bearbeitung")
    return ed.result()


def _delete(ed: _Editor, stmt: ast.Expr) -> dict:
    parent = ed.parent[stmt]
    block = next(b for b in (getattr(parent, f, None) for f in ("body", "orelse", "finalbody")) if isinstance(b, list) and stmt in b)
    line, end = stmt.lineno - 1, stmt.end_lineno - 1
    alone = not ed.lines[line][:ed.ch(stmt.lineno, stmt.col_offset)].strip() \
        and ed.lines[end].encode()[stmt.end_col_offset:].decode().strip()[:1] in ("", "#")
    if len(block) == 1 and not isinstance(parent, ast.Module) or not alone:
        ed.replace(stmt, "pass")
    elif end + 1 < len(ed.lines):
        ed.edits.append({"line": line, "ch": 0, "end_line": end + 1, "end_ch": 0, "text": ""})
    else:
        ed.edits.append({"line": line, "ch": 0, "end_line": end, "end_ch": len(ed.lines[end]), "text": ""})
    return ed.result()


def _copy(ed: _Editor, stmt: ast.Expr, name: str, dx: float, dy: float) -> dict:
    """The same line once more, moved."""
    text = ed.text(stmt)
    at = [1, 0, text.count("\n") + 1, len(text.split("\n")[-1].encode())]
    moved = edit(text, {"do": "move", "at": at, "fn": name, "dx": dx, "dy": dy})
    text = apply(text, moved["edits"])
    indent = ed.lines[stmt.lineno - 1][:ed.ch(stmt.lineno, stmt.col_offset)]
    if indent.strip():                              # a second statement in the same line: a; b
        ed.insert_after(stmt, "; " + text)
    else:
        line = stmt.end_lineno - 1
        ch = len(ed.lines[line].encode("utf-16-le")) // 2
        ed.edits.append({"line": line, "ch": ch, "end_line": line, "end_ch": ch, "text": "\n" + indent + text})
    return ed.result()


def _bake(ed: _Editor, op: dict) -> dict:
    """Write the dragged points of handle()/handles() into the code as the new start values."""
    name, pts = op.get("name"), [[float(x), float(y)] for x, y in (op.get("points") or [])]
    if not pts:
        raise EditError("Keine Punkte")
    for node in ast.walk(ed.tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("handle", "handles") \
                and node.args and isinstance(node.args[0], ast.Constant) and node.args[0].value == name:
            args = ed.args(node, node.func.id)
            if node.func.id == "handle" and {"x", "y"} <= set(args):
                ed.replace(args["x"], _num(pts[0][0]))
                ed.replace(args["y"], _num(pts[0][1]))
            elif "points" in args:
                target = ed.list_node(args["points"])
                ed.replace(target, "[" + ", ".join(f"({_num(x)}, {_num(y)})" for x, y in pts) + "]")
            else:
                break
            return ed.result()
    raise EditError(f"„{name}“ steht im Code nicht als einfacher Text. Bitte die Werte von Hand eintragen.")


def apply(source: str, edits: list[dict]) -> str:
    """Apply the edits (as the editor in the Studio does)."""
    lines = source.split("\n")

    def cut(line, ch):
        return line.encode("utf-16-le")[:ch * 2].decode("utf-16-le")
    for e in edits:
        head = cut(lines[e["line"]], e["ch"])
        last = lines[e["end_line"]]
        tail = last[len(cut(last, e["end_ch"])):]
        lines[e["line"]:e["end_line"] + 1] = (head + e["text"] + tail).split("\n")
    return "\n".join(lines)
