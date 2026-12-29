"""LED strips: leds() in a sketch → WLED over WLAN, or an Arduino/ESP32 over USB.

    wled:192.168.1.50        WLED realtime protocol DNRGB over UDP (https://kno.wled.ge/interfaces/udp-realtime/)
    usb:COM5                 Adalight protocol: "Ada", number of LEDs − 1 (2 bytes), check byte, then R G B …

A USB port belongs to one program only. So the board's sensor lines ("licht:512, taste:1") are read here as well.
"""
from __future__ import annotations

import json
import math
import re
import socket
import threading
import time

WLED_PORT = 21324
PER_PACKET = 489
MAX_LEDS = 4096
FPS = 60
_PAIR = re.compile(r"([^\s:=,;][^:=,;]*)\s*[:=]\s*(-?\d+(?:\.\d+)?(?:e[-+]?\d+)?)", re.I)


class LedError(Exception):
    pass


def wled_packets(rgb: bytes, timeout: int = 2) -> list[bytes]:
    """Without new data the strip goes back to its own effect after `timeout` seconds."""
    n = len(rgb) // 3
    return [bytes((4, timeout, start >> 8, start & 255)) + rgb[start * 3:(start + PER_PACKET) * 3]
            for start in range(0, n, PER_PACKET)]


def adalight(rgb: bytes) -> bytes:
    n = max(0, len(rgb) // 3 - 1)
    hi, lo = n >> 8, n & 255
    return b"Ada" + bytes((hi, lo, hi ^ lo ^ 0x55)) + rgb


def parse_line(line: str) -> dict[str, float]:
    """One line of a board, the same spellings as in static/inputs.js (docs/sensoren.md)."""
    line = line.strip()
    out: dict[str, float] = {}
    try:
        if line.startswith("{"):
            pairs = list(json.loads(line).items())
        elif re.search(r"[:=]", line):
            pairs = [(m[1], m[2]) for m in _PAIR.finditer(line)]
        else:
            pairs = list(enumerate(re.split(r"[\s,;]+", line)))
    except (ValueError, AttributeError):
        return out
    for name, value in pairs[:64]:
        try:
            v = float(value)
        except (TypeError, ValueError):
            continue
        if math.isfinite(v):
            out[str(name).strip()[:40] or "wert"] = v
    return out


class LedOutput:
    def __init__(self, target: str, on_sensors=lambda values: None, open_serial=None, keep=lambda: False):
        """keep: is the same picture still wanted? Then it is repeated, because WLED forgets it after 2 seconds."""
        kind, _, where = target.strip().partition(":")
        self.target, self.on_sensors, self.keep = target.strip(), on_sensors, keep
        self.sock = self.port = None
        self.error, self.frames, self.count = None, 0, 0
        if kind == "wled" and re.fullmatch(r"[\w.\-]+(:\d+)?", where):
            host, _, port = where.partition(":")
            try:
                self.addr = (socket.gethostbyname(host), int(port or WLED_PORT))
            except OSError as exc:
                raise LedError(f"„{host}“ ist im Netzwerk nicht zu finden. Stimmt die Adresse?") from exc
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        elif kind == "usb" and where:
            name, _, baud = where.partition("@")
            self.port = (open_serial or _open_serial)(name, int(baud) if baud.isdigit() else 115200)
        else:
            raise LedError("Schreib wled:ADRESSE (zum Beispiel wled:192.168.1.50) oder usb:ANSCHLUSS (zum Beispiel usb:COM5).")
        self.cond = threading.Condition()
        self.next: bytes | None = None
        self.closing = False
        threading.Thread(target=self._write, daemon=True, name="led-out").start()
        if self.port is not None:
            threading.Thread(target=self._read, daemon=True, name="led-sensors").start()

    def show(self, hexcolors: str):
        """"ff0000 00ff00 …" without blanks. A slow strip skips pictures instead of lagging."""
        try:
            rgb = bytes.fromhex(hexcolors[:MAX_LEDS * 6])
        except ValueError:
            return
        if not rgb or len(rgb) % 3:
            return
        with self.cond:
            self.next = rgb
            self.cond.notify()

    def _write(self):
        last = None
        while True:
            with self.cond:
                while self.next is None and not self.closing:
                    if not self.cond.wait(1.0) and last is not None and self.keep():
                        self.next = last
                if self.closing:
                    return
                rgb = last = self.next
                self.next = None
            try:
                if self.sock is not None:
                    for p in wled_packets(rgb):
                        self.sock.sendto(p, self.addr)
                else:
                    self.port.write(adalight(rgb))
                self.frames, self.count, self.error = self.frames + 1, len(rgb) // 3, None
            except Exception as exc:   # noqa: BLE001 – cable pulled out, network gone: say so, keep running
                self.error = str(exc)
            time.sleep(1 / FPS)

    def _read(self):
        rest = b""
        while not self.closing:
            try:
                data = self.port.read(256)
            except Exception as exc:   # noqa: BLE001
                self.error = str(exc)
                return
            rest = (rest + data)[-4000:]
            *lines, rest = rest.split(b"\n")
            for line in lines:
                values = parse_line(line.decode("utf-8", "replace"))
                if values:
                    self.on_sensors(values)

    def status(self) -> dict:
        return {"target": self.target, "frames": self.frames, "count": self.count, "error": self.error}

    def close(self):
        with self.cond:
            self.closing = True
            self.cond.notify()
        for x in (self.sock, self.port):
            if x is not None:
                x.close()


def _open_serial(name: str, baud: int):
    try:
        import serial
    except ImportError as exc:
        raise LedError("Für USB fehlt das Paket pyserial. Installieren mit: pip install pyserial") from exc
    try:
        return serial.Serial(name, baud, timeout=0.2, write_timeout=2)
    except (serial.SerialException, ValueError, OSError) as exc:
        raise LedError(f"Der Anschluss {name} lässt sich nicht öffnen. Ist er noch in der Arduino IDE oder im "
                       f"Browser verbunden? ({exc})") from exc
