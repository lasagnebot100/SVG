"""Processing libraries: search the official list, install into the sketchbook, find what a sketch needs.

The list is the database behind Processing's own Contribution Manager
(https://github.com/processing/processing-contributions). It is read from there when needed and kept for a
week in the user's cache folder; nothing of it is shipped with plotart. Libraries go to
``<sketchbook>/libraries`` like those installed with Processing itself, so both programs see the same ones.
Only libraries from the list (or EXTRAS) can be installed, never an address sent by a web page.

``pde_imports.json`` maps library ids to their Java packages (made by tools/build_pde_imports.py), so that
``import controlP5.*;`` leads to the right library.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

LIST_URL = "https://raw.githubusercontent.com/processing/processing-contributions/main/contributions.yaml"
MAX_AGE = 7 * 24 * 3600
MAX_DOWNLOAD = 800 * 1024 * 1024
MAX_UNPACKED = 3 * 1024 * 1024 * 1024
PACKAGES_FILE = Path(__file__).with_name("pde_imports.json")

# useful, but no longer (reachable) in the official list
EXTRAS = [{"id": "toxiclibs", "name": "toxiclibs", "authors": "Karsten Schmidt", "version": "0021",
           "categories": ["Geometry", "Simulation", "Math"], "url": "https://github.com/postspectacular/toxiclibs",
           "sentence": "Geometry, particle physics, volumes, colour and automata for generative design (LGPL).",
           "download": "https://github.com/postspectacular/toxiclibs/releases/download/0021/toxiclibs-complete-0021.zip"}]

# part of Java or of every Processing installation
_BUILTIN = ("java", "javax", "org.w3c", "org.xml", "processing.core", "processing.data", "processing.event",
            "processing.opengl", "processing.awt", "processing.javafx", "processing.net", "processing.pdf",
            "processing.svg", "processing.serial", "processing.dxf", "processing.io", "com.jogamp")

CATEGORY_NAMES = {"3D": "3D", "Animation": "Animation", "Compilation": "Sammlung", "Data": "Daten", "GUI": "Bedienung",
                  "Geometry": "Geometrie", "Hardware": "Hardware", "I/O": "Ein- und Ausgabe", "Language": "Sprache",
                  "Math": "Mathematik", "Other": "Sonstiges", "Simulation": "Simulation", "Sound": "Ton",
                  "Typography": "Schrift", "Utilities": "Helfer", "Video & Vision": "Video und Bilderkennung"}


class LibraryError(RuntimeError):
    pass


# ---------------------------------------------------------------------------- the list
def cache_dir() -> Path:
    env = os.environ.get("PLOTART_CACHE")
    if env:
        return Path(env)
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local") / "plotart"
    if sys.platform == "darwin":
        return Path.home() / "Library/Caches/plotart"
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "plotart"


def _open(url: str, timeout: float = 30):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "plotart"}), timeout=timeout)


def _scalar(lines: list[str]) -> str:
    """A YAML scalar that may be folded over several lines."""
    first = lines[0].strip()
    if first[:1] in "|>" and len(first) <= 2 and first:
        rest = [l[4:] for l in lines[1:]]
        return ("\n" if first[0] == "|" else " ").join(rest).strip()
    text = ""
    glue = ""
    for raw in lines:
        s = raw.strip()
        if not s and not text:                          # the value starts on the next line
            continue
        if not s:
            text, glue = text + "\n", ""
            continue
        text, glue = text + glue + s, " "
        if text[:1] == '"' and s.endswith("\\"):       # escaped line break: joined without a space
            text, glue = text[:-1], ""
    if text[:1] == "'" and text[-1:] == "'" and len(text) > 1:
        return text[1:-1].replace("''", "'")
    if text[:1] == '"' and text[-1:] == '"' and len(text) > 1:
        body = re.sub(r"\\x([0-9a-fA-F]{2})", r"\\u00\1", text[1:-1]).replace("\\ ", " ")
        try:
            return json.loads(f'"{body}"', strict=False)
        except ValueError:
            return body
    return "" if text in ("null", "~") else text


def parse_list(text: str) -> list[dict]:
    """contributions.yaml → entries. Reads just the layout of that generated file, not YAML in general."""
    out = []
    for block in re.split(r"(?m)^- (?=id:)", text)[1:]:
        entry, key, lines = {}, None, []

        def close():
            if key is None:
                return
            if key == "override":
                sub: dict = {}
                name = None
                for l in lines[1:]:
                    if (m := re.match(r"    (\w+):\s*(.*)$", l)):
                        name = m.group(1)
                        sub[name] = _scalar([m.group(2)]) if m.group(2) else []
                    elif (m := re.match(r"    - (.*)$", l)) and isinstance(sub.get(name), list):
                        sub[name].append(_scalar([m.group(1)]))
                entry[key] = sub
            elif not lines[0].strip() and len(lines) > 1 and lines[1].startswith("  - "):
                entry[key] = [_scalar([l[4:]]) for l in lines[1:] if l.startswith("  - ")]
            else:
                entry[key] = _scalar(lines)

        for line in ("  " + block).splitlines():
            m = re.match(r"  ([A-Za-z][\w.]*):(?: (.*))?$", line)
            if m:
                close()
                key, lines = m.group(1), [m.group(2) or ""]
            else:
                lines.append(line)
        close()
        out.append(entry)
    return out


def _number(value) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def catalogue(refresh: bool = False) -> list[dict]:
    """Installable libraries, from the cache or the net."""
    path = cache_dir() / "processing-libraries.yaml"
    fresh = path.is_file() and time.time() - path.stat().st_mtime < MAX_AGE
    if refresh or not fresh:
        try:
            with _open(LIST_URL) as r:
                data = r.read(20 * 1024 * 1024)
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".neu")
            tmp.write_bytes(data)
            tmp.replace(path)
        except OSError as exc:
            if not path.is_file():
                raise LibraryError(f"Die Liste der Processing-Bibliotheken ist gerade nicht erreichbar ({exc}).") from exc
    out = []
    for e in parse_list(path.read_text(encoding="utf-8")):
        over = {k: v for k, v in (e.get("override") or {}).items() if v}
        e = {**e, **over}
        top = _number(e.get("maxRevision"))
        # revision 1269 = Processing 4.0; "up to 228" means Processing 2
        if e.get("type") != "library" or e.get("status") != "VALID" or not e.get("download") or 0 < top < 1269:
            continue
        cats = e.get("categories") if isinstance(e.get("categories"), list) else []
        out.append({"id": str(e["id"]), "name": e.get("name", "").strip(), "sentence": e.get("sentence", ""),
                    "authors": re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", e.get("authors", "")),
                    "url": e.get("url", ""), "version": e.get("prettyVersion") or e.get("version", ""),
                    "revision": _number(e.get("version")), "download": e["download"].strip(),
                    "categories": [CATEGORY_NAMES.get(c, c) for c in cats]})
    for e in EXTRAS:
        out.append({"revision": 0, **e, "categories": [CATEGORY_NAMES.get(c, c) for c in e["categories"]]})
    return sorted(out, key=lambda e: e["name"].lower())


def packages() -> dict[str, list[str]]:
    try:
        return json.loads(PACKAGES_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


# ---------------------------------------------------------------------------- the sketchbook
def _preferences_file() -> Path:
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA") or Path.home() / "AppData/Roaming") / "Processing/preferences.txt"
    if sys.platform == "darwin":
        return Path.home() / "Library/Processing/preferences.txt"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "processing/preferences.txt"


def _documents() -> Path:
    if sys.platform == "win32":                       # may have been moved, for example into OneDrive
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
                return Path(os.path.expandvars(winreg.QueryValueEx(k, "Personal")[0]))
        except OSError:
            pass
    return Path.home() / "Documents"


def sketchbook() -> Path:
    env = os.environ.get("PLOTART_SKETCHBOOK")
    if env:
        return Path(env)
    try:
        text = _preferences_file().read_text(encoding="utf-8", errors="replace")
        for key in ("sketchbook.path.four", "sketchbook.path.three"):
            m = re.search(rf"^{re.escape(key)}=(.+)$", text, re.M)
            if m and Path(m.group(1).strip()).is_dir():
                return Path(m.group(1).strip())
    except OSError:
        pass
    return _documents() / "Processing" if sys.platform in ("win32", "darwin") else Path.home() / "sketchbook"


def _properties(folder: Path) -> dict:
    try:
        text = (folder / "library.properties").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}
    return {m.group(1): m.group(2).strip() for m in re.finditer(r"(?m)^\s*(\w+)\s*=\s*(.*?)\s*$", text)}


def jar_packages(jar) -> set[str]:
    try:
        with zipfile.ZipFile(jar) as z:
            return {n.rpartition("/")[0].replace("/", ".") for n in z.namelist()
                    if n.endswith(".class") and "/" in n and not n.startswith("META-INF")}
    except (OSError, zipfile.BadZipFile):
        return set()


def _main_jars(folder: Path) -> list[Path]:
    """The library's own JAR (named like its folder); others in there are parts it brings along."""
    own = folder / "library" / f"{folder.name}.jar"
    return [own] if own.is_file() else sorted((folder / "library").glob("*.jar"))


