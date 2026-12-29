"""Local web UI: the Studio (live-coding sketches) and the generator page (standard library only)."""
from __future__ import annotations

import base64
import hmac
import json
import multiprocessing as mp
import os
import queue
import re
import secrets
import socket
import threading
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

from . import __version__, backups, bridge, project, settings
from .live import websocket
from .live.hub import Hub
from .sketch.worker import CANCELLED, SketchWorker, WorkerPool
from .sketchfiles import SketchFileError, SketchFolder
from .tempo import resolve_tempo
from .viewer import sketch_doc

STATIC = Path(__file__).parent / "static"
OUTPUT_DIR = Path(os.environ.get("PLOTART_OUTPUT", "output"))

PAGES = {"/": "studio.html", "/index.html": "studio.html", "/studio": "studio.html",
         "/generatoren": "generators.html", "/generatoren.html": "generators.html",
         "/ausgabe": "ausgabe.html", "/ausgabe.html": "ausgabe.html"}
# every script and stylesheet of the Studio: a new file in static/ is served without an entry here
FILES = {**{f"/{p.name}": (p.name, "text/javascript; charset=utf-8") for p in STATIC.glob("*.js")},
         **{f"/{p.name}": (p.name, "text/css; charset=utf-8") for p in STATIC.glob("*.css")},
         "/icons.svg": ("icons.svg", "image/svg+xml"),
         **{f"/fonts/{p.name}": (f"fonts/{p.name}", "font/woff2") for p in (STATIC / "fonts").glob("*.woff2")},
         "/vendor/codemirror.css": ("vendor/codemirror.css", "text/css; charset=utf-8"),
         **{f"/vendor/{p.name}": (f"vendor/{p.name}", "text/javascript; charset=utf-8")
            for p in (STATIC / "vendor").glob("*.js")},
         # TypeScript, Three.js and their types (gzip-packed JSON, unpacked by the browser)
         **{f"/vendor/{p.name}": (f"vendor/{p.name}", "application/octet-stream") for p in (STATIC / "vendor").glob("*.pack")}}
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
EXTENSIONS = {"mp4": "mp4", "webm": "webm", "gif": "gif", "png": "zip", "blend": "blend", "series": "zip",
              "tiles": "zip", "pdf": "pdf", "bild": "png", "print": "zip"}
MAX_JOBS = 60                           # finished exports the queue remembers
# commands of the picture being edited; everything else runs next to it in the pool
FRONT_COMMANDS = {"sketch_run", "anim_frames", "anim_live"}
ASSET_TYPES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".csv", ".json", ".txt",
               ".svg", ".ttf", ".ttc", ".otf", ".wav", ".mp3", ".ogg", ".flac", ".m4a", ".mp4", ".webm",
               ".stl", ".obj", ".off", ".scad", ".glb", ".hdr"}
MAX_ASSET_BYTES = 50 * 1024 * 1024
MIME = {".mp4": "video/mp4", ".webm": "video/webm", ".gif": "image/gif", ".zip": "application/zip",
        ".svg": "image/svg+xml", ".png": "image/png", ".blend": "application/x-blender", ".pdf": "application/pdf"}


