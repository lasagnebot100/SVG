"""Einrichtung: was für welche Funktion gebraucht wird, was davon da ist, und wie das Fehlende auf den Computer kommt.

Läuft nur im Server am Computer (Befehle „setup_…“ aus web.py), nicht in der Web-App.
  - Programme (Java, R, Blender …): suchen, Fassung nennen, auf Wunsch über winget (Windows) installieren
  - Grafik: OpenGL und WebGPU in einem eigenen Prozess prüfen, denn ein kaputter Treiber kann Python abstürzen lassen
  - Python-Pakete: Vorschläge nach Zweck, Suche in den 15 000 meistgeladenen Namen, Angaben von pypi.org, was die Skizze importiert

Die Seite nennt immer nur Kennungen aus PROGRAMS, nie Befehle. winget läuft in einem sichtbaren Fenster und
ohne „--accept-…“: Lizenzen und Rückfragen von Windows bestätigt der Mensch dort selbst.
"""
from __future__ import annotations

import ast
import difflib
import functools
import importlib
import importlib.metadata as metadata
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import desktop
from .desktop import DesktopError, Task

NO_WINDOW = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
TASK = Task()                             # installing a program or R packages; Python packages use desktop.TASK


# ------------------------------------------------------------------------- programs
def _java() -> dict:
    from .languages.kotlin import MIN_JAVA, find_java
    path, version = find_java()
    if path:
        return {"state": "ok", "found": f"Java {version}", "path": path}
    if version:
        return {"state": "alt", "found": f"Java {version}", "note": f"Kotlin braucht Java {MIN_JAVA} oder neuer. Das alte Java darf daneben bleiben."}
    return {"state": "fehlt"}


R_PACKAGES = ("jsonlite", "ggplot2", "aRtsy", "svglite")


def _r() -> dict:
    from .languages.r import _version_key, find_rscript
    path = find_rscript()
    if not path:
        return {"state": "fehlt"}
    version = ".".join(map(str, _version_key(path)))
    r = {"state": "ok", "found": "R" if version == "0.0.0" else f"R {version}", "path": path}
    missing = missing_r_packages(path)
    if missing:
        r.update(state="teil", missing=missing, note="Die R-Beispiele brauchen noch: " + ", ".join(missing))
    return r


def _rscript(path: str, code: str, timeout: float | None = 60) -> subprocess.CompletedProcess:
    return subprocess.run([path, "-e", code], capture_output=True, text=True, encoding="utf-8", errors="replace",
                          stdin=subprocess.DEVNULL, timeout=timeout, **NO_WINDOW)


def missing_r_packages(path: str) -> list[str]:
    names = ", ".join(f"'{p}'" for p in R_PACKAGES)
    try:
        out = _rscript(path, f"p <- c({names}); cat('FEHLT', p[!vapply(p, function(x) nzchar(system.file(package = x)), TRUE)])").stdout
    except (OSError, subprocess.SubprocessError):
        return []
    m = re.search(r"FEHLT([^\n]*)", out)
    return [p for p in m[1].split() if p in R_PACKAGES] if m else []


def install_r_packages() -> dict:
    """Into the user's own R library, as R itself would suggest."""
    from .languages.r import find_rscript
    path = find_rscript()
    if not path:
        raise DesktopError("R ist noch nicht installiert")
    missing = missing_r_packages(path)
    if missing:
        TASK.set(text="R lädt " + ", ".join(missing) + ", das dauert ein paar Minuten …")
        names = ", ".join(f"'{p}'" for p in missing)
        p = _rscript(path, "lib <- strsplit(Sys.getenv('R_LIBS_USER'), .Platform$path.sep)[[1]][1]; dir.create(lib, recursive = TRUE, showWarnings = FALSE); "
                           f"install.packages(c({names}), lib = lib, repos = 'https://cloud.r-project.org')", None)
        left = missing_r_packages(path)
        if left:
            last = [x for x in p.stderr.splitlines() if x.strip()][-1:]
            raise DesktopError(f"Nicht geklappt: {', '.join(left)}. {last[0] if last else ''}".strip())
    return {"text": "Die R-Pakete sind da"}


