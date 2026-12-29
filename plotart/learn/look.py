"""Was die Prüfung einer Aufgabe fragen darf. Je Sprache ein Blick auf Code und Ergebnis.

PyLook     Python und Processing: Code, gezeichnete Formen, Regler
JsLook     p5.js: Code und der Bericht aus dem Browser (welche Funktion wie oft lief, Größe, Bildnummer)
GlslLook   Shader: Code und ein grobes Raster von Bildpunkten zu zwei Zeitpunkten
TextLook   Sprachen, die ein eigenes Programm brauchen: Code und ob ein Bild entstand
"""
from __future__ import annotations

import ast
import re


def strip_comments(source: str) -> str:
    """Remove // and /* */ comments; texts in quotes stay."""
    return re.sub(r'("(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|`(?:\\.|[^`\\])*`)|//[^\n]*|/\*.*?\*/',
                  lambda m: m[1] or " ", source, flags=re.S)


class _Text:
    """Questions about the code that work in every language."""
    source = ""

    def code(self, pattern: str) -> bool:
        return re.search(pattern, self.plain, re.S) is not None

    def count(self, pattern: str) -> int:
        return len(re.findall(pattern, self.plain, re.S))

    def writes(self, *names: str) -> int:
        """How often one of these functions is written in the code."""
        return sum(self.count(rf"(?<![\w.$]){re.escape(n)}\s*\(") for n in names)


class PyLook(_Text):
    def __init__(self, source: str, sk, python: str | None = None, params: dict | None = None):
        self.source, self.sk, self.params = source, sk, params or {}
        self.tree = ast.parse(python or source)
        self.plain = strip_comments(source) if python not in (None, source) else source
        self.names = [n.func.id if isinstance(n.func, ast.Name) else n.func.attr for n in ast.walk(self.tree)
                      if isinstance(n, ast.Call) and isinstance(n.func, (ast.Name, ast.Attribute))]

    # ---- Code
    def calls(self, *names: str) -> int:
        return sum(n in names for n in self.names)

    def has(self, *kinds) -> bool:
        return any(isinstance(n, kinds) for n in ast.walk(self.tree))

    def loops(self) -> bool:
        return self.has(ast.For, ast.While, ast.comprehension)

    def in_loop(self, *names: str) -> bool:
        """Is one of these functions called inside a for or while loop?"""
        return any(isinstance(c, ast.Call) and (getattr(c.func, "id", "") in names or getattr(c.func, "attr", "") in names)
                   for loop in ast.walk(self.tree) if isinstance(loop, (ast.For, ast.While, ast.ListComp)) for c in ast.walk(loop))

    def nested_loop(self) -> bool:
        return any(isinstance(b, ast.For) and b is not a for a in ast.walk(self.tree) if isinstance(a, ast.For)
                   for b in ast.walk(a))

    def function(self, name: str) -> ast.FunctionDef | None:
        return next((n for n in ast.walk(self.tree) if isinstance(n, ast.FunctionDef) and n.name == name), None)

    def functions(self, args: int = 0) -> list[ast.FunctionDef]:
        return [n for n in ast.walk(self.tree) if isinstance(n, ast.FunctionDef) and len(n.args.args) >= args]

    def recursive(self) -> bool:
        return any(isinstance(c, ast.Call) and getattr(c.func, "id", "") == f.name
                   for f in self.functions() for c in ast.walk(f))

    def uses(self, *names: str) -> bool:
        return any(isinstance(n, ast.Name) and n.id in names for n in ast.walk(self.tree))

    def assigns(self, name: str) -> bool:
        return any(isinstance(n, ast.Name) and n.id == name and isinstance(n.ctx, ast.Store) for n in ast.walk(self.tree))

    # ---- Bild
    def shapes(self, *kinds: str) -> list:
        return [i for i in self.sk.items if i.kind in (kinds or ("ellipse", "rect", "path", "text")) and i.kind != "background"]

    def fills(self) -> set:
        return {i.style.fill for i in self.shapes() if i.style.fill is not None}

    def strokes(self) -> set:
        return {i.style.stroke for i in self.shapes() if i.style.stroke is not None}

    def images(self) -> int:
        return sum(i.kind == "image" for i in self.sk.items)

    def lines(self) -> list[list[tuple[float, float]]]:
        """All outlines as lists of points on the canvas, transformations included."""
        from ..sketch.flatten import flatten
        return [pts for i in self.shapes("ellipse", "rect", "path")
                for pts, _ in flatten(i, self.sk.width, self.sk.height) if len(pts) > 1]

    def boxes(self) -> list[tuple[float, float, float, float]]:
        out = []
        for i in self.shapes("ellipse", "rect", "path"):
            pts = [p for line in _outline(i, self.sk) for p in line]
            if pts:
                xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                out.append((min(xs), min(ys), max(xs), max(ys)))
        return out

    def inside(self, margin: float) -> bool:
        """Does everything keep this distance from the edge of the sheet?"""
        b = self.boxes()
        e = 0.01
        return bool(b) and min(x[0] for x in b) >= margin - e and min(x[1] for x in b) >= margin - e and \
            max(x[2] for x in b) <= self.sk.width - margin + e and max(x[3] for x in b) <= self.sk.height - margin + e

    # ---- Regler
    def value(self, name: str):
        spec = next((p for p in self.sk.param_specs if p.name == name), None)
        return self.params.get(name, spec.default) if spec else None