# ------------------------------------------------------------------------- export jobs
def _export_entry(q, req):
    """Runs in a separate process: render the animation, report progress via the queue."""
    from .sketch import data
    from .sketch.video import ExportError, export_animation
    data.ASSET_DIRS[:] = req.get("asset_dirs") or []
    bridge.apply_context(req)
    last = [0.0]

    def progress(i, n):
        now = time.monotonic()
        if now - last[0] > 0.2 or i == n:
            last[0] = now
            q.put(("progress", i, n))
    try:
        if req["format"] == "series":
            from .sketch.series import export_series
            out_dir = Path(req["out_path"]).with_suffix("")
            res = export_series(req["source"], out_dir, req["seeds"], req.get("params"),
                                formats=req.get("formats") or ["png"], scale=req.get("scale"),
                                pen_width=float(req.get("pen_width") or 0.45),
                                recipe=req.get("recipe", True) is not False,
                                hidden_lines=bool(req.get("hidden_lines")), stem=req.get("stem") or "skizze",
                                progress=progress, zip_path=req["out_path"], artist=str(req.get("artist") or ""))
            res = {**res, "bytes": os.path.getsize(req["out_path"]), "width": 0, "height": 0}
            q.put(("done", res))
            return
        if req["format"] == "bild":                  # one large picture without the time limit of the worker
            from .sketch import execute, render_png
            from .sketch.recipe import into_png
            q.put(("progress", 0, 1))
            sk, _log, err, _ms = execute(req["source"], req.get("params"), int(req.get("seed") or 1))
            if err:
                raise ExportError(f"Die Skizze hat einen Fehler: {err['message']}")
            png = render_png(sk, scale=req.get("scale"))
            if isinstance(req.get("recipe"), dict):
                png = into_png(png, req["recipe"])
            Path(req["out_path"]).write_bytes(png)
            w, h = (int.from_bytes(png[i:i + 4], "big") for i in (16, 20))
            q.put(("done", {"bytes": len(png), "width": w, "height": h}))
            return
        if req["format"] == "tiles":
            import shutil
            from .sketch import execute
            from .sketch.tiles import TileError, export_tiles
            from .viewer import sketch_doc
            sk, _log, err, _ms = execute(req["source"], req.get("params"), int(req.get("seed") or 1))
            if err:
                raise ExportError(f"Die Skizze hat einen Fehler: {err['message']}")
            out_dir = Path(req["out_path"]).with_suffix("")
            try:
                res = export_tiles(sk, out_dir, req.get("paper") or "A4", None, req.get("print_width") or None,
                                   float(req.get("overlap") or 10), dpi=int(req.get("dpi") or 200),
                                   title=sketch_doc(req["source"])[0], progress=progress)
            except TileError as exc:
                raise ExportError(str(exc)) from exc
            shutil.make_archive(str(out_dir), "zip", out_dir.parent, out_dir.name)
            q.put(("done", {**res, "bytes": os.path.getsize(req["out_path"]), "width": 0, "height": 0}))
            return
        if req["format"] == "print":
            import shutil
            from .prints import PrintJobError
            from .prints.job import make_print, make_zip
            folder = Path(req["out_path"]).with_suffix("")
            try:
                res = make_print(req, folder, req["stem"], progress)
                path = make_zip(folder)
            except PrintJobError as exc:
                raise ExportError(str(exc)) from exc
            except OSError as exc:
                raise ExportError(f"Die Druckdateien ließen sich nicht speichern: {exc}. "
                                  "Ist eine davon noch in einem anderen Programm offen?") from exc
            if str(path) != req["out_path"]:
                shutil.move(path, req["out_path"])
            q.put(("done", {**res, "bytes": os.path.getsize(req["out_path"])}))
            return
        if req["format"] == "pdf":
            from .sketch import execute
            from .sketch.printpdf import PrintError, export_print_pdf
            from .viewer import sketch_doc
            q.put(("progress", 0, 1))
            sk, _log, err, _ms = execute(req["source"], req.get("params"), int(req.get("seed") or 1))
            if err:
                raise ExportError(f"Die Skizze hat einen Fehler: {err['message']}")
            bleed = req.get("bleed")
            try:
                res = export_print_pdf(sk, req["out_path"], req.get("print_width") or None,
                                       3.0 if bleed is None else float(bleed), bool(req.get("marks", True)),
                                       int(req.get("dpi") or 300), req.get("edge") or "zoom", sketch_doc(req["source"])[0])
            except PrintError as exc:
                raise ExportError(str(exc)) from exc
            q.put(("done", res))
            return
        if req["format"] == "blend":
            from .blender.make import BlenderError, make_blend
            from .blender.scene import SceneError
            q.put(("progress", 0, 1))
            try:
                res = make_blend(req["source"], req["out_path"], params=req.get("params"),
                                 seed=int(req.get("seed") or 1), max_frames=req.get("frames"),
                                 options=req.get("blender") or {})
            except (BlenderError, SceneError) as exc:
                raise ExportError(str(exc)) from exc
            res = {**res, "bytes": os.path.getsize(req["out_path"]), "width": 0, "height": 0}
        else:
            res = export_animation(req["source"], req["out_path"], req["format"], req.get("params"),
                                   int(req.get("seed") or 1), req.get("scale"), req.get("frames"),
                                   req.get("fps"), progress=progress)
        q.put(("done", res))
    except ExportError as exc:
        q.put(("error", str(exc)))
    except Exception as exc:   # noqa: BLE001 – report anything to the UI
        q.put(("error", f"{type(exc).__name__}: {exc}"))


class ExportJob:
    """One export in its own process. It waits until the queue calls start()."""

    def __init__(self, req: dict, on_end=lambda: None):
        self.id = secrets.token_hex(6)
        self.req = req
        self.state = "waiting"
        self.progress, self.total = 0, int(req.get("frames") or 0)
        self.result, self.error = None, None
        self.created, self.started, self.ended = time.time(), None, None
        self.file = Path(req["out_path"]).name
        self.format, self.title = req.get("format", "mp4"), str(req.get("title") or req.get("name") or "")[:120]
        self.on_end = on_end
        self.q = self.proc = None

    def start(self):
        ctx = mp.get_context("spawn")
        self.state, self.started = "running", time.time()
        self.q = ctx.Queue()
        self.proc = ctx.Process(target=_export_entry, args=(self.q, self.req), daemon=True)
        self.proc.start()
        threading.Thread(target=self._watch, daemon=True).start()

    def _end(self, state: str, error: str | None = None):
        self.state, self.error, self.ended = state, error, time.time()
        self.req = None                            # the code and its settings are not needed any more

    def _watch(self):
        silent = 0
        while self.state == "running":
            try:
                msg = self.q.get(timeout=0.5)
            except queue.Empty:
                # the last message may still be on its way when the process has already ended
                silent = silent + 1 if not self.proc.is_alive() else 0
                if silent > 2 and self.state == "running":
                    self._end("error", "Der Export-Prozess wurde unerwartet beendet.")
                continue
            if self.state != "running":
                break
            if msg[0] == "progress":
                self.progress, self.total = msg[1], msg[2]
            elif msg[0] == "done":
                self.result = msg[1]
                self._end("done")
            elif msg[0] == "error":
                self._end("error", msg[1])
        self.on_end()

    def cancel(self):
        if self.state == "waiting":
            self._end("cancelled")
        elif self.state == "running":
            self._end("cancelled")
            self.proc.kill()
            self.proc.join(3)                      # Windows keeps the file locked until the process is gone
            try:
                (OUTPUT_DIR / self.file).unlink(missing_ok=True)
            except OSError:
                pass

    def status(self) -> dict:
        end = self.ended or time.time()
        waiting = self.state == "waiting"          # for everyone who only waits for the end it counts as running
        out = {"id": self.id, "state": "running" if waiting else self.state, "waiting": waiting, "progress": self.progress, "total": self.total,
               "seconds": round(end - self.started, 1) if self.started else 0, "error": self.error,
               "file": self.file, "format": self.format, "title": self.title, "created": self.created}
        if self.state == "done":
            out.update(url="files/" + quote(self.file), bytes=self.result["bytes"],
                       width=self.result["width"], height=self.result["height"])
            if "files" in self.result:                       # art print: what is in the ZIP
                out.update({k: self.result[k] for k in ("files", "vector", "reason", "layout")})
        return out


