"""The commands app_… of the Studio server. State that outlives one request sits in class Apps."""
from __future__ import annotations

import re
import secrets
from pathlib import Path
from urllib.parse import unquote

from ..sketch.core import SketchError
from ..sketch.data import DataError
from . import kits, programs
from .leds import LedError, LedOutput
from .vector import Exchange, edits_name, uses_edits

MAX_SVG = 12_000_000


class OscTargets:
    """osc_send() to several programs at once: "127.0.0.1:9001, 127.0.0.1:9002"."""

    def __init__(self, text: str):
        from ..osc import OSCClient
        self.clients = []
        for part in text.split(","):
            host, _, port = part.strip().rpartition(":")
            if not port.isdigit() or not 0 < int(port) < 65536:
                raise ValueError(f"„{part.strip()}“ ist kein Ziel. Schreib Adresse und Port, zum Beispiel 127.0.0.1:9001.")
            self.clients.append(OSCClient(host or "127.0.0.1", int(port)))
        self.addr = self.clients[0].addr
        self.text = ", ".join(f"{c.addr[0]}:{c.addr[1]}" for c in self.clients)

    def send(self, address, *values):
        for c in self.clients:
            try:
                c.send(address, *values)
            except OSError:                           # one program less is no reason to skip the others
                pass

    def close(self):
        for c in self.clients:
            c.close()


