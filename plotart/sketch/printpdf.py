"""Druck-PDF für die Druckerei: ein Blatt mit Beschnitt, Schnittmarken und den passenden PDF-Rahmen.

Das Bild liegt gerastert (Standard 300 dpi) in sRGB im PDF. TrimBox = Endformat, BleedBox = Endformat mit Beschnitt.
Umgewandelt in CMYK wird nicht: Das macht die Druckerei mit ihrem eigenen Farbprofil besser.
"""
from __future__ import annotations

import io
import zlib
from datetime import datetime
from pathlib import Path

from .core import Sketch
from .tiles import TileError, print_size

EDGES = {"zoom": "Motiv leicht vergrößern", "mirror": "Rand spiegeln"}
MARK_GAP, MARK_LENGTH, MARK_SPACE = 2.0, 5.0, 10.0      # mm: Abstand zum Beschnitt, Länge, Platz rundherum
MAX_PIXELS = 220_000_000
MM = 72 / 25.4


class PrintError(ValueError):
    pass


def _render(sk: Sketch, w: int, h: int, px_per_unit: float):
    from PIL import Image

    from .export import render_png
    Image.MAX_IMAGE_PIXELS = max(Image.MAX_IMAGE_PIXELS or 0, MAX_PIXELS + 1)
    art = Image.open(io.BytesIO(render_png(sk, scale=px_per_unit))).convert("RGBA")
    page = Image.new("RGB", art.size, "white")
    page.paste(art, (0, 0), art)
    return page if page.size == (w, h) else page.resize((w, h), Image.Resampling.LANCZOS)


def with_bleed(sk: Sketch, width_mm: float, height_mm: float, bleed: float, dpi: int, edge: str):
    """The picture including the bleed on all four sides."""
    from PIL import Image
    px = dpi / 25.4
    w, h, b = round(width_mm * px), round(height_mm * px), round(bleed * px)
    if (w + 2 * b) * (h + 2 * b) > MAX_PIXELS:
        raise PrintError(f"Das Bild hätte {(w + 2 * b) * (h + 2 * b) / 1e6:.0f} Millionen Pixel. "
                         f"Bitte eine kleinere Auflösung wählen, für große Plakate reichen 150 dpi.")
    if not b:
        return _render(sk, w, h, w / sk.width)
    if edge == "zoom":
        k = max((w + 2 * b) / w, (h + 2 * b) / h)
        big = _render(sk, round(w * k), round(h * k), w * k / sk.width)
        x, y = (big.width - w - 2 * b) // 2, (big.height - h - 2 * b) // 2
        return big.crop((x, y, x + w + 2 * b, y + h + 2 * b))
    if b > min(w, h):
        raise PrintError("Der Beschnitt ist größer als das Bild")
    art = _render(sk, w, h, w / sk.width)
    page = Image.new("RGB", (w + 2 * b, h + 2 * b))
    page.paste(art, (b, b))
    lr, tb = Image.Transpose.FLIP_LEFT_RIGHT, Image.Transpose.FLIP_TOP_BOTTOM
    page.paste(page.crop((b, 0, 2 * b, page.height)).transpose(lr), (0, 0))
    page.paste(page.crop((w, 0, w + b, page.height)).transpose(lr), (w + b, 0))
    page.paste(page.crop((0, b, page.width, 2 * b)).transpose(tb), (0, 0))
    page.paste(page.crop((0, h, page.width, h + b)).transpose(tb), (0, h + b))
    return page


def _srgb_profile() -> bytes | None:
    try:
        from PIL import ImageCms
        return ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    except Exception:                       # noqa: BLE001 – Pillow ohne littlecms
        return None


def _text(s: str) -> bytes:
    raw = s.replace("„", '"').replace("“", '"').replace("–", "-").encode("cp1252", "replace")
    return raw.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def _utf16(s: str) -> bytes:
    return b"<FEFF" + s.encode("utf-16-be").hex().upper().encode() + b">"


