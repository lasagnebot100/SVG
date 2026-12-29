"""plotart als Windows-Programm: läuft unsichtbar hinter plotart.exe (desktop/host/).

    python -m plotart.desktop        # startet plotart.exe, nicht der Mensch

Das Programm und dieser Prozess reden über stdin und stdout, je eine Zeile pro Nachricht:
  - an plotart.exe:   {"plotart": "ready", "url": "http://localhost:8765/"}
  - von plotart.exe:  open <Pfad>  (Projektdatei öffnen),  quit;  endet stdin, ist das Fenster weg und hier ist Schluss

Wo was liegt:
  - Skizzen und Exporte: Dokumente/plotart (Skizzen-Ordner änderbar), das fasst weder Update noch Deinstallation an
  - Einstellungen des Programms, Updates, nachinstallierte Pakete: %LOCALAPPDATA%/plotart
"""
from __future__ import annotations

import base64
import hashlib
import importlib
import importlib.metadata as metadata
import json
import os
import re
import socket
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

from . import __version__

UPDATE_URL = "https://api.github.com/repos/lasagnebot100/SVG/releases/latest"
SETUP = re.compile(r"plotart-setup.*\.exe")
FIRST_PORT = 8765                       # cables, TouchDesigner and the others look here first
MAX_PROJECT = 200 * 1024 * 1024


class DesktopError(Exception):
    pass


def active() -> bool:
    """Running inside plotart.exe?"""
    return os.environ.get("PLOTART_APP") == "1"


def install_hint(*packages: str) -> str:
    """How to get a missing Python package: in the Windows program there is no command line."""
    if active():
        return "in den Einstellungen unter „Python-Pakete“ laden: " + ", ".join(packages)
    return "pip install " + " ".join(packages)


# ------------------------------------------------------------------------- folders
def data_dir() -> Path:
    own = os.environ.get("PLOTART_APP_DATA")
    if own:
        return Path(own)
    from .languages.pde_libs import cache_dir
    return cache_dir()


def documents() -> Path:
    from .languages.pde_libs import _documents
    return Path(os.environ.get("PLOTART_APP_DOCUMENTS") or _documents() / "plotart")


def output_dir() -> Path:
    return documents() / "output"