def installed() -> list[dict]:
    root = sketchbook() / "libraries"
    out = []
    if not root.is_dir():
        return out
    for folder in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        if folder.name == "old" or not (folder / "library").is_dir():
            continue
        props = _properties(folder)
        found = set()
        for jar in (folder / "library").glob("*.jar"):
            found |= jar_packages(jar)
        out.append({"folder": folder.name, "name": props.get("name") or folder.name,
                    "version": props.get("prettyVersion") or props.get("version", ""),
                    "revision": _number(props.get("version")), "packages": sorted(found),
                    "sentence": props.get("sentence", ""), "examples": len(_example_files(folder))})
    return out


# ---------------------------------------------------------------------------- what a sketch needs
_IMPORT = re.compile(r"^\s*import\s+(?:static\s+)?([\w.]+?)(?:\.\*)?\s*;", re.M)


def _imports(source: str) -> list[tuple[str, int]]:
    code = re.sub(r"/\*.*?\*/|//[^\n]*", lambda m: re.sub(r"[^\n]", " ", m.group()), source, flags=re.S)
    return [(m.group(1), code.count("\n", 0, m.start(1)) + 1) for m in _IMPORT.finditer(code)]


def _covers(package: str, name: str) -> bool:
    return name == package or name.startswith(package + ".")


