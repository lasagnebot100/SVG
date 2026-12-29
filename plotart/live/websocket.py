"""Server side of the WebSocket protocol (RFC 6455) – standard library only.

https://www.rfc-editor.org/rfc/rfc6455
"""
from __future__ import annotations

import base64
import hashlib
import struct
import threading

GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
TEXT, BINARY, CLOSE, PING, PONG = 1, 2, 8, 9, 10
MAX_MESSAGE = 16 * 1024 * 1024


class Closed(Exception):
    """The connection ended (or broke the protocol)."""


def accept_key(key: str) -> str:
    return base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode()


def is_upgrade(headers) -> bool:
    return (headers.get("Upgrade", "").lower() == "websocket"
            and "upgrade" in headers.get("Connection", "").lower() and bool(headers.get("Sec-WebSocket-Key")))


def encode(opcode: int, data: bytes, mask: bytes | None = None) -> bytes:
    """One unfragmented frame. Servers send without a mask, clients (tests) with one."""
    n, m = len(data), 0x80 if mask else 0
    if n < 126:
        head = struct.pack("!BB", 0x80 | opcode, m | n)
    elif n < 65536:
        head = struct.pack("!BBH", 0x80 | opcode, m | 126, n)
    else:
        head = struct.pack("!BBQ", 0x80 | opcode, m | 127, n)
    return head + (mask + _mask(data, mask) if mask else data)


def _mask(data: bytes, key: bytes) -> bytes:
    if not data:
        return b""
    n = len(data)
    k = (key * (n // 4 + 1))[:n]
    return (int.from_bytes(data, "big") ^ int.from_bytes(k, "big")).to_bytes(n, "big")


class WebSocket:
    """An accepted connection: receive() from one thread, send() from any."""

    def __init__(self, rfile, wfile, limit: int = MAX_MESSAGE, need_mask: bool = True):
        self.rfile, self.wfile, self.limit, self.need_mask = rfile, wfile, limit, need_mask
        self.lock = threading.Lock()
        self.closed = False

    def _read(self, n: int) -> bytes:
        try:
            data = self.rfile.read(n) if n else b""
        except (OSError, ValueError) as exc:
            raise Closed(str(exc)) from None
        if len(data) < n:
            raise Closed("Verbindung beendet")
        return data

    def _frame(self, room: int) -> tuple[bool, int, bytes]:
        b0, b1 = self._read(2)
        opcode, n = b0 & 0x0F, b1 & 0x7F
        if b0 & 0x70:
            raise Closed("Erweiterungen sind nicht vereinbart")
        if self.need_mask and not b1 & 0x80:
            raise Closed("Daten ohne Maske")
        if opcode >= 8 and (n > 125 or not b0 & 0x80):
            raise Closed("ungültiger Steuer-Rahmen")
        if n == 126:
            (n,) = struct.unpack("!H", self._read(2))
        elif n == 127:
            (n,) = struct.unpack("!Q", self._read(8))
        if n > room:
            self.close(1009)
            raise Closed("Nachricht zu groß")
        key = self._read(4) if b1 & 0x80 else None
        data = self._read(n)
        return bool(b0 & 0x80), opcode, _mask(data, key) if key else data

    def receive(self) -> str | bytes:
        """Next whole message: str (text) or bytes (binary). Raises Closed at the end."""
        parts, kind, size = [], None, 0
        while True:
            fin, opcode, data = self._frame(self.limit - size)
            if opcode == PING:
                self.send(data, PONG)
                continue
            if opcode == PONG:
                continue
            if opcode == CLOSE:
                self.close()
                raise Closed("geschlossen")
            if (opcode == 0) != (kind is not None) or opcode not in (0, TEXT, BINARY):
                self.close(1002)
                raise Closed("ungültige Reihenfolge")
            kind = kind or opcode
            parts.append(data)
            size += len(data)
            if fin:
                whole = b"".join(parts)
                if kind == BINARY:
                    return whole
                try:
                    return whole.decode("utf-8")
                except UnicodeDecodeError:
                    self.close(1007)
                    raise Closed("kein gültiges UTF-8") from None

    def send(self, data: str | bytes, opcode: int | None = None):
        if opcode is None:
            opcode = TEXT if isinstance(data, str) else BINARY
        if isinstance(data, str):
            data = data.encode("utf-8")
        with self.lock:
            if self.closed:
                raise Closed("geschlossen")
            try:
                self.wfile.write(encode(opcode, data))
                self.wfile.flush()
            except (OSError, ValueError) as exc:
                self.closed = True
                raise Closed(str(exc)) from None

    def close(self, code: int = 1000):
        try:
            self.send(struct.pack("!H", code), CLOSE)
        except Closed:
            pass
        self.closed = True
