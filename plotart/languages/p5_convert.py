"""Translate simple p5.js sketches to plotart Python.

JavaScript is first rewritten into the Processing dialect that pde_convert.py understands (let → var, function → void,
for…of, arrays, object literals, template strings, classes); that converter then writes the Python code.
What has no counterpart is named in the warnings, never dropped in silence.
"""
from __future__ import annotations

import ast
import re

from .pde_convert import convert_pde

_PART = re.compile(r"""(?P<tpl>`(?:\\.|[^`\\])*`) | (?P<com>//[^\n]*|/\*.*?\*/) | (?P<str>"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')""", re.S | re.X)
_WORDS = {"if", "for", "while", "switch", "catch", "function", "return", "else", "do", "constructor"}
OBJECT = "objekt"
HELPER = ("class objekt:                                      # ersetzt { x: 1, y: 2 } aus JavaScript\n"
          "    def __init__(self, *werte):\n        self.__dict__.update(zip(werte[::2], werte[1::2]))\n")
MATH = {"PI": "PI", "random": "random", "floor": "floor", "ceil": "ceil", "round": "round", "abs": "abs", "sin": "sin", "cos": "cos",
        "tan": "tan", "atan2": "atan2", "atan": "atan", "asin": "asin", "acos": "acos", "sqrt": "sqrt", "pow": "pow", "min": "min",
        "max": "max", "exp": "exp", "log": "log", "hypot": "mag"}
MISSING = [(r"\bcreate(?:Slider|Button|Input|Select|Checkbox|P|Div|Span|ColorPicker|Radio)\b", "Bedienelemente im Bild: dafür gibt es param()"),
           (r"\bpreload\b|\bload(?:Image|Sound|Font|JSON|Table|Shader|Model|Strings)\b", "Geladene Dateien: Pfade und Funktionsnamen prüfen"),
           (r"\bcreateCapture\b", "Die Kamera kommt in plotart aus dem Bereich „Eingänge“"),
           (r"\bcreateGraphics\b", "createGraphics() gibt es in plotart nicht"),
           (r"\b(?:loadPixels|updatePixels|pixels)\b", "Einzelne Pixel: besser mit numpy und image()"),
           (r"=>", "Pfeilfunktionen (=>) von Hand umschreiben"),
           (r"\b(?:document|window|fetch|setTimeout|setInterval|async|await)\b", "Befehle des Browsers gibt es in Python nicht"),
           (r"\b(?:ml5|Tone|matter|Matter|gsap)\b", "Zusätzliche JavaScript-Bibliotheken gehen nicht mit")]


def _close(s: str, i: int) -> int:
    """Index of the bracket that closes the one at i (strings are masked at this point)."""
    pairs, depth = {"(": ")", "[": "]", "{": "}"}, []
    for k in range(i, len(s)):
        if s[k] in pairs:
            depth.append(pairs[s[k]])
        elif depth and s[k] == depth[-1]:
            depth.pop()
            if not depth:
                return k
    return -1


def _split(s: str) -> list[str]:
    out, depth, last = [], 0, 0
    for k, c in enumerate(s):
        depth += (c in "([{") - (c in ")]}")
        if c == "," and not depth:
            out.append(s[last:k])
            last = k + 1
    return [x.strip() for x in (*out, s[last:]) if x.strip()]


def _objects(s: str) -> str:
    """{x: 1, y: 2} → objekt("x", 1, "y", 2); innermost first, so nesting works."""
    pos = len(s)
    while (pos := s.rfind("{", 0, pos)) >= 0:
        before = s[:pos].rstrip()
        if not before or before[-1] not in "=([,:?" and not before.endswith("return"):
            continue
        end = _close(s, pos)
        if end < 0:
            continue
        args = []
        for part in _split(s[pos + 1:end]):
            m = re.match(r"(\w+)\s*(?::\s*(.*))?$", part, re.S)
            if not m:
                break
            args.append(f'"{m[1]}", {m[2] or m[1]}')
        else:
            s = f"{s[:pos]}{OBJECT}({', '.join(args)}){s[end + 1:]}"
    return s


def _arrays(s: str) -> str:
    s = re.sub(r"\bvar\s+(\w+)\s*=\s*\[\s*\]", r"ArrayList \1 = new ArrayList()", s)
    for name in dict.fromkeys(re.findall(r"\b(\w+)\.add\s*\(", s)):      # let a; … a = []; a.push(…)
        s = re.sub(rf"\bvar\s+{name}\s*;", f"ArrayList {name};", s)
    return re.sub(r"(=\s*)\[\s*\]", r"\1new ArrayList()", s)


