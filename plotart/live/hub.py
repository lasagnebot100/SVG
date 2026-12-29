"""Connected programs, the shared state and the player behind the live connection.

The Studio tells the hub which sketch is open (set_sketch) and passes on the frames of its
interactive mode (publish). Whenever nothing comes from there, the player keeps the sketch running
in a process of its own, but only while a connected program wants pictures, lines or bodies.
Clients can move sliders, change the seed and send values and pictures. They can never send code.
"""
from __future__ import annotations

import hmac
import json
import threading
import time
from collections import deque
from pathlib import Path

from ..params import Param
from .stream import FORMATS, MAX_WIDTH, picture_type
from .websocket import Closed, WebSocket

MAX_CLIENTS = 16
MAX_VALUES = 500                 # different osc() addresses sent by clients
MAX_IMAGES = 8
STUDIO_PAUSE = 1.0               # seconds without a Studio frame until the player takes over
HELLO_TIMEOUT = 10.0


class Client:
    """One connected program. Pictures wait in a slot: a slow program skips frames instead of lagging."""

    def __init__(self, ws: WebSocket, where: str = ""):
        self.ws, self.where = ws, where
        self.name = "unbekannt"
        self.format, self.width, self.fps = "png", 1024, 60.0
        self.wants: set[str] = set()                # image, lines, mesh, osc
        self.queue: deque = deque(maxlen=500)
        self.slots: dict = {}
        self.cond = threading.Condition()
        self.done = False
        self.sent = 0
        self.last_frame = 0.0
        self.since = time.time()

    def put(self, msg: dict):
        with self.cond:
            self.queue.append(json.dumps(msg, ensure_ascii=False))
            self.cond.notify()

    def put_slot(self, slot: str, parts: list):
        with self.cond:
            self.slots[slot] = parts
            self.cond.notify()

    def run_writer(self):
        try:
            while True:
                with self.cond:
                    while not (self.queue or self.slots or self.done):
                        self.cond.wait()
                    if self.done:
                        return
                    parts = list(self.queue)
                    self.queue.clear()
                    for p in self.slots.values():
                        parts += p
                    self.slots.clear()
                for p in parts:
                    self.ws.send(p)
                    self.sent += len(p)
        except Closed:
            pass

    def stop(self):
        with self.cond:
            self.done = True
            self.cond.notify_all()

    def info(self) -> dict:
        return {"name": self.name, "where": self.where, "wants": sorted(self.wants), "format": self.format,
                "width": self.width, "seconds": round(time.time() - self.since)}


