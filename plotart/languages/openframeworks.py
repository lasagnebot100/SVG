"""openFrameworks (C++): build a sketch with an installed openFrameworks and collect its pictures.

The user downloads openFrameworks (MIT, https://openframeworks.cc/download) once. The sketch is one file with a
``class ofApp``; plotart puts it into the project ``apps/plotart/studio`` of that installation, builds it with make
and runs it with a hidden window. ``of_src/plotart.h`` brings sliders (``plotart::param``) and saves the pictures.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

SRC = Path(__file__).resolve().parent / "of_src"
PROJECT = "apps/plotart/studio"
MAX_FRAMES = 600
CORE_TIMEOUT = 45 * 60                                   # the first build compiles all of openFrameworks
BUILD_TIMEOUT = 10 * 60
NO_WINDOW = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}
_lock = threading.Lock()
_progress = ""


class OFError(RuntimeError):
    pass


# ---------------------------------------------------------------------------- where it is
def _is_of(path: Path) -> bool:
    return (path / "libs/openFrameworks/ofMain.h").is_file() and (path / "libs/openFrameworksCompiled/project").is_dir()


def _version_key(path: Path):
    return [int(n) for n in re.findall(r"\d+", path.name)[:3]]


def find_of() -> Path | None:
    env = os.environ.get("PLOTART_OF")
    if env:
        return Path(env) if _is_of(Path(env)) else None
    home = Path.home()
    roots = [home, home / "Documents", home / "Downloads", home / "Desktop", home / "Applications", Path("/opt"), Path("/Applications")]
    if sys.platform == "win32":
        roots += [Path("C:/"), Path("C:/dev"), Path("D:/")]
    found = []
    for root in roots:
        try:
            for path in [*root.glob("of_v*"), *root.glob("openFrameworks*"), *root.glob("openframeworks*")]:
                # Windows unpacks a ZIP into a folder of the same name
                found += [p for p in (path, path / path.name) if _is_of(p)]
        except OSError:
            continue
    return max(found, key=_version_key) if found else None


def _msys() -> Path | None:
    """bash of MSYS2, which the Windows version of openFrameworks for "msys2" needs."""
    places = [os.environ.get("PLOTART_MSYS2"), "C:/msys64", str(Path.home() / "scoop/apps/msys2/current")]
    return next((Path(p) / "usr/bin/bash.exe" for p in places if p and (Path(p) / "usr/bin/bash.exe").is_file()), None)


def _core_ready(root: Path) -> bool:
    lib = root / "libs/openFrameworksCompiled/lib"
    return any(p.stat().st_size > 1000 for p in lib.glob("*/*penFrameworks*.a") if "Debug" not in p.name) if lib.is_dir() else False


def status() -> dict:
    root = find_of()
    if root is None:
        return {"installed": False, "message": NOT_FOUND}
    return {"installed": True, "folder": str(root), "ready": _core_ready(root), "message": _progress or "openFrameworks rechnet …"}


NOT_FOUND = ("openFrameworks wurde nicht gefunden. Herunterladen von https://openframeworks.cc/download, entpacken und den "
             "Ordner in der Umgebungsvariable PLOTART_OF angeben.")


def _report(text: str):
    global _progress
    _progress = text


# ---------------------------------------------------------------------------- the project
def canvas_size(source: str) -> tuple[int, int]:
    m = re.search(r"\b(?:ofSetupOpenGL|ofSetWindowShape|setSize)\s*\(\s*(\d+)\s*,\s*(\d+)", source)
    w, h = (int(m.group(1)), int(m.group(2))) if m else (800, 800)
    return max(16, min(w, 8192)), max(16, min(h, 8192))


def gl_version(source: str) -> tuple[int, int]:
    m = re.search(r"\bsetGLVersion\s*\(\s*(\d)\s*,\s*(\d)", source)
    if m:
        return int(m.group(1)), int(m.group(2))
    return (3, 2) if re.search(r"#version\s+(?:150|3\d0|4\d0)", source) else (2, 1)


def is_still(source: str) -> bool:
    """Nothing in the code can change from picture to picture."""
    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", source, flags=re.S)
    return not re.search(r"\bupdate\s*\(|ofGet(?:FrameNum|Elapsed|LastFrame|System|Unix)|ofGetMouse|ofRandom|\bstatic\b|\+\+(?!\s*[)\w])|\+=", code) \
        or "plotart::still" in code


def _write(path: Path, text: str):
    """Only touch changed files, make would build them again."""
    if not path.is_file() or path.read_text(encoding="utf-8", errors="replace") != text:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")


def write_project(root: Path, source: str) -> Path:
    project = root / PROJECT
    (project / "bin/data").mkdir(parents=True, exist_ok=True)
    template = root / "scripts/templates" / {"win32": "msys2", "darwin": "macos"}.get(sys.platform, "linux64")
    makefile = template / "Makefile"
    _write(project / "Makefile", makefile.read_text(encoding="utf-8") if makefile.is_file() else
           "include config.make\ninclude $(OF_ROOT)/libs/openFrameworksCompiled/project/makefileCommon/compile.project.mk\n")
    _write(project / "config.make", "OF_ROOT = ../../..\nPROJECT_LDFLAGS = -Wl,-rpath=./libs\n" if sys.platform.startswith("linux")
           else "OF_ROOT = ../../..\n")
    names = sorted({m for m in re.findall(r'#include\s*[<"](ofx\w+)', source)})
    folders = [n for n in names if (root / "addons" / n).is_dir()]
    if (root / "addons").is_dir():                       # ofxPanel.h belongs to ofxGui, for example
        for n in set(names) - set(folders):
            folders += [p.parent.parent.name for p in (root / "addons").glob(f"*/src/{n}.h")][:1]
    _write(project / "addons.make", "".join(f"{n}\n" for n in sorted(set(folders))))
    (w, h), (major, minor) = canvas_size(source), gl_version(source)
    main = (SRC / "main.cpp").read_text(encoding="utf-8")
    for key, value in (("WIDTH", w), ("HEIGHT", h), ("GL_MAJOR", major), ("GL_MINOR", minor)):
        main = main.replace(f"__{key}__", str(value))
    _write(project / "src/main.cpp", main)
    _write(project / "src/plotart.h", (SRC / "plotart.h").read_text(encoding="utf-8"))
    _write(project / "src/ofApp.h", '#pragma once\n#include "ofMain.h"\n')      # for sketches made of two files
    # the sketch's own main() is compiled but not called; as "auto" it may end without a return, as a real main() may
    source = re.sub(r"\bint(\s+main\s*\()", r"auto\1", source)
    _write(project / "src/skizze.cpp.inc", '#line 1 "skizze.cpp"\n' + source.replace("\r\n", "\n") + "\n")
    return project


_COMPILE_ERROR = re.compile(r"skizze\.cpp:(\d+):(?:\d+:)?\s*(?:fatal )?error:\s*(.*)")
_LINK_ERROR = re.compile(r"undefined reference to [`'](.+?)'|Undefined symbols")


def compile_error(log: str) -> dict:
    m = _COMPILE_ERROR.search(log)
    if m:
        return {"line": int(m.group(1)), "message": m.group(2).strip()}
    m = re.search(r"\berror:\s*(.*)", log)
    if m:
        text = m.group(1).strip()
        if "ofApp" in text:
            text = "Im Code fehlt „class ofApp : public ofBaseApp { … };“ mit setup() und draw()."
        return {"line": None, "message": text}
    m = _LINK_ERROR.search(log)
    if m:
        return {"line": None, "message": f"Beim Verbinden fehlt: {m.group(1) or 'eine Funktion'}. Wurde sie nur angekündigt, aber nicht geschrieben?"}
    tail = [l for l in log.splitlines() if l.strip()][-3:]
    return {"line": None, "message": "Das Programm ließ sich nicht bauen. " + " · ".join(tail)}


def _make(project: Path, timeout: float) -> tuple[int, str]:
    jobs = max(1, (os.cpu_count() or 2) - 1)
    env = dict(os.environ)
    if sys.platform == "win32":
        bash = _msys()
        if bash is None:
            raise OFError("Unter Windows braucht openFrameworks hier MSYS2 (https://www.msys2.org) und die openFrameworks-Fassung "
                          "„msys2“. Liegt MSYS2 nicht unter C:\\msys64, den Ordner in PLOTART_MSYS2 angeben.")
        env.update(MSYSTEM=env.get("PLOTART_MSYSTEM", "UCRT64"), CHERE_INVOKING="1")
        cmd = [str(bash), "-lc", f"make -j{jobs} Release"]
    else:
        if not shutil.which("make"):
            raise OFError("Zum Bauen fehlt „make“. " + ("Im Terminal xcode-select --install ausführen."
                          if sys.platform == "darwin" else "Die Skripte in scripts/linux/<System>/ von openFrameworks richten alles ein."))
        cmd = ["make", f"-j{jobs}", "Release"]
    proc = subprocess.Popen(cmd, cwd=project, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace", start_new_session=sys.platform != "win32", **NO_WINDOW)
    timer = threading.Timer(timeout, _kill, [proc])
    timer.start()
    log, n = [], 0
    try:
        for line in proc.stdout:
            log.append(line)
            if line.startswith("Compiling"):
                n += 1
                if n > 6:
                    _report(f"openFrameworks wird einmalig übersetzt, Datei {n} …")
        return proc.wait(), "".join(log)
    finally:
        timer.cancel()
        if proc.poll() is None:
            _kill(proc)
        proc.stdout.close()


def _kill(proc):
    try:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True, **NO_WINDOW)
        else:
            os.killpg(proc.pid, 9)
    except OSError:
        pass


def _program(project: Path) -> Path | None:
    for p in (project / "bin/studio", project / "bin/studio.exe", project / "bin/studio.app/Contents/MacOS/studio"):
        if p.is_file():
            return p
    return None


# ---------------------------------------------------------------------------- run
def run_of(source: str, params: dict | None = None, seed: int = 1, frames: int | None = None, timeout: float = 120.0,
           assets: str | Path | None = None) -> dict:
    """→ {"frames": [png …], "width", "height", "fps", "log", "error", "params", "ms"}"""
    from .processing import _png_size
    from .r import _parse_specs
    root = find_of()
    if root is None:
        raise OFError(NOT_FOUND)
    frames = 1 if is_still(source) else max(1, min(MAX_FRAMES, int(frames or 120)))
    with _lock:
        t0 = time.perf_counter()
        ready = _core_ready(root)
        _report("C++ wird übersetzt …" if ready else "openFrameworks wird einmalig übersetzt, das dauert einige Minuten …")
        project = write_project(root, source)
        if assets and Path(assets).is_dir():
            for path in Path(assets).iterdir():
                if path.is_file() and path.name in source:
                    shutil.copy2(path, project / "bin/data" / path.name)
        # only sliders or seed changed: the program is still the right one
        parts = sorted(p for p in (project / "src").iterdir() if p.is_file()) + [project / "addons.make"]
        stamp, mark = project / "bin/plotart.txt", hashlib.sha256(b"\0".join(p.read_bytes() for p in parts)).hexdigest()
        program, code, log = _program(project), 0, ""
        if program is None or not stamp.is_file() or stamp.read_text() != mark:
            if program is not None:                      # a failed build must not run the previous sketch
                program.unlink()
            code, log = _make(project, BUILD_TIMEOUT if ready else CORE_TIMEOUT)
            program = _program(project)
            if code == 0 and program is not None:
                stamp.write_text(mark)
        result = {"frames": [], "width": None, "height": None, "fps": 30, "log": "", "error": None, "params": [], "ms": 0}
        if code != 0 or program is None:
            return {**result, "error": compile_error(log)}
        _report("openFrameworks zeichnet …")
        with tempfile.TemporaryDirectory(prefix="plotart_of_") as tmp:
            out = Path(tmp)
            values = {k: v for k, v in (params or {}).items() if not k.startswith("__")}
            rows = [f"{k}\t{str(v).lower() if isinstance(v, bool) else v}" for k, v in values.items()]
            (out / "values.tsv").write_text("".join(re.sub(r"[\r\n]", " ", r) + "\n" for r in rows), encoding="utf-8")
            env = {**os.environ, "PLOTART_OUT": out.as_posix(), "PLOTART_VALUES": str(out / "values.tsv"), "PLOTART_SEED": str(int(seed)),
                   "PLOTART_PARAMS": str(out / "params.tsv"), "PLOTART_FRAMES": str(frames), "PLOTART_LIMIT": str(timeout * 0.7)}
            cmd = [str(program)]
            if sys.platform == "win32" and _msys():      # its DLLs
                env["PATH"] = os.pathsep.join([str(_msys().parents[2] / env.get("PLOTART_MSYSTEM", "UCRT64").lower() / "bin"), env["PATH"]])
            elif sys.platform.startswith("linux") and not (env.get("DISPLAY") or env.get("WAYLAND_DISPLAY")) and shutil.which("xvfb-run"):
                cmd = ["xvfb-run", "-a", *cmd]
            proc = subprocess.Popen(cmd, cwd=program.parent, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    text=True, encoding="utf-8", errors="replace", start_new_session=sys.platform != "win32", **NO_WINDOW)
            late = False
            try:
                log = proc.communicate(timeout=timeout)[0]
            except subprocess.TimeoutExpired:
                _kill(proc)
                log, late = proc.communicate()[0], True
            result["log"] = "\n".join(l for l in log.splitlines() if l.strip())[-20000:]
            result["params"] = _parse_specs(out / "params.tsv")
            pngs = [p.read_bytes() for p in sorted(out.glob("bild-*.png"))]
            if late and pngs:
                pngs = pngs[:-1]                         # the last one may be incomplete
            result["frames"] = pngs
            if pngs:
                result["width"], result["height"] = _png_size(pngs[0])
            if late:
                result["error"] = {"line": None, "message": f"Abgebrochen: Das Programm lief länger als {timeout:g} s."}
            elif proc.returncode or not pngs:
                result["error"] = {"line": None, "message": "Das Programm ist abgestürzt." if proc.returncode else "Das Programm hat kein Bild gezeichnet."}
        result["ms"] = round((time.perf_counter() - t0) * 1000)
        return result