def _vectors(s: str) -> str:
    """Tell the converter which variables are vectors: v.add(w) becomes v += w only then."""
    names = dict.fromkeys(re.findall(r"\b(\w+)\s*=\s*createVector\b", s))
    for name in names:
        s = re.sub(rf"\bvar\s+{name}\b", f"PVector {name}", s)
    return s


def _params(text: str) -> str:
    return ", ".join("var " + p for p in _split(text))


def _classes(s: str) -> str:
    for m in reversed(list(re.finditer(r"\bclass\s+(\w+)(?:\s+extends\s+\w+)?\s*\{", s))):
        end = _close(s, m.end() - 1)
        if end < 0:
            continue
        body, out, depth, i = s[m.end():end], [], 0, 0
        while i < len(body):
            f = re.compile(r"(\w+)\s*\(([^(){}]*)\)\s*\{").match(body, i) if not depth and (not i or not body[i - 1].isalnum()) else None
            if f and (f[1] == "constructor" or f[1] not in _WORDS):
                head = m[1] if f[1] == "constructor" else "void " + f[1]
                out.append(f"{head}({_params(f[2])}) {{")
                depth, i = 1, f.end()
                continue
            depth += (body[i] == "{") - (body[i] == "}")
            out.append(body[i])
            i += 1
        fields = dict.fromkeys(re.findall(r"\bthis\.(\w+)\s*=[^=]", body))
        declared = "".join(f" var {name};" for name in fields)
        s = f"{s[:m.end()]}{declared}{''.join(out)}{s[end:]}"
    return s


def convert_p5(source: str, title: str = "") -> dict:
    """p5.js source → {"source": plotart Python, "warnings": [...], "ok": is it valid Python}."""
    kept: list[str] = []

    def mask(m):
        text = m.group()
        if m["com"]:
            return "//" + _keep(text[2:], raw=True) if text.startswith("//") else ""
        if m["tpl"]:                                         # `n ${a}` → "n " + str(a)
            parts = re.split(r"\$\{([^{}]*)\}", text[1:-1])
            pieces = [_keep(p) if k % 2 == 0 else p if len(parts) > 1 and any(parts[::2]) else f"str({p})" for k, p in enumerate(parts) if p]
            return "(" + (" + ".join(pieces) or _keep("")) + ")"
        return _keep(text[1:-1].replace("\\'", "'") if text[0] == "'" else text[1:-1], raw=text[0] == '"')

    def _keep(text, raw=False):
        kept.append(text if raw else text.replace('"', '\\"').replace("\n", "\\n"))
        return f"__s{len(kept) - 1}__"

    warnings, s = [], _PART.sub(mask, source)
    code = re.sub(r"//[^\n]*", "", s)
    warnings += [text for pattern, text in MISSING if re.search(pattern, code)]

    s = re.sub(r"\bplotart\.param\b", "param", s)
    s = re.sub(r"===", "==", s).replace("!==", "!=")
    s = re.sub(r"\bMath\.(\w+)", lambda m: MATH.get(m[1], m[1]), s)
    s = re.sub(r"\bconsole\.log\b", "println", s)
    s = re.sub(r"\bcreateCanvas\s*\(\s*(?:windowWidth|innerWidth)\s*,\s*(?:windowHeight|innerHeight)", "createCanvas(800, 800", s)
    s = re.sub(r"\bcreateCanvas\b", "size", s)
    s = re.sub(r"\bfor\s*\(\s*(?:let|const|var)\s+(\w+)\s+of\s+", r"for (var \1 : ", s)
    s = re.sub(r"\.push\s*\(", ".add(", s)
    s = re.sub(r"(\w|\))\.length\b(?!\s*\()", r"\1.size()", s)
    s = re.sub(r"\bfunction\s+(\w+)\s*\(([^()]*)\)", lambda m: f"void {m[1]}({_params(m[2])})", s)
    s = re.sub(r"\b(?:let|const)\b", "var", s)
    s = _objects(_arrays(_vectors(_classes(s))))
    s = re.sub(r"__s(\d+)__", lambda m: '"' + kept[int(m[1])] + '"', re.sub(r"//__s(\d+)__", lambda m: "//" + kept[int(m[1])], s))

    r = convert_pde(s, title)
    text = r["source"].replace("aus Processing (.pde)", "aus p5.js")
    if f"{OBJECT}(" in text:
        lines = text.split("\n")
        at = next((k for k, line in enumerate(lines) if k and line.strip() and not line.startswith("#")), len(lines))
        text = "\n".join(lines[:at]) + "\n" + HELPER + "\n" + "\n".join(lines[at:])
    if warnings:
        lines = text.split("\n")
        text = "\n".join([lines[0], *(f"# Hinweis – {w}" for w in warnings), *lines[1:]])
    try:
        ast.parse(text)
        ok = True
    except SyntaxError:
        ok = False
    return {"source": text, "warnings": warnings + r["warnings"], "ok": ok}