def build_pdf(image, width_mm: float, height_mm: float, bleed: float, marks: bool, title: str = "") -> bytes:
    margin = bleed + (MARK_SPACE if marks else 0)
    page_w, page_h = (width_mm + 2 * margin) * MM, (height_mm + 2 * margin) * MM
    b = bleed * MM
    x0, y0 = margin * MM, margin * MM
    x1, y1 = x0 + width_mm * MM, y0 + height_mm * MM
    draw = [f"q {x1 - x0 + 2 * b:.3f} 0 0 {y1 - y0 + 2 * b:.3f} {x0 - b:.3f} {y0 - b:.3f} cm /Bild Do Q".encode()]
    if marks:
        gap, ln = b + MARK_GAP * MM, MARK_LENGTH * MM
        draw.append(b"0.25 w 0 0 0 1 K")
        for x, sx in ((x0, -1), (x1, 1)):
            for y, sy in ((y0, -1), (y1, 1)):
                draw.append(f"{x + sx * gap:.3f} {y:.3f} m {x + sx * (gap + ln):.3f} {y:.3f} l S".encode())
                draw.append(f"{x:.3f} {y + sy * gap:.3f} m {x:.3f} {y + sy * (gap + ln):.3f} l S".encode())
        label = f"{title[:60] + ' · ' if title else ''}{width_mm:g} × {height_mm:g} mm · Beschnitt {bleed:g} mm"
        draw.append(b"BT 0 0 0 1 k /F1 6 Tf " + f"{x0 + 6:.3f} {y0 - b - 6.5 * MM:.3f} Td (".encode() + _text(label) + b") Tj ET")
    content = b"\n".join(draw)

    def stream(head: str, data: bytes) -> bytes:
        packed = zlib.compress(data, 6)
        return f"<< {head} /Filter /FlateDecode /Length {len(packed)} >>\nstream\n".encode() + packed + b"\nendstream"
    icc = _srgb_profile()
    box = "[{:.3f} {:.3f} {:.3f} {:.3f}]".format
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (f"<< /Type /Page /Parent 2 0 R /MediaBox {box(0, 0, page_w, page_h)} /CropBox {box(0, 0, page_w, page_h)} "
         f"/BleedBox {box(x0 - b, y0 - b, x1 + b, y1 + b)} /TrimBox {box(x0, y0, x1, y1)} "
         f"/Resources << /XObject << /Bild 5 0 R >> /Font << /F1 6 0 R >> >> /Contents 4 0 R >>").encode(),
        stream("", content),
        stream(f"/Type /XObject /Subtype /Image /Width {image.width} /Height {image.height} /BitsPerComponent 8 "
               f"/ColorSpace {'[/ICCBased 8 0 R]' if icc else '/DeviceRGB'}", image.tobytes()),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        b"<< /Producer (plotart) /Title " + _utf16(title or "plotart") + f" /CreationDate (D:{datetime.now():%Y%m%d%H%M%S}) >>".encode(),
    ]
    if icc:
        objects.append(stream("/N 3", icc))
    out, offsets = bytearray(b"%PDF-1.6\n%\xe2\xe3\xcf\xd3\n"), []
    for i, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    start = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R /Info 7 0 R >>\nstartxref\n{start}\n%%EOF\n".encode()
    return bytes(out)


def export_print_pdf(sk: Sketch, path: str | Path, print_width: float | None = None, bleed: float = 3.0,
                     marks: bool = True, dpi: int = 300, edge: str = "zoom", title: str = "") -> dict:
    """Write the PDF. print_width in mm (needed for sketches in pixels), bleed in mm per side."""
    try:
        import PIL  # noqa: F401
    except ImportError:
        raise PrintError("Das Druck-PDF braucht Pillow: pip install Pillow") from None
    if edge not in EDGES:
        raise PrintError(f"Unbekannter Rand {edge!r}. Möglich: {', '.join(EDGES)}")
    if not 0 <= bleed <= 30:
        raise PrintError("Der Beschnitt muss zwischen 0 und 30 mm liegen")
    if not 36 <= dpi <= 1200:
        raise PrintError("Die Auflösung muss zwischen 36 und 1200 dpi liegen")
    try:
        w, h = print_size(sk, print_width)
    except TileError as exc:
        raise PrintError(str(exc)) from None
    if not (5 <= w <= 5000 and 5 <= h <= 5000):          # PDF endet bei 200 Zoll (5080 mm)
        raise PrintError("Das Endformat muss zwischen 5 mm und 5 m liegen")
    image = with_bleed(sk, w, h, bleed, dpi, edge)
    data = build_pdf(image, round(w, 2), round(h, 2), bleed, marks, title)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return {"path": str(path), "bytes": len(data), "width": image.width, "height": image.height,
            "size_mm": (round(w, 1), round(h, 1)), "bleed": bleed, "dpi": dpi}