def missing(source: str) -> list[dict]:
    """Imports without an installed library: [{"package", "line", "id", "name"}] (id None = unknown library)."""
    wanted = [(p, l) for p, l in _imports(source) if not any(_covers(b, p) for b in _BUILTIN)]
    if not wanted:
        return []
    have = {p for lib in installed() for p in lib["packages"]}
    known = packages()
    out = []
    for name, line in wanted:
        if any(_covers(p, name) for p in have):
            continue
        hits = [(len(p), lib) for lib, info in known.items() for p in info["packages"] if _covers(p, name)]
        best = max(hits, default=(0, None))[1]
        if not any(o["id"] == best and best for o in out):
            out.append({"package": name, "line": line, "id": best, "name": known[best]["name"] if best else None})
    return out


# ---------------------------------------------------------------------------- install and remove
_LOCK = threading.Lock()
STATUS = {"message": "", "done": 0, "total": 0}


def _roots(names: list[str]) -> dict[str, str]:
    """Library folders in a ZIP: {path inside the ZIP ("" or "a/b/"): folder name}."""
    out = {}
    for n in names:
        m = re.match(r"^(.*?/)?library/([^/]+)\.jar$", n)
        if m and not n.startswith("__MACOSX/"):
            root = m.group(1) or ""
            out.setdefault(root, root.rstrip("/").rpartition("/")[2] or m.group(2))
    return {r: name for r, name in out.items() if not any(r != o and r.startswith(o) for o in out if o)}


def _unpack(zip_path: Path, target: Path) -> list[str]:
    """Unpack the libraries of a ZIP; only files below their own folder, no links."""
    with zipfile.ZipFile(zip_path) as z:
        infos = {i.filename.replace("\\", "/"): i for i in z.infolist()}
        if sum(i.file_size for i in infos.values()) > MAX_UNPACKED:
            raise LibraryError("Das Archiv ist entpackt zu groß.")
        roots = _roots(list(infos))
        if not roots:
            raise LibraryError("Im Archiv steckt keine Processing-Bibliothek.")
        for root, name in roots.items():
            if not re.fullmatch(r"[\w][\w .+-]*", name):
                raise LibraryError(f"Unzulässiger Ordnername im Archiv: {name!r}")
            base = (target / name).resolve()
            for path, info in infos.items():
                rel = path[len(root):]
                if not path.startswith(root) or not rel or info.is_dir() or rel.startswith("__MACOSX") \
                        or (info.external_attr >> 16) & 0o170000 == 0o120000:
                    continue
                dest = (base / rel).resolve()
                if not dest.is_relative_to(base):
                    raise LibraryError("Das Archiv enthält Pfade außerhalb der Bibliothek.")
                dest.parent.mkdir(parents=True, exist_ok=True)
                with z.open(info) as src, open(dest, "wb") as dst:
                    shutil.copyfileobj(src, dst)
        return list(roots.values())