def _outline(item, sk):
    from ..sketch.flatten import flatten
    return [pts for pts, _ in flatten(item, sk.width, sk.height)]


class JsLook(_Text):
    def __init__(self, source: str, report: dict | None):
        self.source, self.plain, self.report = source, strip_comments(source), report or {}

    def ran(self, *names: str) -> int:
        """How often these p5.js functions ran in one picture (the busiest one)."""
        calls = self.report.get("calls") or {}
        return sum(int(calls.get(n, 0)) for n in names)

    def params(self) -> int:
        return len(self.report.get("params") or [])

    def size(self) -> tuple[float, float]:
        return float(self.report.get("w") or 0), float(self.report.get("h") or 0)

    def loops(self) -> bool:
        return self.code(r"\b(for|while)\s*\(|\.forEach\(|\.map\(")

    def nested_loop(self) -> bool:
        return self.code(r"\bfor\s*\([^{]*\{[^}]*\bfor\s*\(")

    def body(self, name: str) -> str:
        """The code inside function name() { … }."""
        m = re.search(rf"\bfunction\s+{re.escape(name)}\s*\([^)]*\)\s*\{{|\b{re.escape(name)}\s*\([^)]*\)\s*\{{", self.plain)
        if not m:
            return ""
        depth, i = 1, m.end()
        while i < len(self.plain) and depth:
            depth += {"{": 1, "}": -1}.get(self.plain[i], 0)
            i += 1
        return self.plain[m.end():i - 1]

    def functions(self) -> int:
        """Own functions besides the ones p5.js calls itself."""
        known = {"setup", "draw", "preload", "mousePressed", "mouseReleased", "mouseDragged", "mouseMoved", "keyPressed", "windowResized"}
        return len([n for n in re.findall(r"\bfunction\s+(\w+)", self.plain) if n not in known])


class GlslLook(_Text):
    """report: {"a": pixels, "b": pixels, "n": 16}; pixels = n × n × [r, g, b] (0–255), first row at the top."""

    def __init__(self, source: str, report: dict | None):
        self.source, self.plain, self.report = source, strip_comments(source), report or {}
        n = self.n = int(self.report.get("n") or 0)
        self.a = self._grid(self.report.get("a"), n)
        self.b = self._grid(self.report.get("b"), n)

    @staticmethod
    def _grid(flat, n):
        flat = flat or []
        return [[tuple(flat[(y * n + x) * 3:(y * n + x) * 3 + 3]) for x in range(n)] for y in range(n)] if len(flat) >= n * n * 3 else []

    @staticmethod
    def _far(p, q) -> int:
        return max(abs(a - b) for a, b in zip(p, q))

    def drawn(self) -> bool:
        return bool(self.a)

    def at(self, x: float, y: float) -> tuple:
        """Colour at x, y (0–1, y from the top)."""
        return self.a[min(self.n - 1, int(y * self.n))][min(self.n - 1, int(x * self.n))]

    def across(self) -> bool:
        """Do the colours change from left to right?"""
        return any(self._far(row[0], p) > 12 for row in self.a for p in row)

    def down(self) -> bool:
        return bool(self.a) and any(self._far(self.a[0][x], row[x]) > 12 for row in self.a for x in range(self.n))

    def moves(self) -> bool:
        return bool(self.a) and bool(self.b) and any(self._far(p, q) > 6 for r, s in zip(self.a, self.b) for p, q in zip(r, s))

    def colours(self) -> int:
        return len({tuple(v // 24 for v in p) for row in self.a for p in row})

    def coloured(self) -> bool:
        """More than shades of grey."""
        return any(max(p) - min(p) > 30 for row in self.a for p in row)


class TextLook(_Text):
    def __init__(self, source: str, report: dict | None):
        self.report = report or {}
        self.source = source
        self.plain = re.sub(r"(?m)#(?![0-9a-fA-F]{6}).*$", " ", source) if self.report.get("lang") == "r" else strip_comments(source)

    def drawn(self) -> bool:
        return int(self.report.get("frames") or 0) > 0

    def params(self) -> int:
        return int(self.report.get("params") or 0)


def look_for(lang: str, source: str, report: dict | None):
    if lang in ("p5", "typescript", "three"):
        return JsLook(source, report)
    if lang == "glsl":
        return GlslLook(source, report)
    return TextLook(source, {**(report or {}), "lang": lang})