def _config() -> dict:
    try:
        d = json.loads((data_dir() / "app.json").read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def sketch_dir() -> Path:
    """The chosen folder; if it is gone (USB stick, renamed) the standard one, so that the program still starts."""
    chosen = _config().get("skizzen")
    if chosen and Path(chosen).is_dir():
        return Path(chosen)
    return documents() / "skizzen"


def choose_folder(path: str) -> Path:
    """Another sketch folder, valid from the next start. The folder of a git clone works too: its skizzen/ is meant."""
    folder = Path(path)
    if not path or not folder.is_dir():
        raise DesktopError("Diesen Ordner gibt es nicht")
    if folder.name.lower() != "skizzen" and (folder / "skizzen").is_dir():
        folder = folder / "skizzen"
    file = data_dir() / "app.json"
    file.parent.mkdir(parents=True, exist_ok=True)
    tmp = file.with_suffix(".tmp")
    tmp.write_text(json.dumps({**_config(), "skizzen": str(folder)}, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(file)
    return folder


def packages_dir() -> Path:
    """Python packages the user added. Outside the program folder, so an update keeps them; one folder per
    Python version, because compiled packages only fit the version they were made for."""
    return data_dir() / "pakete" / f"{sys.version_info[0]}.{sys.version_info[1]}"


# ------------------------------------------------------------------------- one task in the background
class Task:
    """Download or installation: the Studio asks for the state until it is "done" or "error"."""

    def __init__(self):
        self.lock = threading.Lock()
        self.data = {"state": "leer"}

    def status(self) -> dict:
        with self.lock:
            return dict(self.data)

    def set(self, **kw):
        with self.lock:
            self.data.update(kw)

    def run(self, kind: str, fn) -> dict:
        with self.lock:
            if self.data["state"] == "running":
                raise DesktopError("Es läuft gerade schon ein Download")
            self.data = {"state": "running", "kind": kind, "done": 0, "total": 0}

        def work():
            try:
                self.set(state="done", **(fn() or {}))
            except DesktopError as exc:
                self.set(state="error", error=str(exc))
            except Exception as exc:  # noqa: BLE001 – whatever it was, the Studio must not wait for ever
                self.set(state="error", error=f"{type(exc).__name__}: {exc}")
        threading.Thread(target=work, daemon=True).start()
        return self.status()


TASK = Task()


# ------------------------------------------------------------------------- updates
def _number(version: str) -> tuple[int, ...]:
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", version.strip())
    return tuple(map(int, m.groups())) if m else ()


def _get(url: str, timeout: float = 15):
    req = urllib.request.Request(url, headers={"User-Agent": "plotart", "Accept": "application/vnd.github+json"})
    return urllib.request.urlopen(req, timeout=timeout)


def check_update() -> dict:
    """The newest version on GitHub. Nothing about the user or the computer is sent."""
    try:
        with _get(os.environ.get("PLOTART_UPDATE_URL") or UPDATE_URL) as r:
            rel = json.load(r)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:                        # no version published yet
            return {"current": __version__, "newer": False}
        hint = " Bitte in einer Stunde nochmals versuchen." if exc.code in (403, 429) else ""
        raise DesktopError(f"GitHub antwortet nicht wie erwartet (Fehler {exc.code}).{hint}") from exc
    except (OSError, ValueError) as exc:
        raise DesktopError("Keine Verbindung zu GitHub. Ist der Computer im Internet?") from exc
    latest = str(rel.get("tag_name") or "").removeprefix("v")
    asset = next((a for a in rel.get("assets") or [] if SETUP.fullmatch(str(a.get("name")))), None)
    return {"current": __version__, "latest": latest, "title": str(rel.get("name") or latest),
            "newer": bool(asset) and _number(latest) > _number(__version__),
            "bytes": (asset or {}).get("size") or 0, "asset": asset}


def setup_file() -> Path:
    return data_dir() / "update" / "plotart-setup.exe"       # plotart.exe starts exactly this file


def load_update() -> dict:
    """Download the installer and compare it with the checksum GitHub names. Only a complete file gets its final name."""
    info = check_update()
    if not info["newer"]:
        raise DesktopError("plotart ist schon auf dem neuesten Stand")
    asset, target = info["asset"], setup_file()
    kind, _, wanted = str(asset.get("digest") or "").partition(":")
    if kind != "sha256" or not wanted:
        raise DesktopError("Zu dieser Version fehlt die Prüfsumme, deshalb wird sie nicht installiert.")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.unlink(missing_ok=True)
    part, total, done, sha = target.with_suffix(".part"), int(asset.get("size") or 0), 0, hashlib.sha256()
    try:
        with _get(asset["browser_download_url"], 30) as r, open(part, "wb") as f:
            while chunk := r.read(1 << 18):
                f.write(chunk)
                sha.update(chunk)
                done += len(chunk)
                TASK.set(done=done, total=total)
    except OSError as exc:
        part.unlink(missing_ok=True)
        raise DesktopError(f"Der Download ist abgebrochen ({exc}). Bitte nochmals versuchen.") from exc
    if sha.hexdigest() != wanted.lower():
        part.unlink(missing_ok=True)
        raise DesktopError("Die geladene Datei ist beschädigt und wurde gelöscht. Bitte nochmals versuchen.")
    part.replace(target)
    return {"version": info["latest"]}


# ------------------------------------------------------------------------- Python packages
def bundled() -> list[str]:
    """name==number of everything that came with plotart.exe."""
    here = str(Path(__file__).resolve().parent.parent)
    return sorted({f"{d.metadata['Name']}=={d.version}" for d in metadata.distributions(path=[here])
                   if d.metadata["Name"] and d.metadata["Name"].lower() not in ("plotart", "pip", "setuptools", "wheel")})


def _modules(name: str) -> list[str]:
    """What a package in the user's folder is called in an import."""
    wanted = re.sub(r"[-_.]+", "-", re.split(r"[\[=<>~!]", name)[0]).lower()
    for d in metadata.distributions(path=[str(packages_dir())]):
        if re.sub(r"[-_.]+", "-", d.metadata["Name"] or "").lower() == wanted:
            found = {f.parts[0] for f in d.files or () if len(f.parts) == 2 and f.name == "__init__.py"}
            found |= {f.name.split(".")[0] for f in d.files or () if len(f.parts) == 1 and f.suffix in (".py", ".pyd", ".so")}
            return sorted(m for m in found if not m.startswith("_") and m not in ("tests", "test", "docs", "examples"))[:3]
    return []


def _try_import(name: str) -> str | None:
    """Import it once in a process of its own; the message if that fails."""
    modules = _modules(name)
    if not modules:
        return None
    code = f"import sys, importlib; sys.path.append({str(packages_dir())!r}); [importlib.import_module(m) for m in {modules!r}]"
    try:
        p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           stdin=subprocess.DEVNULL, timeout=120)
    except subprocess.TimeoutExpired:
        return None                                # big ones need long the first time, that is no error
    lines = [x for x in p.stderr.splitlines() if x.strip()]
    return (lines[-1] if lines else "unbekannter Fehler") if p.returncode else None


def add_package(name: str) -> dict:
    """pip install into the user's own package folder, with versions that go with the ones plotart brings along."""
    name = name.strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*(\[[A-Za-z0-9,._-]+\])?([=<>~!]=?[A-Za-z0-9.*]+)?", name):
        raise DesktopError("Bitte nur den Namen eines Pakets eingeben, zum Beispiel scipy")
    folder = packages_dir()
    folder.mkdir(parents=True, exist_ok=True)
    fixed = folder / "mitgeliefert.txt"
    fixed.write_text("\n".join(bundled()) + "\n", encoding="utf-8")
    # only finished packages (wheels): building from source would need a compiler
    p = subprocess.Popen([sys.executable, "-u", "-m", "pip", "install", "--target", str(folder), "--upgrade", "--only-binary", ":all:",
                          "--constraint", str(fixed), "--no-warn-script-location", "--disable-pip-version-check", "--no-input",
                          "--progress-bar", "off", name],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    lines = []
    for line in p.stdout:
        if not line.strip():
            continue
        lines.append(line.strip())
        if m := re.match(r"Downloading (\S+?)-\d\S* \((.+?)\)", line.strip()):
            TASK.set(text=f"{m[1].replace('_', '-')} wird geladen ({m[2].replace('.', ',')})")
        elif line.startswith("Installing"):
            TASK.set(text=f"„{name}“ wird installiert")
    if p.wait():
        if any("conflicting dependencies" in x or "ResolutionImpossible" in x for x in lines):
            raise DesktopError(f"„{name}“ passt nicht zu den Paketen, die plotart mitbringt. Es wurde nichts verändert.")
        if any("No matching distribution" in x or "Could not find a version" in x for x in lines):
            raise DesktopError(f"„{name}“ gibt es auf pypi.org nicht oder nicht fertig für Windows.")
        errors = [x for x in lines if x.startswith("ERROR")] or lines
        raise DesktopError("Das Paket ließ sich nicht installieren: " + (errors[-1] if errors else "unbekannter Fehler"))
    TASK.set(text=f"„{name}“ wird ausprobiert")
    return {"package": name, "modules": _modules(name), "problem": _try_import(name)}


def use_packages():
    """User packages come last: they can never replace the ones plotart was tested with."""
    folder = str(packages_dir())
    if folder not in sys.path:
        sys.path.append(folder)                    # worker processes inherit sys.path


# ------------------------------------------------------------------------- commands of the Studio
class Opened:
    """Project files plotart.exe hands over. Only these can be read, never a path the page names."""

    def __init__(self):
        self.files: list[Path] = []

    def add(self, path: str):
        p = Path(path)
        if p.suffix.lower() == ".plotart" and p.is_file():
            self.files.append(p)

    def take(self) -> dict:
        if not self.files:
            return {"name": None}
        p = self.files.pop(0)
        if p.stat().st_size > MAX_PROJECT:
            raise DesktopError(f"„{p.name}“ ist größer als 200 MB")
        return {"name": p.name, "data": base64.b64encode(p.read_bytes()).decode()}


OPENED = Opened()


def run_command(cmd: str, req: dict, server) -> dict | None:
    if not active():
        return {"app": False} if cmd == "desktop_info" else None
    try:
        if cmd == "desktop_info":
            return {"app": True, "version": __version__, "skizzen": str(server.sketches.dir), "exporte": str(output_dir()),
                    "python": sys.version.split()[0]}
        if cmd == "desktop_update_check":
            return {k: v for k, v in check_update().items() if k != "asset"}
        if cmd == "desktop_update_load":
            return TASK.run("update", load_update)
        if cmd == "desktop_package_add":
            name = str(req.get("name") or "")
            return TASK.run("paket", lambda: add_package(name))
        if cmd == "desktop_packages_reload":       # fresh processes, so that a new package can be imported
            importlib.invalidate_caches()          # Ableton Link runs in this process
            server.worker.renew()
            old = server.helpers
            type(server).helpers = type(old)(timeout=old.timeout)
            old.close()
            return {"ok": True}
        if cmd == "desktop_task":
            return TASK.status()
        if cmd == "desktop_opened":
            return OPENED.take()
        if cmd == "desktop_show":                  # only the two own folders
            folder = output_dir() if req.get("what") == "exporte" else server.sketches.dir
            folder.mkdir(parents=True, exist_ok=True)
            if hasattr(os, "startfile"):
                os.startfile(folder)
            return {"dir": str(folder)}
    except DesktopError as exc:
        return {"error": str(exc)}
    return None


# ------------------------------------------------------------------------- start
def free_port(first: int = FIRST_PORT) -> int:
    """8765, or the next free one if a plotart from the command line is running."""
    for port in range(first, first + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):       # otherwise Windows lets two programs share a port
                s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            else:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise DesktopError("Alle Anschlüsse von 8765 bis 8784 sind belegt")


def listen(stream, stop, broadcast):
    """Messages of plotart.exe until the window is closed or gone."""
    for line in stream:
        word, _, rest = line.strip().partition(" ")
        if word == "quit":
            break
        if word == "open" and rest:
            OPENED.add(rest)
            broadcast({"type": "desktop_open"})
        elif word == "folder" and rest:
            try:
                choose_folder(rest)
            except (DesktopError, OSError) as exc:
                print(f"Ordner nicht übernommen: {exc}", flush=True)
    stop()


def private_stdin():
    """Keep the line to plotart.exe for this process alone; children get an empty stdin.

    Windows would hang otherwise: a new process looks at its stdin first, and that waits as long as the
    thread in listen() is reading from the same pipe. No sketch would ever run.
    """
    own = os.fdopen(os.dup(0), encoding="utf-8")
    null = os.open(os.devnull, os.O_RDONLY)
    os.dup2(null, 0)
    os.close(null)
    return own


def main():
    os.environ["PLOTART_APP"] = "1"
    os.environ.setdefault("PLOTART_OUTPUT", str(output_dir()))        # read when plotart.web is imported
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    window = private_stdin()
    use_packages()
    from .web import Handler, serve
    folder = sketch_dir()
    folder.mkdir(parents=True, exist_ok=True)

    def ready(url, stop):
        print(json.dumps({"plotart": "ready", "url": url}), flush=True)
        threading.Thread(target=listen, args=(window, stop, Handler.broadcast), daemon=True).start()
    serve(port=free_port(), open_browser=False, sketch_dir=folder, on_ready=ready)


if __name__ == "__main__":
    from plotart.desktop import main as start        # the module plotart.web uses, not a second copy named __main__
    start()