def _put_away(folder: Path):
    """Move a library to libraries/old, where Processing keeps replaced ones too."""
    old = folder.parent / "old"
    old.mkdir(exist_ok=True)
    target = old / f"{folder.name}_{time.strftime('%Y%m%d-%H%M%S')}"
    n = 1
    while target.exists():
        n += 1
        target = old / f"{folder.name}_{time.strftime('%Y%m%d-%H%M%S')}-{n}"
    shutil.move(str(folder), str(target))


def install(lib_id: str) -> dict:
    entry = next((e for e in catalogue() if e["id"] == str(lib_id)), None)
    if entry is None:
        raise LibraryError("Diese Bibliothek steht nicht in der Liste.")
    if not _LOCK.acquire(blocking=False):
        raise LibraryError("Es wird bereits eine Bibliothek installiert.")
    try:
        root = sketchbook() / "libraries"
        root.mkdir(parents=True, exist_ok=True)
        STATUS.update(message=f"{entry['name']} wird geladen …", done=0, total=0)
        # inside "libraries", so that the final move stays on the same drive
        with tempfile.TemporaryDirectory(prefix=".plotart_", dir=root, ignore_cleanup_errors=True) as tmp:
            archive, stage = Path(tmp) / "lib.zip", Path(tmp) / "neu"
            try:
                with _open(entry["download"]) as r, open(archive, "wb") as f:
                    STATUS["total"] = _number(r.headers.get("Content-Length"))
                    while chunk := r.read(1 << 18):
                        f.write(chunk)
                        STATUS["done"] += len(chunk)
                        if STATUS["done"] > MAX_DOWNLOAD:
                            raise LibraryError("Der Download ist zu groß.")
            except OSError as exc:
                raise LibraryError(f"{entry['name']} konnte nicht geladen werden: {exc}. "
                                   f"Seite der Bibliothek: {entry['url']}") from exc
            STATUS["message"] = f"{entry['name']} wird entpackt …"
            try:
                names = _unpack(archive, stage)
            except zipfile.BadZipFile as exc:
                raise LibraryError("Der Download ist kein gültiges ZIP-Archiv.") from exc
            for name in names:
                if (root / name).exists():
                    _put_away(root / name)
                shutil.move(str(stage / name), str(root / name))
        return {"name": entry["name"], "folders": names,
                "imports": import_lines(names)}
    finally:
        STATUS.update(message="", done=0, total=0)
        _LOCK.release()


def import_lines(folders: list[str]) -> list[str]:
    """The import lines Processing itself would insert for these installed libraries."""
    found = {p for f in folders for jar in _main_jars(sketchbook() / "libraries" / f) for p in jar_packages(jar)}
    tops = sorted(p for p in found if not any(p != o and p.startswith(o + ".") for o in found))
    return [f"import {p}.*;" for p in tops if not any(_covers(b, p) for b in _BUILTIN)][:6]


def _folder(name: str) -> Path:
    folder = sketchbook() / "libraries" / name
    if not name or name in (".", "..", "old") or Path(name).name != name or "\\" in name or not (folder / "library").is_dir():
        raise LibraryError("Diese Bibliothek ist nicht installiert.")
    return folder


def remove(name: str) -> dict:
    _put_away(_folder(name))
    return {"removed": name}


# ---------------------------------------------------------------------------- examples of the libraries
def _example_files(folder: Path) -> list[Path]:
    root = folder / "examples"
    return sorted(p for p in root.rglob("*.pde") if p.stem == p.parent.name) if root.is_dir() else []


def list_library_examples(name: str) -> list[dict]:
    folder = _folder(name)
    return [{"path": p.parent.relative_to(folder / "examples").as_posix(), "title": p.stem} for p in _example_files(folder)]


def example_dir(name: str, path: str) -> Path:
    folder = _folder(name)
    for p in _example_files(folder):                  # only listed ones, so no path can leave the folder
        if p.parent.relative_to(folder / "examples").as_posix() == path:
            return p.parent
    raise LibraryError("Dieses Beispiel gibt es nicht.")


def load_example(name: str, path: str) -> dict:
    """All tabs of an example in one source."""
    folder = example_dir(name, path)
    main = folder / f"{folder.name}.pde"
    parts = [main.read_text(encoding="utf-8", errors="replace").rstrip()]
    for tab in sorted(folder.glob("*.pde")):
        if tab != main:
            parts.append(f"// ---------- {tab.stem}\n" + tab.read_text(encoding="utf-8", errors="replace").rstrip())
    return {"source": "\n\n".join(parts) + "\n", "title": folder.name}