class ExportQueue:
    """Exports one after the other (two at a time on computers with many cores), so the Studio stays fast."""

    def __init__(self, parallel: int | None = None):
        self.jobs: dict[str, ExportJob] = {}
        self.parallel = parallel or (2 if (os.cpu_count() or 1) >= 8 else 1)
        self.lock = threading.RLock()

    def _free_name(self, path: Path) -> Path:
        """Two jobs never write the same file: wellen_7.mp4, wellen_7_2.mp4 …"""
        taken = {j.file for j in self.jobs.values() if j.state in ("waiting", "running", "done")}
        n, out = 2, path
        while out.name in taken:
            out, n = path.with_name(f"{path.stem}_{n}{path.suffix}"), n + 1
        return out

    def add(self, req: dict) -> ExportJob:
        with self.lock:
            job = ExportJob({**req, "out_path": str(self._free_name(Path(req["out_path"])))}, self.advance)
            self.jobs[job.id] = job
            for old in [j for j in self.jobs.values() if j.ended][:max(0, len(self.jobs) - MAX_JOBS)]:
                del self.jobs[old.id]
        self.advance()
        return job

    def advance(self):
        with self.lock:
            running = sum(j.state == "running" for j in self.jobs.values())
            for job in list(self.jobs.values()):
                if running >= self.parallel:
                    break
                if job.state == "waiting":
                    try:
                        job.start()
                        running += 1
                    except OSError as exc:
                        job._end("error", f"Der Export konnte nicht starten: {exc}")

    def forget(self, job_id: str | None = None):
        """Take finished entries off the list; the files stay in the output folder."""
        with self.lock:
            for job in list(self.jobs.values()):
                if job.ended and job_id in (None, job.id):
                    del self.jobs[job.id]

    def close(self):
        with self.lock:
            for job in list(self.jobs.values()):
                if job.state == "waiting":
                    job._end("cancelled")
            for job in list(self.jobs.values()):
                job.cancel()


def _safe_stem(name: str) -> str:
    stem = re.sub(r"[^\w\-]+", "_", (name or "animation").rsplit(".", 1)[0]).strip("_")
    return stem[:60] or "animation"