class Hub:
    def __init__(self, worker_factory=None, token: str | None = None, version: str = ""):
        self.worker_factory, self.token, self.version = worker_factory, token, version
        self.lock = threading.RLock()
        self.context: dict = {}                 # palettes, camera, sensors: see remember()
        self.wake = threading.Condition(self.lock)
        self.clients: list[Client] = []
        self.source, self.params, self.seed, self.title = None, {}, 1, ""
        self.specs: list[dict] = []
        self.meta: dict = {}
        self.playing, self.closing = True, False
        self.version_no, self.drawn_no = 1, 0        # still pictures are only drawn again after a change
        self.restart = True
        self.touched: dict[str, float] = {}          # slider → when a client moved it
        self.values: dict[str, list] = {}
        self.images: dict[str, tuple] = {}
        self.image_no = 0
        self.last_studio = 0.0
        self.asset_dirs: list[str] = []
        self.error = None
        self.file, self.file_time = None, None       # plotart live <file>
        self.worker, self.thread = None, None
        self.on_control = lambda msg: None           # → open Studio tabs (Server-Sent Events)
        self.outputs = lambda source: False          # does an LED strip or an OSC target need the sketch to run?
        self.on_osc = lambda address, values: None   # → UDP (studio --osc-out)
        self.extra_osc = lambda: {}                  # ← UDP (studio --osc-in)
        self.key: str | None = None                  # opens the door for Figma plugins (Origin "null"), see handle()
        self.on_svg_out = lambda out, source: None   # a program got the drawing
        self.on_svg = None                           # a drawing from another program: f(client name, title, svg) → answer

    # ----------------------------------------------------------------- state
    def sketch_message(self) -> dict:
        with self.lock:
            params = [{**{k: p.get(k) for k in ("name", "label", "kind", "min", "max", "step", "choices")},
                       "value": self.params.get(p["name"], p.get("default"))} for p in self.specs]
            return {"type": "sketch", "title": self.title, "seed": self.seed, "playing": self.playing,
                    "params": params, **self.meta}

    def _changed(self):
        self.version_no += 1
        self.wake.notify_all()

    def set_sketch(self, source: str, params: dict | None, seed: int, title: str = "", info: dict | None = None):
        """The open sketch of the Studio (or of `plotart live`), after a run without errors."""
        params = dict(params or {})
        params.pop("__input__", None)
        with self.lock:
            now = time.monotonic()
            for name, t in self.touched.items():     # the Studio may still hold the value from before
                if now - t < 0.6 and name in self.params:
                    params[name] = self.params[name]
            if source != self.source or seed != self.seed:
                self.restart = True
            old = self.sketch_message()
            failed = self.error
            self.source, self.params, self.seed, self.error = source, params, int(seed), None
            self.title = title
            if info:
                self._take_info(info)
            new = self.sketch_message()
            self._changed()
        if failed:                                   # otherwise the programs keep showing the old error
            self.broadcast({"type": "error", "message": ""})
        if new != old:
            self.broadcast(new)

    def _take_info(self, info: dict):
        self.specs = info.get("params") or []
        self.meta = {k: info.get(k) for k in ("width", "height", "unit", "animated", "fps")}

    def broadcast(self, msg: dict, skip: Client | None = None):
        for c in list(self.clients):
            if c is not skip:
                c.put(msg)

    def wanted(self) -> dict | None:
        """What stream.Streamer.frame() has to deliver, or None if nobody wants anything."""
        with self.lock:
            images = sorted({(c.format, c.width) for c in self.clients if "image" in c.wants})
            lines = any("lines" in c.wants for c in self.clients)
            mesh = any("mesh" in c.wants for c in self.clients)
        if not (images or lines or mesh):
            return None
        return {"images": [list(i) for i in images], "lines": lines, "mesh": mesh}

    def osc_values(self) -> dict:
        with self.lock:
            return {**self.extra_osc(), **self.values}

    def inputs(self, req: dict) -> dict:
        """Adds the values and pictures of the clients to a request for the sketch process."""
        osc = self.osc_values()
        if osc:
            req["osc"] = osc
        if "sensor(" in (req.get("source") or ""):   # an ESP32 sends /sensor/<name> over WLAN
            wlan = {a[len("/sensor/"):]: v[0] for a, v in osc.items() if a.startswith("/sensor/") and v}
            if wlan:
                req["sensors"] = {**wlan, **(req.get("sensors") or {})}
        if self.images and "live_image" in (req.get("source") or ""):
            req["live_images"] = dict(self.images)
        for key, value in dict(self.context).items():
            req.setdefault(key, value)
        return req

    def remember(self, req: dict):
        """Own palettes, camera and sensors sent by the Studio: the background player needs them too."""
        self.context.update({k: req[k] for k in ("palettes", "camera", "sensors") if k in req})

    # ----------------------------------------------------------------- frames
    def publish(self, out: dict, from_studio: bool = False):
        """Hands the result of anim_live (with "live") on to the clients and removes the raw data from it."""
        if from_studio:
            self.last_studio = time.monotonic()
        live = out.pop("live", None) or {}
        now = time.monotonic()
        head = {"type": "frame", "index": (out.get("frame") or {}).get("index", 0), **(out.get("tempo") or {})}
        for c in list(self.clients):
            if now - c.last_frame < 0.9 / c.fps:
                if (self.meta or {}).get("animated"):
                    continue                        # the program asked for fewer frames per second
            c.last_frame = now
            data = (live.get("images") or {}).get(f"{c.format}:{c.width}")
            if "image" in c.wants and data:
                c.put_slot("image", [json.dumps(head), data])
            elif c.wants & {"lines", "mesh"}:
                c.put_slot("frame", [json.dumps(head)])
            for kind in ("lines", "mesh"):
                if kind in c.wants and live.get(kind) is not None:
                    c.put_slot(kind, [json.dumps({"type": kind, **live[kind]}, separators=(",", ":"))])
        for address, values in out.get("osc_out") or []:
            for c in list(self.clients):
                if "osc" in c.wants:
                    c.put({"type": "osc", "address": address, "values": values})

    def _report(self, err: dict | str | None):
        text = None
        if err:
            text = err if isinstance(err, str) else \
                (f"Zeile {err['line']}: " if err.get("line") else "") + str(err.get("message"))
        if text != self.error:
            self.error = text
            self.broadcast({"type": "error", "message": text or ""})

    def _check_file(self):
        """plotart live: take over the file again whenever it was saved."""
        try:
            t = self.file.stat().st_mtime_ns
            if t == self.file_time:
                return
            self.file_time = t
            source = self.file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            self._report(f"Skizze nicht lesbar: {exc}")
            return
        from ..viewer import sketch_doc
        self.set_sketch(source, self.params, self.seed, sketch_doc(source)[0])

    def play_file(self, path: str | Path, seed: int = 1, params: dict | None = None):
        from ..sketch.palettes import load_near
        self.file, self.seed, self.params = Path(path), int(seed), dict(params or {})
        self.context["palettes"] = load_near(path)
        self._check_file()
        self._start_player()

    def _start_player(self):
        with self.lock:
            if self.thread is None and self.worker_factory is not None:
                self.worker = self.worker or self.worker_factory()
                self.thread = threading.Thread(target=self._play, daemon=True, name="live-player")
                self.thread.start()

    def _play(self):
        next_check = 0.0
        while not self.closing:
            t0 = time.monotonic()
            if self.file is not None and t0 >= next_check:
                next_check = t0 + 0.5
                self._check_file()
            with self.lock:
                wants = self.wanted()
                animated = self.meta.get("animated", True)
                due = self.playing if animated else self.version_no != self.drawn_no
                due = due or self.version_no != self.drawn_no        # a slider moved while paused
                # headless: also without pictures the sketch must run once, so that its sliders are known
                need = wants is not None or any("osc" in c.wants for c in self.clients) or \
                    (self.file is not None and not self.meta) or self.source is not None and self.outputs(self.source)
                if self.source is None or self.error and self.version_no == self.drawn_no or not need or not due \
                        or t0 - self.last_studio < STUDIO_PAUSE:
                    self.wake.wait(0.25)
                    continue
                self.drawn_no = self.version_no
                req = {"source": self.source, "params": dict(self.params), "seed": self.seed, "hot": True,
                       "restart": self.restart or not animated, "asset_dirs": list(self.asset_dirs),
                       "live": wants or {}, "headless": True}
                self.restart = False
                self.inputs(req)
            out = self.worker.call("anim_live", req)
            err = out.get("error") or out.get("hot_error") or out.get("sketch_error")
            self._report(err or out.get("live_error"))
            if err:
                self.restart = True
                continue
            info = out.get("info")
            if info:
                with self.lock:
                    before = self.sketch_message()
                    self._take_info(info)
                    after = self.sketch_message()
                if after != before:
                    self.broadcast(after)
            self.publish(out)
            for address, values in out.get("osc_out") or []:
                self.on_osc(address, values)
            if self.meta.get("animated"):
                rest = 1 / max(1.0, float(self.meta.get("fps") or 30)) - (time.monotonic() - t0)
                if rest > 0:
                    time.sleep(rest)

    # ----------------------------------------------------------------- whole files
    def export(self, what: str, width: int = 1600, height3d: float = 2.0) -> dict:
        """The open sketch as a file: {"what", "title", "seed", "data": text (svg) or base64 (png, glb)} or {"error"}."""
        with self.lock:
            if self.source is None:
                return {"error": "Im Studio ist noch keine Skizze gelaufen."}
            req = {"source": self.source, "params": dict(self.params), "seed": self.seed,
                   "asset_dirs": list(self.asset_dirs)}
            longest = max(self.meta.get("width") or 800, self.meta.get("height") or 800)
            head = {"what": what, "title": self.title, "seed": self.seed}
            self.inputs(req)
        if what == "svg":
            cmd, field = "sketch_layered", "svg"
        elif what == "png":
            cmd, field = "sketch_png", "png_base64"
            req["scale"] = max(16, min(MAX_WIDTH * 2, int(width))) / longest
        elif what == "glb":                          # metres: the longer side of the canvas becomes 2 m
            cmd, field = "sketch_3d", "glb_base64"
            req["scale"] = height3d / longest
        else:
            return {"error": "Möglich sind svg, png und glb."}
        with self.lock:
            if self.worker is None and self.worker_factory is not None:
                self.worker = self.worker_factory()
        if self.worker is None:
            return {"error": "Kein Skizzen-Prozess verfügbar"}
        out = self.worker.call(cmd, req)
        err = out.get("sketch_error")
        if err:
            return {"error": f"Die Skizze hat einen Fehler: {err.get('message')}"}
        if out.get("error"):
            return {"error": out["error"]}
        return {**head, "data": out[field]}

    # ----------------------------------------------------------------- one client
    def handle(self, ws: WebSocket, where: str = "", settimeout=lambda s: None, need_key: bool = False):
        """Serves a connection until it ends (runs in the thread of the request).

        need_key: the origin says nothing about who is there (Figma plugins, but also any page in a sandbox).
        Then "hello" must contain the key that plotart wrote into the plugin."""
        client = Client(ws, where)
        settimeout(HELLO_TIMEOUT)
        try:
            hello = self._parse(ws.receive())
            if hello.get("type") != "hello":
                raise Closed("hello fehlt")
            if need_key and not (self.key and hmac.compare_digest(str(hello.get("key") or "").encode(), self.key.encode())):
                ws.close(1008)
                return
            if self.token:
                if not hmac.compare_digest(str(hello.get("token") or "").encode(), self.token.encode()):
                    ws.send(json.dumps({"type": "error", "message": "Zugangs-Token fehlt oder ist falsch"}))
                    ws.close(1008)
                    return
            settimeout(None)
            with self.lock:
                if len(self.clients) >= MAX_CLIENTS:
                    ws.close(1013)
                    return
                self.clients.append(client)
            self._configure(client, hello)
            client.put({"type": "hello", "program": "plotart", "version": self.version})
            client.put(self.sketch_message())
            if self.error:
                client.put({"type": "error", "message": self.error})
            threading.Thread(target=client.run_writer, daemon=True, name="live-writer").start()
            self._start_player()
            self.on_control({"type": "live_clients"})
            while True:
                msg = ws.receive()
                if isinstance(msg, bytes):
                    self._picture(client, msg)
                else:
                    self._message(client, self._parse(msg))
        except (Closed, OSError):
            pass
        finally:
            client.stop()
            ws.closed = True
            with self.lock:
                known = client in self.clients
                if known:
                    self.clients.remove(client)
            if known:
                self.on_control({"type": "live_clients"})

    @staticmethod
    def _parse(msg) -> dict:
        try:
            data = json.loads(msg) if isinstance(msg, str) else None
        except (ValueError, RecursionError):
            data = None
        return data if isinstance(data, dict) else {}

    def _configure(self, c: Client, msg: dict):
        with self.lock:
            if isinstance(msg.get("name"), str) and msg["name"].strip():
                c.name = msg["name"].strip()[:60]
            if isinstance(msg.get("want"), list):
                c.wants = {w for w in msg["want"] if w in ("image", "lines", "mesh", "osc")}
            if msg.get("format") in FORMATS:
                c.format = msg["format"]
            c.width = int(_number(msg.get("width"), c.width, 16, MAX_WIDTH))
            c.fps = _number(msg.get("fps"), c.fps, 0.1, 120)
            c.last_frame = 0.0
            self._changed()                          # a still picture is drawn again for this program

    def _picture(self, c: Client, data: bytes):
        if picture_type(data) is None:
            c.put({"type": "error", "message": "Bilder bitte als PNG, JPEG oder WebP senden."})
            return
        with self.lock:
            if c.name not in self.images and len(self.images) >= MAX_IMAGES:
                self.images.pop(next(iter(self.images)))
            self.image_no += 1
            self.images[c.name] = (self.image_no, data)
            if "live_image" in (self.source or ""):
                self._changed()

    def _message(self, c: Client, msg: dict):
        kind = msg.get("type")
        if kind == "hello":
            self._configure(c, msg)
        elif kind == "param":
            self._set_params(c, {str(msg.get("name")): msg.get("value")})
        elif kind == "params" and isinstance(msg.get("values"), dict):
            self._set_params(c, msg["values"])
        elif kind == "get":                          # in a thread of its own, so that sliders keep moving meanwhile
            def answer():
                source = self.source
                out = self.export(str(msg.get("what")), int(_number(msg.get("width"), 1600, 16, MAX_WIDTH * 2)))
                if out.get("what") == "svg":
                    self.on_svg_out(out, source)
                c.put({"type": "file", "id": msg.get("id"), **out})
            threading.Thread(target=answer, daemon=True, name="live-file").start()
        elif kind == "svg" and isinstance(msg.get("data"), str):
            out = self.on_svg(c.name, str(msg.get("title") or "")[:80], msg["data"]) if self.on_svg else \
                {"error": "Das Studio läuft nicht."}
            c.put({"type": "taken", "id": msg.get("id"), **out})
        elif kind == "values" and isinstance(msg.get("values"), dict):
            with self.lock:
                for address, v in list(msg["values"].items())[:MAX_VALUES]:
                    vals = [x for x in (v if isinstance(v, list) else [v])[:64]
                            if isinstance(x, (int, float, str, bool))]
                    address = "/" + str(address).strip().lstrip("/")[:200]
                    if vals and (address in self.values or len(self.values) < MAX_VALUES):
                        self.values[address] = vals
                if "osc" in (self.source or "") and not self.meta.get("animated", True):
                    self._changed()
        elif kind in ("seed", "random"):
            import random
            new = int(_number(msg.get("value"), self.seed, 1, 2 ** 31)) if kind == "seed" \
                else random.SystemRandom().randint(1, 999_999)
            with self.lock:
                if new == self.seed:
                    return
                self.seed, self.restart = new, True
                self._changed()
            self.on_control({"type": "seed", "value": new})
            self.broadcast(self.sketch_message())
        elif kind in ("play", "pause"):
            with self.lock:
                self.playing = kind == "play"
                self.wake.notify_all()
            self.on_control({"type": kind})
            self.broadcast(self.sketch_message())

    def set_from_outside(self, values: dict):
        """Sliders moved by something without a connection of its own (OSC from Ableton, Max …)."""
        self._set_params(None, values)

    def _set_params(self, c: Client | None, values: dict):
        changed = {}
        with self.lock:
            specs = {p["name"]: p for p in self.specs}
            labels = {p.get("label"): p["name"] for p in self.specs}
            for name, raw in values.items():
                name = name if name in specs else labels.get(name)
                if name is None or not isinstance(raw, (int, float, str, bool)):
                    continue
                p = specs[name]
                choices = [tuple(x) for x in p.get("choices") or []] or None
                if choices and isinstance(raw, (int, float)) and str(raw) not in [x[0] for x in choices]:
                    raw = choices[max(0, min(len(choices) - 1, int(raw)))][0]      # number of the choice
                value = Param(name, name, p.get("default"), p.get("min"), p.get("max"), p.get("step"),
                              choices, kind=p.get("kind") or "").parse(raw)
                if self.params.get(name, p.get("default")) != value:
                    changed[name] = value
                    self.params[name] = value
                    self.touched[name] = time.monotonic()
            if changed:
                self._changed()
        for name, value in changed.items():
            self.on_control({"type": "param", "name": name, "value": value})
            self.broadcast({"type": "param", "name": name, "value": value}, skip=c)

    def status(self) -> dict:
        with self.lock:
            return {"clients": [c.info() for c in self.clients], "title": self.title, "playing": self.playing,
                    "images": sorted(self.images), "values": len(self.values), "error": self.error}

    def close(self):
        self.closing = True
        for c in list(self.clients):
            c.stop()
            c.ws.close(1001)
        with self.lock:
            self.wake.notify_all()
        if self.worker is not None:
            self.worker.close()


def _number(v, default: float, lo: float, hi: float) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v:
        return default
    return max(lo, min(hi, v))