def _simple(find, name: str, version=None):
    def check() -> dict:
        path = find()
        if not path:
            return {"state": "fehlt"}
        if isinstance(path, tuple):
            path = path[0]
        v = version(str(path)) if version else ""
        return {"state": "ok", "found": f"{name} {v}".strip(), "path": str(path)}
    return check


def _processing():
    from .languages.processing import find_processing
    return find_processing()


def _blender():
    from .blender.make import find_blender
    return find_blender() or (importlib.util.find_spec("bpy") and "bpy")


def _openscad():
    from .languages.scad import find_openscad
    return find_openscad()


def _openscad_version(path):
    from .languages.scad import about
    return about(path)[0]


def _inkscape():
    from .apps.programs import find
    return find("inkscape")


def _openframeworks() -> dict:
    from .languages import openframeworks as of
    root, bash = of.find_of(), of._msys()
    if root is None:
        return {"state": "fehlt"}
    r = {"state": "ok", "found": root.name, "path": str(root)}
    if sys.platform == "win32" and bash is None:
        r.update(state="teil", note="Dazu fehlt MSYS2, das openFrameworks unter Windows zum Übersetzen braucht.")
    return r


def _msys() -> dict:
    from .languages.openframeworks import _msys as find
    path = find()
    return {"state": "ok", "found": "MSYS2", "path": str(path)} if path else {"state": "fehlt"}


def _touchdesigner():
    roots = [Path(r"C:\Program Files\Derivative")] if sys.platform == "win32" else [Path("/Applications")]
    hits = [p for root in roots for pattern in ("TouchDesigner*/bin/TouchDesigner.exe", "TouchDesigner.app") for p in root.glob(pattern)]
    return max(hits, default=None)


def _path_version(path: str) -> str:
    m = re.search(r"(\d+\.\d+(?:\.\d+)?)", path)
    return m[1] if m else ""


# key: name, what for, check, id for winget (None = only the page), official page, remark
PROGRAMS: dict[str, dict] = {
    "java": {"name": "Java", "use": "Kotlin-Skizzen", "check": _java, "winget": "EclipseAdoptium.Temurin.25.JDK", "url": "https://adoptium.net/temurin/releases/"},
    "r": {"name": "R", "use": "R-Skizzen mit ggplot2 und aRtsy", "check": _r, "winget": "RProject.R", "url": "https://cran.r-project.org/bin/windows/base/"},
    "processing": {"name": "Processing", "use": "Processing-Skizzen unverändert ausführen", "check": _simple(_processing, "Processing"),
                   "winget": "ProcessingFoundation.Processing", "url": "https://processing.org/download"},
    "blender": {"name": "Blender", "use": "3D-Szenen als .blend-Datei exportieren", "check": _simple(_blender, "Blender", _path_version),
                "winget": "BlenderFoundation.Blender", "url": "https://www.blender.org/download/"},
    "openscad": {"name": "OpenSCAD", "use": "OpenSCAD schneller rechnen; ohne das Programm rechnet das Studio langsamer selbst",
                 "check": _simple(_openscad, "OpenSCAD", _openscad_version), "winget": "OpenSCAD.OpenSCAD", "url": "https://openscad.org/downloads.html"},
    "inkscape": {"name": "Inkscape", "use": "Bilder in Inkscape weiterbearbeiten und zurückholen", "check": _simple(_inkscape, "Inkscape"),
                 "winget": "Inkscape.Inkscape", "url": "https://inkscape.org/release/"},
    "openframeworks": {"name": "openFrameworks", "use": "C++-Skizzen. Unter Windows die Fassung für „msys2“ laden und nach C:\\ entpacken",
                       "check": _openframeworks, "winget": None, "url": "https://openframeworks.cc/download/"},
    "msys2": {"name": "MSYS2", "use": "gehört zu openFrameworks unter Windows", "check": _msys, "winget": "MSYS2.MSYS2", "url": "https://www.msys2.org", "only": "win32"},
    "touchdesigner": {"name": "TouchDesigner", "use": "Live-Verbindung mit TouchDesigner, eingerichtet unter „Verbindungen“",
                      "check": _simple(_touchdesigner, "TouchDesigner"), "winget": None, "url": "https://derivative.ca/download"},
}


