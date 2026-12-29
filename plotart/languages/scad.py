"""OpenSCAD: read the sliders of a model from its comments and compute it with an installed OpenSCAD.

``breite = 20; // [5:50]`` becomes a slider, exactly like in OpenSCAD's own Customizer
(https://en.wikibooks.org/wiki/OpenSCAD_User_Manual/Customizer). Without an installation the Studio computes the
model in the browser with openscad-wasm (static/langs.js); both get the same ``-D`` definitions from here.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

NO_WINDOW = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}
_ASSIGN = re.compile(r"^\s*(\$?[A-Za-z_]\w*)\s*=\s*(.+?)\s*;[ \t]*(?://\s*(.*))?$")
_NUMBER = re.compile(r"^[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?$")
_STRING = re.compile(r'^"((?:[^"\\]|\\.)*)"$')
SEED_NAMES = ("seed", "samen")
_versions: dict[str, tuple[str, bool]] = {}


class ScadError(RuntimeError):
    pass


# ---------------------------------------------------------------------------- sliders
def _num(text: str):
    v = float(text)
    return int(v) if v == int(v) and "." not in text and "e" not in text.lower() else v


def _spec(name: str, value: str, note: str, about: str) -> dict | None:
    spec = {"name": name, "label": name.replace("_", " "), "help": about, "choices": None,
            "min": None, "max": None, "step": None}
    options = re.match(r"^\[(.*)\]\s*$", note or "")
    inside = options.group(1).strip() if options else ""
    ranged = [p.strip() for p in inside.split(":")]
    is_range = bool(inside) and "," not in inside and all(_NUMBER.match(p) for p in ranged)
    text = _STRING.match(value)
    number = _NUMBER.match(value)
    if value in ("true", "false"):
        return {**spec, "kind": "bool", "default": value == "true"}
    if not text and not number:
        return None                                      # lists and expressions stay as they are
    default = text.group(1).replace('\\"', '"').replace("\\\\", "\\") if text else _num(value)
    if inside and not is_range:                          # [a, b] or [10:klein, 20:groß]
        choices = []
        for part in inside.split(","):
            v, _, label = part.strip().partition(":")
            choices.append([v.strip().strip('"'), (label or v).strip().strip('"')])
        return {**spec, "kind": "choice", "default": str(default), "choices": choices}
    if text:
        return {**spec, "kind": "color" if re.fullmatch(r"#[0-9a-fA-F]{6}", default) else "text", "default": default}
    lo, hi, step = None, None, None
    if is_range:
        nums = [_num(p) for p in ranged]
        lo, hi = (nums[0], nums[-1]) if len(nums) > 1 else (min(0, default), nums[0])
        step = nums[1] if len(nums) == 3 else None
    elif note and _NUMBER.match(note.strip()):           # "// 0.5" is only a step
        step = _num(note.strip())
    if name in ("$fn", "$fa", "$fs"):
        lo, hi = lo if lo is not None else (3 if name == "$fn" else 1), hi if hi is not None else max(200, default)
    whole = isinstance(default, int) and all(v is None or isinstance(v, int) for v in (lo, hi, step))
    if lo is None:
        lo = min(0, default * 3)
        hi = max(10 if whole else 1, default * 3)
    if step is None:
        step = 1 if whole else round((hi - lo) / 200, 6) or 0.001
    return {**spec, "kind": "int" if whole else "float", "default": default, "min": lo, "max": hi, "step": step}


def read_params(source: str) -> list[dict]:
    """Assignments at the start of the file (before the first module or function), as in the Customizer."""
    specs, about = [], ""
    hidden, header = False, True                         # comments at the very top describe the model, not a slider
    for line in source.splitlines():
        s = line.strip()
        section = re.match(r"/\*\s*\[(.*?)\]\s*\*/", s)
        if section:
            hidden = section.group(1).strip().lower() == "hidden"
            continue
        if re.match(r"(module|function)\b", s) or (s.endswith("{") and not s.startswith("//")):
            break
        if s.startswith("//"):
            about = "" if header else s.strip("/ ").strip()
            continue
        header = False
        m = _ASSIGN.match(line)
        if m and not hidden and m.group(1) not in SEED_NAMES and m.group(1) != "$t":
            spec = _spec(m.group(1), m.group(2), (m.group(3) or "").strip(), about)
            if spec and all(spec["name"] != o["name"] for o in specs):
                specs.append(spec)
        about = ""
    return specs


def _literal(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    return json.dumps(str(v), ensure_ascii=False)


def prepare(source: str, params: dict | None = None, seed: int = 1) -> dict:
    """→ {"params": slider specs, "defines": ["breite=30", …], "animated": uses $t}"""
    specs, defines = read_params(source), []
    for s in specs:
        v = (params or {}).get(s["name"], s["default"])
        if v == s["default"] or isinstance(v, (dict, list)):
            continue
        if s["kind"] == "choice" and _NUMBER.match(str(v)) and _NUMBER.match(str(s["default"])):
            v = _num(str(v))
        elif s["kind"] == "bool":
            v = bool(v)
        defines.append(f"{s['name']}={_literal(v)}")
    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", source, flags=re.S)
    for name in SEED_NAMES:
        if re.search(rf"(?m)^\s*{name}\s*=", code):
            defines.append(f"{name}={int(seed)}")
    return {"params": specs, "defines": defines, "animated": bool(re.search(r"\$t\b", code))}


# ---------------------------------------------------------------------------- installed OpenSCAD
def find_openscad() -> str | None:
    env = os.environ.get("PLOTART_OPENSCAD")
    if env:
        return env if Path(env).is_file() else None
    for name in ("openscad-nightly", "openscad.com", "openscad"):
        if shutil.which(name):
            return shutil.which(name)
    places = []
    if sys.platform == "win32":
        for root in filter(None, (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"))):
            places += [Path(root) / d / "openscad.com" for d in ("OpenSCAD (Nightly)", "OpenSCAD")]
        places.append(Path.home() / "scoop/apps/openscad/current/openscad.com")
    elif sys.platform == "darwin":
        places = [Path(r) / "OpenSCAD.app/Contents/MacOS/OpenSCAD" for r in ("/Applications", Path.home() / "Applications")]
    return next((str(p) for p in places if p.is_file()), None)


def about(exe: str) -> tuple[str, bool]:
    """(version, knows the fast Manifold engine)"""
    if exe not in _versions:
        def ask(arg):
            try:
                r = subprocess.run([exe, arg], capture_output=True, text=True, timeout=30, errors="replace",
                                   stdin=subprocess.DEVNULL, **NO_WINDOW)
                return r.stdout + r.stderr
            except (OSError, subprocess.TimeoutExpired):
                return ""
        found = re.search(r"\d{4}\.\d\d(?:\.\d\d)?", ask("--version"))
        _versions[exe] = (found.group() if found else "", "manifold" in ask("--help").lower())
    return _versions[exe]


def status() -> dict:
    exe = find_openscad()
    if exe is None:
        return {"installed": False}
    version, fast = about(exe)
    return {"installed": True, "version": version, "fast": fast}


def run_openscad(source: str, defines: list[str], assets: str | Path | None = None, kind: str = "off",
                 timeout: float = 120.0) -> dict:
    """→ {"text": OFF or SVG text or None, "log", "ms"}; 2D drawings are only possible as SVG, 3D only as OFF/STL."""
    exe = find_openscad()
    if exe is None:
        raise ScadError("OpenSCAD wurde nicht gefunden. Installieren von https://openscad.org/downloads.html oder den "
                        "Pfad in der Umgebungsvariable PLOTART_OPENSCAD angeben.")
    if kind not in ("off", "svg"):
        raise ScadError(f"Unbekanntes Format: {kind}")
    _, fast = about(exe)
    with tempfile.TemporaryDirectory(prefix="plotart_scad_") as tmp:
        folder = Path(tmp)
        (folder / "skizze.scad").write_text(source, encoding="utf-8", newline="\n")
        env = dict(os.environ)
        if assets and Path(assets).is_dir():
            for path in Path(assets).iterdir():
                if path.is_file() and path.name in source and path.name != "skizze.scad":
                    shutil.copy2(path, folder / path.name)
            env["OPENSCADPATH"] = os.pathsep.join(filter(None, (str(assets), env.get("OPENSCADPATH"))))
        cmd = [exe, "-o", str(folder / f"modell.{kind}")]
        if fast:
            cmd.append("--backend=manifold")
        for d in defines:
            cmd += ["-D", str(d)]
        t0 = time.perf_counter()
        try:
            r = subprocess.run([*cmd, str(folder / "skizze.scad")], capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=timeout, cwd=folder, env=env, stdin=subprocess.DEVNULL, **NO_WINDOW)
            log = r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            log = f"ERROR: Abgebrochen, das Modell rechnet länger als {timeout:g} s."
        out = folder / f"modell.{kind}"
        text = out.read_text(encoding="utf-8", errors="replace") if out.is_file() else None
        return {"text": text or None, "log": log, "ms": round((time.perf_counter() - t0) * 1000)}