class Apps:
    def __init__(self, server, folder: Path, output: Path):
        """server: the Handler class of web.py (hub, worker, broadcast, osc_in, osc_out)."""
        self.server, self.folder, self.output = server, Path(folder), Path(output)
        self.exchange = Exchange(self.folder, server.broadcast)
        self.leds: LedOutput | None = None

    # ------------------------------------------------------------- values going out and coming in
    def key(self) -> str:
        """Secret for the Figma plugin; made once, so that a plugin keeps working after a restart."""
        path = self.folder / ".plotart" / "verbindung.key"
        try:
            key = path.read_text(encoding="utf-8").strip()
            if len(key) >= 20:
                return key
        except OSError:
            pass
        path.parent.mkdir(parents=True, exist_ok=True)
        key = secrets.token_urlsafe(24)
        path.write_text(key, encoding="utf-8")
        return key

    def send(self, address: str, values: list):
        """One message of osc_send() or leds()."""
        if address == "/leds":
            if self.leds is not None and values:
                self.leds.show(str(values[0]))
        elif self.server.osc_out is not None:
            try:
                self.server.osc_out.send(address, *values)
            except OSError:
                pass

    def on_osc(self, address: str, values: list) -> bool:
        """/regler/<name or number> 0…1 moves a slider between its limits, whatever these are. True if handled."""
        hub = self.server.hub
        if not address.startswith("/regler/") or hub is None or not values:
            return False
        name, v = unquote(address[len("/regler/"):]), values[0]
        with hub.lock:
            spec = next((p for p in hub.specs if name in (p["name"], p.get("label"))), None)
            if spec is None and name.isdigit() and 0 < int(name) <= len(hub.specs):
                spec = hub.specs[int(name) - 1]
        if spec is None or isinstance(v, str):
            return True
        v = max(0.0, min(1.0, float(v)))
        if spec.get("choices"):
            v = min(len(spec["choices"]) - 1, int(v * len(spec["choices"])))
        elif isinstance(spec.get("default"), bool):
            v = v >= 0.5
        elif spec.get("min") is not None and spec.get("max") is not None:
            v = spec["min"] + v * (spec["max"] - spec["min"])
        hub.set_from_outside({spec["name"]: v})
        return True

    def gave_svg(self, out: dict, source: str):
        """Figma got the drawing: keep this version to compare with what comes back."""
        try:
            self.exchange.lend(_stem(out["title"]), out["data"], source)
        except (SketchError, DataError, OSError):         # the drawing is there all the same
            pass

    def take_svg(self, client: str, title: str, svg: str) -> dict:
        """A drawing from Figma. If it is ours, it counts as changes to the sketch, otherwise it is a new file."""
        if len(svg) > MAX_SVG or "<svg" not in svg[:2000]:
            return {"error": "Das ist keine SVG-Zeichnung oder sie ist zu groß."}
        stem = _stem(title)
        try:
            if re.search(r'id="form\w+"', svg) and self.exchange.lent(stem):
                out = {"type": "vector", **self.exchange.take_back(stem, svg), "open": stem == _stem(self.server.hub.title)}
                self.server.broadcast(out)
                return {"summary": out["summary"]}
            daten = self.folder / "daten"
            daten.mkdir(parents=True, exist_ok=True)
            name, n = f"{stem}.svg", 2
            while (daten / name).exists():
                name, n = f"{stem}_{n}.svg", n + 1
            (daten / name).write_text(svg, encoding="utf-8")
        except (SketchError, DataError, OSError) as exc:
            return {"error": str(exc)}
        self.server.broadcast({"type": "svg_file", "file": name, "from": client})
        return {"file": name}

    # ------------------------------------------------------------- commands
    def status(self) -> dict:
        s = self.server
        return {"programs": programs.available(), "kits": kits.catalog(), "open": sorted(self.exchange.open),
                "osc_in": s.osc_in.port if s.osc_in else None, "osc_out": getattr(s.osc_out, "text", None) or
                (f"{s.osc_out.addr[0]}:{s.osc_out.addr[1]}" if s.osc_out else ""),
                "osc_count": s.osc_in.count if s.osc_in else 0, "leds": self.leds.status() if self.leds else None}

    def run(self, cmd: str, req: dict) -> dict | None:
        try:
            fn = getattr(self, "cmd_" + cmd.removeprefix("app_"), None)
            return fn(req) if fn else None
        except (SketchError, DataError, LedError, kits.KitError, ValueError, OSError) as exc:
            return {"error": str(exc)}

    def cmd_status(self, req):
        return self.status()

    def cmd_vector_open(self, req):
        """The drawing as a file with layers, opened in a program ("program": "" = only show the file)."""
        stem = _stem(req.get("name"))
        source = str(req.get("source") or "")
        # the old changes must be in the picture, or the next round would start without them
        out = self.server.worker.call("sketch_layered", {k: v for k, v in req.items() if k != "program"} |
                                      {"asset_dirs": [str(self.folder)]})
        if out.get("sketch_error"):
            return {"error": f"Die Skizze hat einen Fehler: {out['sketch_error'].get('message')}"}
        if out.get("error"):
            return out
        res = self.exchange.begin(stem, out["svg"], source)
        path = Path(res["file"])
        program = str(req.get("program") or "")
        started = programs.start(program, path) if program in programs.NAMES else False
        if not started and req.get("reveal", True):
            programs.reveal(path)
        return {**res, "stem": stem, "started": started, "program": programs.NAMES.get(program, "")}

    def cmd_vector_fetch(self, req):
        out = self.exchange.fetch(_stem(req.get("name")))
        return {**out, "used": uses_edits(str(req.get("source") or ""), out["stem"])}

    def cmd_vector_reset(self, req):
        """Forget the changes: the file stays as a backup."""
        path = self.folder / "daten" / edits_name(_stem(req.get("name")))
        if path.exists():
            path.replace(path.with_suffix(".alt.json"))
        return {"file": path.name}

    def cmd_osc(self, req):
        """{"in": port or 0, "out": "host:port, host:port"} – also while the Studio is running."""
        s = self.server
        if "out" in req:
            new = OscTargets(str(req["out"])) if str(req["out"]).strip() else None
            old, s.osc_out = s.osc_out, new
            if old is not None:
                old.close()
        if "in" in req:
            port = int(req["in"] or 0)
            if port and not 1024 <= port < 65536:
                raise ValueError("Der Port muss zwischen 1024 und 65535 liegen.")
            if s.osc_in is not None and s.osc_in.port != port:
                old, s.osc_in = s.osc_in, None
                old.close()
            if port and s.osc_in is None:
                try:
                    s.osc_in = s.make_osc_in(port)
                except OSError as exc:
                    raise ValueError(f"Port {port} ist schon belegt. Bitte einen anderen nehmen.") from exc
        return self.status()

    def cmd_leds(self, req):
        """{"target": "wled:192.168.1.50" | "usb:COM5" | ""}"""
        if self.leds is not None:
            self.leds.close()
            self.leds = None
        if str(req.get("target") or "").strip():
            self.leds = LedOutput(str(req["target"]), self._sensors, keep=self._strip_wanted)
        return self.status()

    def cmd_ports(self, req):
        from ..machines import MachineError
        from ..machines.drivers import list_ports
        try:
            return {"ports": list_ports()}
        except MachineError:                          # without pyserial: type the port by hand
            return {"ports": []}

    def cmd_kit(self, req):
        port = int(req.get("port") or 8765)
        return kits.write(str(req.get("program") or ""), self.output, port, self.key())

    def _strip_wanted(self) -> bool:
        hub = self.server.hub
        return hub is not None and "leds(" in (hub.source or "")

    def _sensors(self, values: dict):
        hub = self.server.hub
        if hub is not None:
            with hub.lock:
                hub.values.update({f"/sensor/{k}": [v] for k, v in values.items()})

    def close(self):
        self.exchange.close()
        if self.leds is not None:
            self.leds.close()


def _stem(name) -> str:
    name = str(name or "").replace("\\", "/").rsplit("/", 1)[-1]
    name = re.sub(r"\.(py|svg)$", "", name)
    return re.sub(r"[^\w\-]+", "_", name).strip("_")[:60] or "skizze"