def winget() -> str | None:
    return shutil.which("winget") if sys.platform == "win32" else None


def check(key: str) -> dict:
    p = PROGRAMS[key]
    try:
        r = p["check"]()
    except Exception as exc:  # noqa: BLE001 – one odd installation must not hide the others
        r = {"state": "fehlt", "note": f"Ließ sich nicht prüfen ({type(exc).__name__}: {exc})"}
    return {"key": key, "name": p["name"], "use": p["use"], "url": p["url"], "install": bool(p["winget"] and winget()), **r}


def status() -> dict:
    keys = [k for k, p in PROGRAMS.items() if p.get("only", sys.platform) == sys.platform]
    with ThreadPoolExecutor(len(keys)) as pool:
        items = list(pool.map(check, keys))
    return {"app": desktop.active(), "windows": sys.platform == "win32", "winget": bool(winget()), "python": sys.version.split()[0],
            "programs": items, "parts": parts()}


def install(key: str) -> dict:
    """winget in its own window. Whether it worked is decided by looking for the program, not by the exit code."""
    p = PROGRAMS.get(key)
    if not p or not p["winget"]:
        raise DesktopError("Dieses Programm lässt sich nur über seine Web-Seite laden")
    exe = winget()
    if not exe:
        raise DesktopError("Auf diesem Computer fehlt der „App-Installer“ von Windows (winget). Bitte das Programm über seine Web-Seite laden.")

    def work():
        TASK.set(text=f"{p['name']} wird in einem eigenen Fenster installiert. Fragen von Windows bitte dort beantworten.")
        # On success the window closes by itself, after an error it stays so that the message can be read
        code = subprocess.Popen(f'cmd /c ""{exe}" install --id {p["winget"]} --exact --source winget || pause"',
                                creationflags=subprocess.CREATE_NEW_CONSOLE).wait()
        r = check(key)
        if r["state"] in ("fehlt", "alt"):
            raise DesktopError(f"{p['name']} wurde nicht installiert" + (f" (winget meldet {code & 0xFFFFFFFF:#x})" if code else "") + ".")
        return {"text": f"{r['found']} ist bereit"}
    return TASK.run(key, work)


# ------------------------------------------------------------------------- what plotart brings along
PARTS = (("Pillow", "Pillow", "Bilder und PNG"), ("numpy", "numpy", "schnelles Rechnen, Simulationen"), ("shapely", "shapely", "Flächen verbinden, schraffieren"),
         ("moderngl", "moderngl", "Shader"), ("wgpu", "wgpu", "GPU-Partikel"), ("imageio-ffmpeg", "imageio_ffmpeg", "Videos"),
         ("pyserial", "serial", "Plotter, Laser, LED-Streifen"))


def _version(name: str) -> str | None:
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def parts() -> list[dict]:
    return [{"name": n, "use": use, "version": _version(n) or ("" if importlib.util.find_spec(module) else None)} for n, module, use in PARTS]


_GRAPHICS = """
import json
r = {}
try:
    from plotart.sketch.shader import backend
    r["opengl"] = backend().renderer()
except Exception as e:
    r["opengl_error"] = str(e)
print("ERGEBNIS" + json.dumps(r), flush=True)
try:
    from plotart.sketch import gpu
    b = gpu.backend()
    r["webgpu"] = b.adapter if b else None
    r["webgpu_error"] = None if b else gpu._REASON
except Exception as e:
    r["webgpu_error"] = str(e)
print("ERGEBNIS" + json.dumps(r), flush=True)
"""
SOFTWARE = re.compile(r"Basic Render|llvmpipe|SwiftShader|lavapipe|GDI Generic", re.I)