class Handler(BaseHTTPRequestHandler):
    server_version = "plotart"
    worker: SketchWorker = None
    previews: WorkerPool = None       # frames of a running animation, several at once (see sketch/preview.py)
    helpers: WorkerPool = None        # variants, comparisons, exports: next to the picture being edited
    token: str | None = None          # required when the server is reachable from the network
    sketches: SketchFolder = None
    exports = ExportQueue()
    osc_in = None                     # OSCServer (studio --osc-in PORT)
    osc_out = None                    # OSCClient (studio --osc-out HOST:PORT)
    plot = None                       # PlotRunner: the one job on the machine, with .id
    plot_lock = threading.Lock()
    listeners: list = []              # Server-Sent-Event queues of open Studio tabs
    hub: Hub = None                   # live connection to cables, TouchDesigner … (see plotart/live)
    apps = None                       # Apps: Inkscape, Figma, Ableton, LED strips … (see plotart/apps)
    live_web = False                  # may patches on the website cables.gl connect as well?

    @classmethod
    def send_osc(cls, address: str, values: list):
        """A message from osc_send() or leds() in a sketch."""
        if cls.apps is not None:
            cls.apps.send(address, values)
        elif cls.osc_out is not None and address != "/leds":
            try:
                cls.osc_out.send(address, *values)
            except OSError:
                pass

    @staticmethod
    def make_osc_in(port: int):
        from .osc import OSCServer
        return OSCServer(port, on_message=_osc_to_studio)

    @classmethod
    def broadcast(cls, msg: dict):
        for q in list(cls.listeners):
            try:
                q.put_nowait(msg)
            except queue.Full:
                pass

    def log_message(self, fmt, *args):  # keep the console quiet
        pass

    def _send(self, body: bytes, ctype: str, status: int = 200, cache: bool = False, headers: dict | None = None):
        self.send_response(status)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "max-age=3600" if cache else "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, status: int = 200):
        self._send(json.dumps(obj, ensure_ascii=False).encode(), "application/json", status)

    def _authorized(self) -> bool:
        if not self.token:
            return True
        given = self.headers.get("X-Plotart-Token", "")
        return hmac.compare_digest(given, self.token)

    def _authorized_query(self) -> bool:
        """Downloads are plain links, so the token may also come as ?token=…"""
        if self._authorized():
            return True
        q = urlparse(self.path).query
        given = next((v for k, v in (p.split("=", 1) for p in q.split("&") if "=" in p) if k == "token"), "")
        return hmac.compare_digest(unquote(given), self.token)

    def _send_file(self, path: Path):
        size = path.stat().st_size
        self.send_response(200)
        self.send_header("Content-Type", MIME.get(path.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(size))
        self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(path.name)}")
        self.end_headers()
        with open(path, "rb") as f:
            while chunk := f.read(1 << 20):
                self.wfile.write(chunk)

    def _desktop_or_none(self, cmd: str, req: dict):
        try:
            return self._desktop_command(cmd, req)
        except (SketchFileError, backups.BackupError, project.ProjectError) as exc:
            return {"error": str(exc)}

    def _desktop_command(self, cmd: str, req: dict):
        """Commands that only exist in the desktop server (files, export jobs, Processing, R, Kotlin)."""
        if cmd.startswith("desktop_"):             # only inside plotart.exe
            from .desktop import run_command
            return run_command(cmd, req, self)
        from .languages import desktop
        if cmd in desktop.COMMANDS:
            return desktop.run_command(cmd, req, self.sketches.dir / "daten")
        if cmd == "r_run":
            from .languages.processing import frames_as_svg
            from .languages.r import RError, run_r
            try:
                r = run_r(req.get("source", ""), req.get("params") or {}, int(req.get("seed") or 1))
            except RError as exc:
                return {"error": str(exc)}
            return {"frames": [{"svg": s, "clears": True} for s in frames_as_svg(r["frames"])],
                    "width": r["width"], "height": r["height"], "fps": 10, "log": r["log"], "ms": r["ms"],
                    "params": r["params"], "sketch_error": r["error"]}
        if cmd == "kotlin_status":
            from .languages.kotlin import status
            return status()
        if cmd == "kotlin_run":
            from .languages.kotlin import KotlinError, run_kotlin
            from .languages.processing import frames_as_svg
            try:
                r = run_kotlin(req.get("source", ""), req.get("params") or {}, int(req.get("seed") or 1), req.get("frames"))
            except KotlinError as exc:
                return {"error": str(exc)}
            return {"frames": [{"svg": s, "clears": True} for s in frames_as_svg(r["frames"])],
                    "width": r["width"], "height": r["height"], "fps": r["fps"], "log": r["log"], "ms": r["ms"],
                    "params": r["params"], "sketch_error": r["error"]}
        if cmd == "live_status":
            if self.hub is None:
                return {"error": "Die Live-Verbindung ist nicht verfügbar"}
            if "web" in req:
                Handler.live_web = bool(req["web"])
            return {**self.hub.status(), "web": self.live_web, "port": self.server.server_address[1],
                    "token": self.token or ""}
        if cmd.startswith("app_") and self.apps is not None:
            return self.apps.run(cmd, {**req, "port": self.server.server_address[1]})
        if cmd == "live_kit":
            from .live.kit import write_kit
            return write_kit(req.get("program") or "cables", OUTPUT_DIR, self.server.server_address[1])
        if cmd == "sketch_files":
            return {"dir": str(self.sketches.dir), "files": self.sketches.list(), "folders": self.sketches.folders()}
        if cmd == "sketch_thumbs":
            return {"thumbs": self.sketches.thumbs(req.get("names") or [])}
        if cmd == "sketch_thumb_save":
            return self.sketches.thumb_save(req.get("name", ""), req.get("data", ""))
        if cmd == "sketch_file_move":
            return self.sketches.move(req.get("name", ""), req.get("to", ""))
        if cmd == "sketch_file_copy":
            return self.sketches.copy(req.get("name", ""))
        if cmd == "sketch_folder_new":
            return self.sketches.folder_new(req.get("folder", ""))
        if cmd == "sketch_folder_remove":
            return self.sketches.folder_remove(req.get("folder", ""))
        if cmd == "trash_put":
            return self.sketches.trash(req.get("name", ""))
        if cmd == "trash_list":
            return {"items": self.sketches.trash_list()}
        if cmd == "trash_restore":
            return self.sketches.trash_restore(req.get("id", ""))
        if cmd == "trash_empty":
            return self.sketches.trash_empty()
        if cmd == "sketch_cancel":
            return {"cancelled": self.worker.cancel()}
        if cmd == "backup_put":
            return backups.put(self.sketches.dir, req, req.get("session", ""))
        if cmd == "backup_list":
            return {"items": backups.entries(self.sketches.dir, req.get("file"), req.get("work")), "dir": str(backups.folder_of(self.sketches.dir))}
        if cmd == "backup_name":
            return backups.name(self.sketches.dir, str(req.get("id") or ""), req.get("name", ""))
        if cmd == "backup_load":
            return backups.load(self.sketches.dir, str(req.get("id") or ""))
        if cmd == "settings_load":
            return {"settings": settings.load(self.sketches.dir)}
        if cmd == "settings_save":
            return {"settings": settings.save(self.sketches.dir, req.get("settings"))}
        if cmd in ("project_pack", "project_install"):
            return bridge.dispatch(cmd, {**req, "asset_dirs": [str(self.sketches.dir)]})
        if cmd == "palettes_load":
            from .sketch import palettes
            return {"palettes": palettes.load(self.sketches.dir)}
        if cmd == "palettes_save":
            from .sketch import palettes
            return {"palettes": palettes.save(self.sketches.dir, req.get("palettes"))}
        if cmd == "sketch_file_load":
            return self.sketches.load(req.get("name", ""))
        if cmd == "sketch_file_save":
            return self.sketches.save(req.get("name", ""), req.get("source", ""), bool(req.get("overwrite", True)),
                                      bool(req.get("auto")), req.get("expect"))
        if cmd == "sketch_file_stat":
            return self.sketches.stat(req.get("name", ""))
        if cmd == "sketch_history":
            return {"versions": self.sketches.history(req.get("name", ""))}
        if cmd == "sketch_history_load":
            return self.sketches.history_load(req.get("name", ""), req.get("version", ""))
        if cmd == "favorites_load":
            return self.sketches.meta_load(req.get("name", ""))
        if cmd == "favorites_save":
            meta = self.sketches.meta_load(req.get("name", ""))
            meta["favorites"] = req.get("favorites") or []
            return self.sketches.meta_save(req.get("name", ""), meta)
        if cmd == "asset_list":
            d = self.sketches.dir / "daten"
            files = sorted(p for p in d.iterdir() if p.is_file() and p.suffix.lower() in ASSET_TYPES) \
                if d.exists() else []
            return {"dir": str(d), "files": [{"name": p.name, "size": p.stat().st_size} for p in files]}
        if cmd == "asset_put":
            name = Path(req.get("name", "")).name
            if not name or name.startswith(".") or Path(name).suffix.lower() not in ASSET_TYPES:
                return {"error": "Dateityp nicht erlaubt (Bilder, Ton, Video, 3D-Modelle, CSV, JSON, TXT, SVG, Schriften)"}
            data = base64.b64decode(req.get("data", ""))
            if len(data) > MAX_ASSET_BYTES:
                return {"error": "Datei zu groß (max. 50 MB)"}
            d = self.sketches.dir / "daten"
            d.mkdir(parents=True, exist_ok=True)
            (d / name).write_bytes(data)
            return {"name": name, "size": len(data)}
        if cmd == "blender_status":
            import importlib.util
            from .blender.make import find_blender
            # only look whether bpy is installed – importing it here would be slow and heavy
            via = "bpy" if importlib.util.find_spec("bpy") else ("blender" if find_blender() else None)
            return {"available": via is not None, "via": via}
        if cmd == "blender_addon":
            from .blender.package import build_addon
            path = build_addon(OUTPUT_DIR / "plotart_blender.zip")
            return {"file": path.name, "url": "files/" + quote(path.name), "bytes": path.stat().st_size}
        if cmd == "export_start":
            fmt = req.get("format", "mp4")
            if fmt not in EXTENSIONS:
                return {"error": f"Unbekanntes Format {fmt!r}"}
            stem = f"{_safe_stem(req.get('name'))}_{int(req.get('seed') or 1)}"
            if fmt == "series":
                seeds = [int(s) for s in (req.get("seeds") or [])][:1000]
                if not seeds:
                    return {"error": "Keine Seeds angegeben"}
                stem = f"{_safe_stem(req.get('name'))}_serie_{seeds[0]}-{seeds[-1]}"
                req = {**req, "seeds": seeds, "frames": len(seeds), "stem": _safe_stem(req.get("name"))}
            elif fmt == "pdf":
                stem += "_druck"
                req = {**req, "frames": 0}
            elif fmt == "bild":
                req = {**req, "frames": 1}
            elif fmt == "print":
                req = {**req, "frames": 0, "stem": stem, "profile_dir": str(self._profile_dir())}
                stem += "_druck"
            elif fmt == "tiles":
                stem += f"_grossformat_{_safe_stem(req.get('paper') or 'A4')}"
                req = {**req, "frames": 0}
            OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
            req = {**req, "out_path": str((OUTPUT_DIR / f"{stem}.{EXTENSIONS[fmt]}").resolve()),
                   "asset_dirs": [str(self.sketches.dir)]}
            return self.exports.add(req).status()
        if cmd == "export_list":
            if req.get("forget"):
                self.exports.forget(None if req["forget"] is True else str(req["forget"]))
            return {"jobs": [j.status() for j in list(self.exports.jobs.values())], "dir": str(OUTPUT_DIR.resolve())}
        if cmd.startswith("print_"):
            return self._print_command(cmd, req)
        if cmd.startswith("plot_") and cmd != "plot_options":
            from .machines import MachineError
            try:
                return self._plot_command(cmd, req)
            except MachineError as exc:
                return {"error": str(exc)}
        if cmd in ("export_status", "export_cancel"):
            job = self.exports.jobs.get(req.get("id", ""))
            if job is None:
                return {"error": "Unbekannter Export"}
            if cmd == "export_cancel":
                job.cancel()
            return job.status()
        return None

    def _profile_dir(self) -> Path:
        """Colour profiles of the user, next to the palettes."""
        return self.sketches.dir / ".plotart" / "profile"

    def _print_command(self, cmd: str, req: dict):
        """Art prints: preview, choices, colour profiles. The files themselves are an export job (format "print")."""
        from .prints import PrintJobError, need_packages
        own = self._profile_dir()
        try:
            if cmd == "print_preview":
                return (self.helpers or self.worker).call(cmd, {**req, "asset_dirs": [str(self.sketches.dir)], "profile_dir": str(own)})
            need_packages()
            from .prints.color import add_profile, fetch_profile
            from .prints.job import options
            if cmd == "print_options":
                return options(own)
            if cmd == "print_profile_fetch":         # only on the user's click
                return {**fetch_profile(str(req.get("id") or ""), own), "profiles": options(own)["profiles"]}
            if cmd == "print_profile_add":
                try:
                    data = base64.b64decode(req.get("data") or "", validate=True)
                except ValueError:
                    return {"error": "Die Datei kam beschädigt an"}
                return {**add_profile(data, str(req.get("name") or "profil"), own), "profiles": options(own)["profiles"]}
        except PrintJobError as exc:
            return {"error": str(exc)}
        return None

    def _plot_command(self, cmd: str, req: dict):
        """A real machine. Two steps, so that nothing starts by accident or from a foreign web page:
        plot_prepare returns a random id and the confirmation word, plot_start needs both."""
        from .machines.drivers import list_ports
        from .machines.runner import ENDED, PlotRunner
        from .machines.setup import drawing_from_json, job_for, machine_for
        if cmd == "plot_ports":
            return {"ports": list_ports()}
        run = Handler.plot
        if cmd == "plot_stop":                     # always allowed, needs no id
            if run is not None:
                run.stop()
            return run.status() if run is not None else {"state": "gestoppt"}
        if cmd == "plot_status":
            return {"id": run.id, **run.status()} if run is not None else {"state": "leer"}
        if cmd == "plot_prepare":
            options = req.get("options") or {}
            machine = machine_for(options, files=False)
            out = (self.helpers or self.worker).call("sketch_plot", {**req, "format": "drawing", "asset_dirs": [str(self.sketches.dir)]})
            if "drawing" not in out:
                return out
            job = job_for(drawing_from_json(out["drawing"]), out["settings"], machine, options,
                          str(req.get("title") or "plotart"))
            new = PlotRunner(job, str(req.get("port") or ""), req.get("mode") or "alles")
            new.id = secrets.token_hex(12)
            with Handler.plot_lock:
                old = Handler.plot
                if old is not None and old.state not in (*ENDED, "bereit"):
                    return {"error": "Es läuft bereits ein Auftrag. Bitte warten oder zuerst stoppen."}
                Handler.plot = new
            if old is not None:
                old.close()
            return {"id": new.id, "summary": job.summary(), **new.status()}
        if cmd not in ("plot_start", "plot_pause", "plot_resume", "plot_home"):
            return None
        if run is None or not hmac.compare_digest(str(req.get("id") or "").encode(), run.id.encode()):
            return {"error": "Unbekannter Auftrag. Bitte neu vorbereiten."}
        if cmd == "plot_start":
            run.start(str(req.get("confirm") or ""))
        elif cmd == "plot_pause":
            run.pause()
        elif cmd == "plot_resume":
            run.resume()
        elif not run.go_home():
            return {"error": "Der Kopf kann nicht selbst zurückfahren. Bitte Motoren ausschalten und von Hand schieben."}
        return {"id": run.id, **run.status()}

    def _own_page(self) -> bool:
        """False if another website sent the request. Browsers always name it in "Origin"; without this
        check any page you visit could run code here through a plain form post."""
        origin = self.headers.get("Origin")
        if origin is None or self.token:           # other programs send none; a token cannot be guessed
            return True
        o = urlparse(origin)
        return o.netloc == self.headers.get("Host") and o.hostname in LOCAL_HOSTS

    def _live_origin(self) -> bool:
        """Who may open the live connection: programs, local pages and – if allowed – patches on cables.gl."""
        origin = self.headers.get("Origin")
        if origin is None or origin.startswith("file:") or self.token:     # with a token, "hello" must contain it
            return True
        host = urlparse(origin).hostname or ""
        return host in LOCAL_HOSTS or self.live_web and origin.startswith("https://") and \
            (host == "cables.gl" or host.endswith(".cables.gl"))

    def _live_socket(self):
        self.close_connection = True
        need_key = self.headers.get("Origin") == "null" and not self.token     # Figma plugins, but also any sandbox
        if self.hub is None or not (self._live_origin() or need_key and self.hub.key):
            return self._send("Diese Seite darf sich nicht mit plotart verbinden".encode(), "text/plain; charset=utf-8", 403)
        self.wfile.write(("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                          f"Sec-WebSocket-Accept: {websocket.accept_key(self.headers['Sec-WebSocket-Key'])}\r\n\r\n").encode())
        self.wfile.flush()
        self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.hub.handle(websocket.WebSocket(self.rfile, self.wfile), self.client_address[0], self.connection.settimeout, need_key)

    def do_GET(self):
        if websocket.is_upgrade(self.headers):   # any path, because TouchDesigner only knows host and port
            return self._live_socket()
        path = urlparse(self.path).path
        if path in PAGES:
            self._send((STATIC / PAGES[path]).read_bytes(), "text/html; charset=utf-8")
        elif path in FILES:
            rel, ctype = FILES[path]
            self._send((STATIC / rel).read_bytes(), ctype, cache=rel.startswith(("vendor/", "fonts/")))
        elif path.startswith("/thumbs/"):      # preview images of the example gallery (tools/build_thumbs.py)
            name = unquote(path[len("/thumbs/"):])
            if not re.fullmatch(r"\w+\.webp", name) or not (STATIC / "thumbs" / name).is_file():
                return self._send(b"not found", "text/plain", 404)
            self._send((STATIC / "thumbs" / name).read_bytes(), "image/webp", cache=True)
        elif path == "/backend.js":     # only used by the standalone web app
            self._send(b"", "text/javascript")
        elif path.startswith("/files/"):
            if not self._authorized_query():
                return self._send(b"forbidden", "text/plain", 403)
            name = unquote(path[len("/files/"):])
            target = (OUTPUT_DIR / name).resolve()
            if "/" in name or "\\" in name or target.parent != OUTPUT_DIR.resolve() or not target.is_file():
                return self._send(b"not found", "text/plain", 404)
            self._send_file(target)
        elif path == "/live/file":             # for programs without WebSocket: /live/file?what=glb
            if not self._authorized_query() or not self._own_page() or not self.token and \
                    urlparse("//" + (self.headers.get("Host") or "")).hostname not in LOCAL_HOSTS:
                return self._send(b"forbidden", "text/plain", 403)
            self._live_file()
        elif path == "/api/events":
            if not self._authorized_query():
                return self._send(b"forbidden", "text/plain", 403)
            self._event_stream()
        elif path == "/api/generators":
            if not self._authorized():
                return self._json({"error": "Zugangs-Token fehlt oder ist falsch"}, 403)
            self._json({**bridge.schema(), "output_dir": str(OUTPUT_DIR.resolve())})
        else:
            self._send(b"not found", "text/plain", 404)

    def _live_file(self):
        """The open sketch as svg, png or glb."""
        import base64
        q = dict(p.split("=", 1) for p in urlparse(self.path).query.split("&") if "=" in p)
        what, width = q.get("what", "svg"), q.get("width", "")
        out = self.hub.export(what, int(width) if width.isdigit() else 1600) if self.hub else {"error": "Keine Live-Verbindung"}
        if "error" in out:
            return self._send(out["error"].encode(), "text/plain; charset=utf-8", 409)
        data = out["data"].encode() if what == "svg" else base64.b64decode(out["data"])
        self._send(data, {"svg": "image/svg+xml", "png": "image/png", "glb": "model/gltf-binary"}[what],
                   headers={"X-Plotart-Title": quote(out["title"] or "Skizze")})

    def _event_stream(self):
        """Server-Sent Events: remote control of the Studio (OSC → slider, seed, play …)."""
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        q = queue.Queue(maxsize=500)
        Handler.listeners.append(q)
        hello = {"type": "hello"}
        if self.osc_in is not None:
            hello["osc"] = f"empfange auf Port {self.osc_in.port}" + (
                f", sende an {self.osc_out.addr[0]}:{self.osc_out.addr[1]}" if self.osc_out else "")
        try:
            self.wfile.write(f"data: {json.dumps(hello)}\n\n".encode())
            self.wfile.flush()
            while True:
                try:
                    msg = q.get(timeout=15)
                    self.wfile.write(f"data: {json.dumps(msg, ensure_ascii=False)}\n\n".encode())
                except queue.Empty:
                    self.wfile.write(b": ping\n\n")
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        finally:
            Handler.listeners.remove(q)

    def do_POST(self):
        if not self._own_page():
            return self._json({"error": "Anfragen von fremden Webseiten sind nicht erlaubt"}, 403)
        if not self._authorized():
            return self._json({"error": "Zugangs-Token fehlt oder ist falsch"}, 403)
        try:
            length = int(self.headers.get("Content-Length", 0))
            req = json.loads(self.rfile.read(length) or b"{}")
            cmd = urlparse(self.path).path.removeprefix("/api/")
            if cmd == "save":
                d, svg = bridge.render_request(req)
                OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
                path = OUTPUT_DIR / f"{d.meta['generator']}_{d.meta['seed']}.svg"
                path.write_text(svg, encoding="utf-8")
                self._json({"path": str(path.resolve())})
            elif (out := self._desktop_or_none(cmd, req)) is not None:
                self._json(out, 400 if out.get("error") and out.get("state") != "error" else 200)
            elif cmd in bridge.USER_CODE_COMMANDS:
                req["asset_dirs"] = [str(self.sketches.dir)]
                if self.osc_in is not None:
                    req["osc"] = self.osc_in.snapshot()
                if self.hub is not None:
                    self.hub.remember(req)
                    self.hub.inputs(req)
                    if cmd == "anim_live" and (wants := self.hub.wanted()) is not None:
                        req["live"] = wants
                link_error = resolve_tempo(req) if cmd == "anim_live" else None
                peers = ((req.get("input") or {}).get("tempo") or {}).get("peers")
                worker = self.worker if cmd in FRONT_COMMANDS or self.helpers is None else self.helpers
                if cmd == "anim_part" and self.previews is not None:
                    worker = self.previews
                out = worker.call(cmd, req)
                if cmd == "anim_frames" and out.get("free") and self.previews is not None:
                    out["lanes"] = self.previews.size
                if link_error:
                    out["link_error"] = link_error
                elif peers is not None and isinstance(out.get("tempo"), dict):
                    out["tempo"]["peers"] = peers
                for address, values in out.get("osc_out") or []:
                    self.send_osc(address, values)
                if self.hub is not None and "error" not in out:
                    if cmd == "sketch_run" and not out.get("sketch_error"):
                        self.hub.set_sketch(req.get("source", ""), req.get("params"), int(req.get("seed") or 1),
                                            sketch_doc(req.get("source", ""))[0], out)
                    elif cmd == "anim_live":
                        self.hub.publish(out, from_studio=True)
                # a cancelled run is no fault of the server
                self._json(out, 500 if "error" in out and out["error"] != CANCELLED else 200)
            elif cmd in bridge.COMMANDS:
                self._json(bridge.dispatch(cmd, req))
            else:
                self._send(b"not found", "text/plain", 404)
        except Exception as exc:  # report errors to the UI instead of crashing
            traceback.print_exc()
            self._json({"error": str(exc)}, 500)


def _osc_to_studio(address: str, values: list):
    """Control messages become Studio events; everything else is read by osc() in sketches."""
    v = values[0] if values else None
    if Handler.apps is not None and Handler.apps.on_osc(address, values):
        return
    if address.startswith("/param/") and v is not None:
        Handler.broadcast({"type": "param", "name": unquote(address[len("/param/"):]), "value": v})
    elif address == "/seed" and v is not None:
        Handler.broadcast({"type": "seed", "value": v})
    elif address in ("/random", "/play", "/pause"):
        Handler.broadcast({"type": address[1:]})
    elif address == "/live":
        Handler.broadcast({"type": "live", "value": bool(v) if v is not None else True})


def make_hub(timeout: float = 30.0) -> Hub:
    """The live connection, wired to this server's sketch folder, OSC ports and Studio tabs."""
    hub = Hub(lambda: SketchWorker(timeout=timeout), Handler.token, __version__)
    hub.asset_dirs = [str(Handler.sketches.dir)] if Handler.sketches else []
    hub.on_control = Handler.broadcast
    hub.extra_osc = lambda: Handler.osc_in.snapshot() if Handler.osc_in is not None else {}

    hub.on_osc = Handler.send_osc
    return hub


def make_apps():
    """Connections to other programs; the hub gets the key and the inbox for drawings."""
    from .apps.commands import Apps
    apps = Apps(Handler, Handler.sketches.dir, OUTPUT_DIR)
    Handler.hub.key = apps.key()
    Handler.hub.on_svg = apps.take_svg
    Handler.hub.on_svg_out = apps.gave_svg
    Handler.hub.outputs = lambda source: "leds(" in source and apps.leds is not None or \
        "osc_send(" in source and Handler.osc_out is not None
    return apps


class _IPv6Server(ThreadingHTTPServer):
    address_family = socket.AF_INET6


def _ipv6_loopback(port: int):
    """Also answer on ::1. Browsers try IPv6 first for "localhost"; on Windows a refused ::1
    connection costs about 300 ms – per request, which made the live mode crawl at 3 fps."""
    try:
        srv = _IPv6Server(("::1", port), Handler)
    except OSError:                              # no IPv6 on this machine
        return None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def serve(host: str = "127.0.0.1", port: int = 8765, open_browser: bool = True,
          timeout: float = 30.0, sketch_dir: str | Path = "skizzen",
          osc_in: int | None = None, osc_out: str | None = None, live_web: bool = False,
          play: str | Path | None = None, seed: int = 1, params: dict | None = None, leds: str | None = None, on_ready=None):
    """on_ready(url, stop) is called as soon as the server answers; stop() ends it as Strg+C does."""
    if osc_in:
        Handler.osc_in = Handler.make_osc_in(osc_in)
        print(f"OSC: empfange auf UDP-Port {Handler.osc_in.port} (/param/<Name>, /seed, /play, /pause, osc() in Skizzen)")
    if osc_out:
        from .apps.commands import OscTargets
        Handler.osc_out = OscTargets(osc_out)
        print(f"OSC: sende osc_send()-Nachrichten an {Handler.osc_out.text}")
    Handler.worker = SketchWorker(timeout=timeout, spare=True)
    Handler.helpers = WorkerPool(timeout=timeout)
    # four at most: a browser keeps no more than six connections open, two stay free for everything else
    cores = os.cpu_count() or 1
    Handler.previews = WorkerPool(size=min(4, cores - 1), timeout=timeout) if cores > 2 else None
    Handler.sketches = SketchFolder(sketch_dir)
    Handler.token = None if host in LOCAL_HOSTS else secrets.token_urlsafe(12)
    hub = Handler.hub = make_hub(timeout)
    apps = Handler.apps = make_apps()
    if leds:
        print(apps.run("app_leds", {"target": leds}).get("error") or f"LED-Streifen: {leds}")
    Handler.live_web = live_web
    if play:
        hub.play_file(play, seed, params)
    httpd = ThreadingHTTPServer((host, port), Handler)
    ipv6 = _ipv6_loopback(port) if host in ("127.0.0.1", "localhost") else None
    shown = "localhost" if host in LOCAL_HOSTS or host == "0.0.0.0" else host
    if host in ("127.0.0.1", "localhost") and ipv6 is None:
        shown = "127.0.0.1"                      # "localhost" would try ::1 first – slow on Windows
    url = f"http://{shown}:{port}/"
    if Handler.token:
        url += f"?token={Handler.token}"
        print("Achtung: Der Server ist im Netzwerk erreichbar und führt Python-Code aus.\n"
              "Nur in vertrauenswürdigen Netzen verwenden. Zugriff nur mit diesem Link:")
        if host == "0.0.0.0":
            print("  (am anderen Gerät 'localhost' durch die IP-Adresse dieses Computers ersetzen)")
    print(f"plotart läuft auf {url}  (Beenden mit Strg+C)")
    print(f"Skizzen-Ordner: {Handler.sketches.dir}   ·   Exporte: {OUTPUT_DIR.resolve()}")
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    if on_ready:
        on_ready(url, lambda: threading.Thread(target=httpd.shutdown, daemon=True).start())
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nBeendet.")
    finally:
        if ipv6 is not None:
            ipv6.shutdown()                          # erst anhalten, sonst meldet Windows beim Schließen einen Fehler
            ipv6.server_close()
        if Handler.plot is not None:                 # never leave a machine running without its controls
            Handler.plot.stop()
            Handler.plot.wait(5)
            Handler.plot.close()
            Handler.plot = None
        hub.close()
        apps.close()
        Handler.apps = None
        Handler.worker.close()
        Handler.helpers.close()
        if Handler.previews is not None:
            Handler.previews.close()
            Handler.previews = None
        Handler.exports.close()
