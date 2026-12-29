"""Rezept im Bild: Code, Seed, Regler und eigene Paletten stecken in PNG und SVG und lassen sich wieder öffnen.

PNG: iTXt-Block mit dem Schlüssel „plotart“ (Text, unkomprimiert), SVG: Element <plotart-rezept> in <metadata>.
Das Studio schreibt und liest dasselbe Format in static/extras.js; Änderungen bitte immer an beiden Stellen.
Viele Dienste (Instagram, WhatsApp …) entfernen solche Zusätze beim Hochladen, dann bleibt nur das Bild.
"""
from __future__ import annotations

import html
import json
import re
import struct
import zlib

KEY = b"plotart"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 5 * 1024 * 1024
LANGS = ("python", "p5", "processing", "r", "kotlin", "hydra", "openscad", "openframeworks",
         "typescript", "three")


def make(source: str, seed: int = 1, params: dict | None = None, keys: dict | None = None,
         palettes: dict | None = None, lang: str = "python") -> dict:
    params = dict(params or {})
    keys = keys or params.pop("__keys__", None)
    params.pop("__input__", None)
    out = {"plotart": 1, "lang": lang, "source": source, "seed": int(seed), "params": params}
    if keys:
        out["keys"] = keys
    if palettes:
        out["palettes"] = palettes
    return out


def check(data) -> dict | None:
    """A recipe with the expected types, or None. The code is NOT run here."""
    if not isinstance(data, dict) or not isinstance(data.get("source"), str) or not data["source"].strip():
        return None
    try:
        seed = max(1, int(data.get("seed") or 1))
    except (TypeError, ValueError):
        seed = 1
    lang = data.get("lang") if data.get("lang") in LANGS else "python"
    dicts = {k: data[k] if isinstance(data.get(k), dict) else {} for k in ("params", "keys", "palettes")}
    return {"plotart": 1, "lang": lang, "source": data["source"], "seed": seed, **dicts}


def _chunks(png: bytes):
    if not png.startswith(PNG_SIGNATURE):
        return
    pos = len(PNG_SIGNATURE)
    while pos + 12 <= len(png):
        size, tag = struct.unpack(">I4s", png[pos:pos + 8])
        end = pos + 12 + size
        if end > len(png):
            return
        yield tag, png[pos + 8:end - 4], pos, end
        pos = end


def into_png(png: bytes, recipe: dict) -> bytes:
    """The same picture with the recipe (an older one is replaced)."""
    text = KEY + b"\x00\x00\x00\x00\x00" + json.dumps(recipe, ensure_ascii=False).encode()
    block = struct.pack(">I", len(text)) + b"iTXt" + text + struct.pack(">I", zlib.crc32(b"iTXt" + text) & 0xFFFFFFFF)
    out, done = [PNG_SIGNATURE], False
    for tag, data, start, end in _chunks(png):
        if tag == b"iTXt" and data.startswith(KEY + b"\x00"):
            continue
        out.append(png[start:end])
        if tag == b"IHDR":
            out.append(block)
            done = True
    if not done:
        raise ValueError("Keine PNG-Datei")
    return b"".join(out)


def from_png(png: bytes) -> dict | None:
    for tag, data, _start, _end in _chunks(png):
        if tag == b"iTXt" and data.startswith(KEY + b"\x00\x00\x00\x00\x00") and len(data) < MAX_BYTES:
            try:
                return check(json.loads(data[len(KEY) + 5:].decode()))
            except (UnicodeDecodeError, json.JSONDecodeError):
                return None
    return None


def into_svg(svg: str, recipe: dict) -> str:
    block = f"<plotart-rezept>{html.escape(json.dumps(recipe, ensure_ascii=False), quote=False)}</plotart-rezept>"
    svg = re.sub(r"<plotart-rezept>.*?</plotart-rezept>", "", svg, flags=re.S)
    if "<metadata>" in svg:
        return svg.replace("<metadata>", "<metadata>" + block, 1)
    return re.sub(r"(<svg[^>]*>)", lambda m: f"{m[1]}\n<metadata>{block}</metadata>", svg, count=1)


def from_svg(svg: str) -> dict | None:
    m = re.search(r"<plotart-rezept>(.*?)</plotart-rezept>", svg, re.S)
    if not m or len(m[1]) > MAX_BYTES:
        return None
    try:
        return check(json.loads(html.unescape(m[1])))
    except json.JSONDecodeError:
        return None


def read_file(path) -> dict | None:
    """Recipe of a .png or .svg file, else None."""
    from pathlib import Path
    data = Path(path).read_bytes()
    if data.startswith(PNG_SIGNATURE):
        return from_png(data)
    return from_svg(data.decode("utf-8", "replace"))