def graphics() -> dict:
    """What the graphics card can do. The last complete line counts, so a crash in the second part keeps the first."""
    root = str(Path(__file__).resolve().parent.parent)
    try:
        out = subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {root!r})\n" + _GRAPHICS], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=60, **NO_WINDOW).stdout
    except subprocess.TimeoutExpired as exc:
        out = (exc.stdout or b"").decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else exc.stdout or ""
    found = re.findall(r"^ERGEBNIS(.*)$", out, re.M)
    r = json.loads(found[-1]) if found else {}

    def item(key, name, use):
        card = r.get(key)
        if not card:
            return {"name": name, "use": use, "state": "fehlt", "note": r.get(key + "_error") or "Die Prüfung ist abgestürzt. Meist hilft ein neuer Grafiktreiber."}
        if SOFTWARE.search(card):
            return {"name": name, "use": use, "state": "teil", "found": card, "note": "Das rechnet der Prozessor, nicht die Grafikkarte. Ein aktueller Grafiktreiber macht es viel schneller."}
        return {"name": name, "use": use, "state": "ok", "found": card}
    return {"graphics": [item("opengl", "Shader (OpenGL)", "Shader-Skizzen und -Bausteine"),
                         item("webgpu", "GPU-Partikel (WebGPU)", "Partikel, Galaxie")]}


# ------------------------------------------------------------------------- Python packages
# name on pypi.org, name in the import, what for, German words to find it by; all checked against the versions of the Windows program
CATALOG = (
    ("Formen und Muster", (
        ("scipy", "scipy", "Voronoi, Delaunay, Kurven glätten, Filter", "mathematik interpolation wissenschaft"),
        ("opensimplex", "opensimplex", "weiches Rauschen in 2D bis 4D", "noise zufall simplex"),
        ("networkx", "networkx", "Netze und Graphen berechnen und anordnen", "graph knoten verbindung"),
        ("pyclipper", "pyclipper", "Umrisse nach innen und außen versetzen, Flächen verrechnen", "offset kontur polygon"),
        ("pymunk", "pymunk", "Physik mit fallenden und stoßenden Körpern", "gravitation kollision"),
        ("sympy", "sympy", "Formeln umformen und lösen", "mathematik gleichung algebra"))),
    ("Bilder", (
        ("opencv-python-headless", "cv2", "Kanten, Konturen und Gesichter in Bildern finden", "opencv kamera bildverarbeitung"),
        ("scikit-image", "skimage", "Bilder zerlegen, filtern, Umrisse holen", "bildverarbeitung segmentierung"),
        ("pillow-heif", "pillow_heif", "Fotos vom iPhone (HEIC) laden", "foto apple heic"),
        ("qrcode", "qrcode", "QR-Codes erzeugen", "code link"))),
    ("Farben", (
        ("colorcet", "colorcet", "gleichmäßige Farbverläufe", "palette farbe colormap"),
        ("coloraide", "coloraide", "Farben umrechnen und mischen (OKLCH, LAB)", "farbe oklab kontrast"),
        ("colour-science", "colour", "Farbmessung und Farbräume", "farbe spektrum wissenschaft"))),
    ("Daten und Karten", (
        ("pandas", "pandas", "Tabellen und CSV-Dateien auswerten", "daten excel csv"),
        ("matplotlib", "matplotlib", "Diagramme und wissenschaftliche Grafiken", "diagramm plot kurve"),
        ("geopandas", "geopandas", "Landkarten und Geodaten", "karte gis shapefile"),
        ("osmnx", "osmnx", "Straßennetze aus OpenStreetMap", "karte stadt strassen osm"),
        ("skyfield", "skyfield", "Sterne, Planeten und ihre Bahnen", "astronomie himmel mond"),
        ("scikit-learn", "sklearn", "Daten gruppieren, Farben bündeln (k-Means)", "cluster lernen statistik"))),
    ("Plotter, CAD und 3D", (
        ("vpype", "vpype", "Plotter-Dateien sortieren und verbinden", "svg stift linien"),
        ("svgpathtools", "svgpathtools", "SVG-Pfade lesen und zerlegen", "svg kurve bezier"),
        ("ezdxf", "ezdxf", "DXF-Dateien für CAD und Laser", "cad autocad laser"),
        ("fonttools", "fontTools", "Schriften auslesen und verändern", "schrift font buchstaben"),
        ("trimesh", "trimesh", "3D-Modelle laden, prüfen, schneiden", "stl obj mesh körper"),
        ("manifold3d", "manifold3d", "3D-Körper verbinden und abziehen", "boolean mesh körper"))),
    ("Ton und Musik", (
        ("librosa", "librosa", "Musik zerlegen: Takt, Tonhöhe, Klangfarbe", "audio beat analyse"),
        ("sounddevice", "sounddevice", "Ton aufnehmen und abspielen", "mikrofon audio"),
        ("mido", "mido", "MIDI-Dateien lesen und schreiben", "midi noten"),
        ("LinkPython-extern", "link", "Ableton Link: gemeinsamer Takt mit Musikprogrammen", "ableton takt tempo"),
        ("ndi-python", "NDIlib", "NDI: Bild an andere Computer senden", "video stream obs"))),
    ("Tempo", (
        ("numba", "numba", "langsame Schleifen stark beschleunigen", "schnell geschwindigkeit"),
        ("taichi", "taichi", "Simulationen auf der Grafikkarte", "gpu physik partikel"))),
)
IMPORTS = {module: name for _, group in CATALOG for name, module, *_ in group} | {
    "PIL": "Pillow", "serial": "pyserial", "yaml": "PyYAML", "bs4": "beautifulsoup4", "OpenGL": "PyOpenGL", "usb": "pyusb", "Box2D": "Box2D",
    "pythonosc": "python-osc", "stl": "numpy-stl", "dateutil": "python-dateutil", "cairo": "pycairo", "skia": "skia-python", "attr": "attrs"}
NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?")


def normal(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


@functools.cache
def popular() -> tuple[str, ...]:
    """The 15 000 most downloaded packages, most popular first (tools/build_pypi_names.py)."""
    return tuple((Path(__file__).parent / "pypi_names.txt").read_text(encoding="utf-8").split())


def installed() -> dict[str, dict]:
    own = desktop.packages_dir() if desktop.active() else None
    found: dict[str, dict] = {}
    for d in metadata.distributions():
        name = d.metadata["Name"]
        if name and normal(name) not in found:           # the first one on sys.path is the one that gets imported
            found[normal(name)] = {"name": name, "version": d.version, "own": own is not None and Path(str(d.locate_file(""))) == own}
    return found


def packages(source: str = "", lang: str = "python", folder: Path | None = None) -> dict:
    importlib.invalidate_caches()
    have = installed()
    groups = [{"title": title, "items": [{"name": n, "use": use, "version": have.get(normal(n), {}).get("version")} for n, _, use, _ in items]}
              for title, items in CATALOG]
    return {"app": desktop.active(), "groups": groups, "needed": needed(source, folder) if lang == "python" else [],
            "own": sorted((p for p in have.values() if p["own"]), key=lambda p: p["name"].lower())}


def needed(source: str, folder: Path | None = None) -> list[dict]:
    """What the open sketch imports and this Python does not have."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return []
    names = {a.name.split(".")[0]: 1 for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    names |= {n.module.split(".")[0]: 1 for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module and not n.level}
    known, out = {normal(p) for p in popular()}, []
    for module in names:
        if module in sys.stdlib_module_names or folder and ((folder / f"{module}.py").is_file() or (folder / module).is_dir()):
            continue
        try:
            if importlib.util.find_spec(module):
                continue
        except (ValueError, ImportError):
            pass
        name = IMPORTS.get(module) or module
        out.append({"module": module, "name": name, "known": module in IMPORTS or normal(name) in known})
    return out


def search(query: str) -> dict:
    """Suggestions first, then the popular names, similar spellings when there is nothing else."""
    q = query.strip().lower()
    if len(q) < 2:
        return {"items": []}
    have, key = installed(), normal(q)
    use = {normal(n): (n, u) for _, group in CATALOG for n, _, u, _ in group}
    hits = [normal(n) for _, group in CATALOG for n, m, u, words in group if key in normal(n) or q in f"{m} {u} {words}".lower()]
    wrong = {normal(m) for m, n in IMPORTS.items() if normal(m) != normal(n)}       # „sklearn“ is only a placeholder for scikit-learn
    names = [n for n in map(normal, popular()) if n not in wrong]
    hits += [n for n in names if n == key] + [n for n in names if n.startswith(key)] + [n for n in names if key in n]
    if not hits:
        close = difflib.get_close_matches(key, [*names, *wrong], 5, 0.75)
        by_import = {normal(m): normal(n) for m, n in IMPORTS.items()}
        hits = [by_import.get(n, n) for n in close]
    hits = sorted(dict.fromkeys(hits), key=lambda n: n != key)[:20]
    pretty = {normal(n): n for n in popular()}
    return {"items": [{"name": use.get(n, (pretty.get(n, n), ""))[0], "use": use.get(n, ("", ""))[1], "version": have.get(n, {}).get("version")} for n in hits],
            "exact": key in hits}


def info(name: str) -> dict:
    """What pypi.org says about a package, and whether there is a finished file for this Python."""
    name = name.strip()
    if not NAME.fullmatch(name):
        raise DesktopError("Bitte nur den Namen eines Pakets eingeben, zum Beispiel scipy")
    try:
        req = urllib.request.Request(f"https://pypi.org/pypi/{name}/json", headers={"User-Agent": "plotart"})
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.load(r)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise DesktopError(f"„{name}“ gibt es auf pypi.org nicht.") from exc
        raise DesktopError(f"pypi.org antwortet nicht wie erwartet (Fehler {exc.code}).") from exc
    except (OSError, ValueError) as exc:
        raise DesktopError("Keine Verbindung zu pypi.org. Ist der Computer im Internet?") from exc
    d = data["info"]
    file = _fitting(data.get("urls") or [], d.get("requires_python"))
    text = str(d.get("license_expression") or d.get("license") or "").strip()
    return {"name": d["name"], "version": d["version"], "summary": str(d.get("summary") or "")[:300], "license": text if len(text) < 60 else "",
            "url": f"https://pypi.org/project/{d['name']}/", "fits": file is not None, "bytes": (file or {}).get("size") or 0,
            "popular": normal(d["name"]) in {normal(n) for n in popular()}, "installed": installed().get(normal(name), {}).get("version")}


def _fitting(files: list[dict], requires: str | None) -> dict | None:
    try:
        from pip._vendor.packaging.specifiers import SpecifierSet
        from pip._vendor.packaging.tags import sys_tags
        from pip._vendor.packaging.utils import parse_wheel_filename
        if requires and not SpecifierSet(requires).contains(".".join(map(str, sys.version_info[:3]))):
            return None
    except Exception:  # noqa: BLE001 – no pip here, or an odd version: pip itself decides later
        return next((f for f in files if f.get("packagetype") == "bdist_wheel"), None)
    mine = set(sys_tags())
    for f in files:
        try:
            if f.get("packagetype") == "bdist_wheel" and mine & parse_wheel_filename(f["filename"])[3]:
                return f
        except ValueError:
            continue
    return None


# ------------------------------------------------------------------------- commands of the Studio
def run_command(cmd: str, req: dict, folder: Path) -> dict | None:
    try:
        key = str(req.get("key") or "")
        if cmd == "setup_status":
            return {"program": check(key)} if key in PROGRAMS else status()
        if cmd == "setup_graphics":
            return graphics()
        if cmd == "setup_install":
            return install(key)
        if cmd == "setup_r_packages":
            return TASK.run("r-pakete", install_r_packages)
        if cmd == "setup_task":
            return TASK.status()
        if cmd == "setup_packages":
            return packages(str(req.get("source") or ""), str(req.get("lang") or "python"), folder)
        if cmd == "setup_search":
            return search(str(req.get("query") or ""))
        if cmd == "setup_package":
            return info(str(req.get("name") or ""))
    except DesktopError as exc:
        return {"error": str(exc)}
    return None
