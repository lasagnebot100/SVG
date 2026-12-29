"""TIFF files with 8 or 16 bit per colour, written in bands (Pillow cannot write 16-bit RGB)."""
from __future__ import annotations

import struct
import zlib
from datetime import datetime
from pathlib import Path

import numpy as np

from . import PrintJobError


def write_tiff(path: str | Path, width: int, height: int, bands, dpi: float, icc: bytes, bits: int = 16,
               compress: bool = False, title: str = "", artist: str = "") -> int:
    """bands: arrays (rows, width, 3), all with the same number of rows except the last one. Returns the file size."""
    if width * height * 3 * bits // 8 > 4_000_000_000:
        raise PrintJobError("Das TIFF wäre größer als 4 GB. Bitte eine kleinere Auflösung oder 8 Bit wählen.")
    offsets, counts, rows = [], [], None
    with open(path, "wb") as f:
        f.write(b"II*\0\0\0\0\0")
        for a in bands:
            rows = rows or a.shape[0]
            a = np.ascontiguousarray(a.astype("<u2" if bits == 16 else np.uint8))
            if compress:                                       # predictor 2: differences compress far better
                d = a.copy()
                d[:, 1:] -= a[:, :-1]
                data = zlib.compress(d.tobytes(), 6)
            else:
                data = a.tobytes()
            offsets.append(f.tell())
            counts.append(len(data))
            f.write(data)
            if f.tell() % 2:
                f.write(b"\0")

        def text(s):
            return 2, s.encode("utf-8") + b"\0"
        res = struct.pack("<II", round(dpi * 100), 100)
        tags = {256: (4, [width]), 257: (4, [height]), 258: (3, [bits] * 3), 259: (3, [8 if compress else 1]),
                262: (3, [2]), 273: (4, offsets), 274: (3, [1]), 277: (3, [3]), 278: (4, [rows]), 279: (4, counts),
                282: (5, res), 283: (5, res), 284: (3, [1]), 296: (3, [2]), 305: text("plotart"),
                306: text(f"{datetime.now():%Y:%m:%d %H:%M:%S}"), 34675: (7, icc)}
        if title:
            tags[270] = text(title)
        if artist:
            tags[315] = text(artist)
        if compress:
            tags[317] = (3, [2])
        entries = b""
        for tag, (kind, v) in sorted(tags.items()):
            if kind in (2, 7):
                data, n = v, len(v)
            elif kind == 5:
                data, n = v, 1
            else:
                data, n = struct.pack(f"<{len(v)}{'H' if kind == 3 else 'I'}", *v), len(v)
            if len(data) > 4:
                if f.tell() % 2:
                    f.write(b"\0")
                pos = f.tell()
                f.write(data)
                data = struct.pack("<I", pos)
            entries += struct.pack("<HHI", tag, kind, n) + data.ljust(4, b"\0")
        if f.tell() % 2:
            f.write(b"\0")
        start = f.tell()
        f.write(struct.pack("<H", len(tags)) + entries + b"\0\0\0\0")
        size = f.tell()
        f.seek(4)
        f.write(struct.pack("<I", start))
    return size
