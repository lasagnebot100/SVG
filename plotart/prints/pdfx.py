"""PDF for print shops: PDF/X-4 and PDF/X-1a:2003 with output intent, or a plain RGB file for one's own printer.

Shapes stay shapes wherever the picture allows it, so lines are sharp at any resolution. Texts are always outlines, no font
can be missing. Everything is written in one pass, also large pictures do not have to fit into memory.
"""
from __future__ import annotations

import io
import re
import uuid
import zlib
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np

from ..sketch.color import Gradient
from ..sketch.core import mat_mul
from ..sketch.flatten import _scale_of
from . import PrintJobError
from .color import Profile, ToCmyk, brighten, rgb_profile
from .compose import Sheet, device_shape
from .raster import to_int

MM = 72 / 25.4
MARK_GAP, MARK_LENGTH, MARK_SPACE = 2.0, 5.0, 10.0
STANDARDS = {"x4": "PDF/X-4", "x1a": "PDF/X-1a:2003", "rgb": "PDF"}
CAPS, JOINS = {"square": 0, "round": 1, "project": 2}, {"miter": 0, "round": 1, "bevel": 2}


def _n(v: float) -> str:
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _hex(s: str) -> bytes:
    return b"<FEFF" + s.encode("utf-16-be").hex().upper().encode() + b">"


class _File:
    def __init__(self, f, version: str):
        self.f, self.offsets = f, {}
        self.count = 0
        f.write(b"%PDF-" + version.encode() + b"\n%\xe2\xe3\xcf\xd3\n")

    def new(self) -> int:
        self.count += 1
        return self.count

    def put(self, body: bytes, num: int | None = None) -> int:
        num = num or self.new()
        self.offsets[num] = self.f.tell()
        self.f.write(b"%d 0 obj\n" % num + body + b"\nendobj\n")
        return num

    def stream(self, head: str, chunks, num: int | None = None, packed: bool = True) -> int:
        num, length = num or self.new(), self.new()
        self.offsets[num] = self.f.tell()
        self.f.write(b"%d 0 obj\n<< %s%s /Length %d 0 R >>\nstream\n"
                     % (num, head.encode(), b" /Filter /FlateDecode" if packed else b"", length))
        start, z = self.f.tell(), zlib.compressobj(6)
        for c in [chunks] if isinstance(chunks, bytes) else chunks:
            self.f.write(z.compress(c) if packed else c)
        if packed:
            self.f.write(z.flush())
        size = self.f.tell() - start
        self.f.write(b"\nendstream\nendobj\n")
        self.put(b"%d" % size, length)
        return num

    def finish(self, root: int, info: int, ident: str):
        start = self.f.tell()
        self.f.write(b"xref\n0 %d\n0000000000 65535 f \n" % (self.count + 1))
        for i in range(1, self.count + 1):
            self.f.write(b"%010d 00000 n \n" % self.offsets[i])
        self.f.write((f"trailer\n<< /Size {self.count + 1} /Root {root} 0 R /Info {info} 0 R /ID [<{ident}> <{ident}>] >>\n"
                      f"startxref\n{start}\n%%EOF\n").encode())


class _Ink:
    """Colours in the colour space of the file."""

    def __init__(self, to_cmyk: ToCmyk | None):
        self.to_cmyk, self.cache = to_cmyk, {}
        self.n = 4 if to_cmyk else 3

    def values(self, rgb: np.ndarray) -> np.ndarray:
        """uint8 (…, 3) → 0–1 in the space of the file."""
        a = rgb.reshape(1, -1, 3)
        return ((self.to_cmyk(a) if self.to_cmyk else a) / 255).reshape(*rgb.shape[:-1], self.n)

    def op(self, c, stroke: bool, brightness: float = 0, fine: bool = False) -> str:
        """Operator that sets this colour. fine: thin lines and text, neutral dark colours use black ink only."""
        v = [max(0.0, min(255.0, x)) for x in (c.r, c.g, c.b)]
        key = (*v, brightness, fine)
        if key not in self.cache:
            rgb = to_int(brighten(np.array(v, np.float32) / 255, brightness))
            if self.to_cmyk and fine and rgb.max() <= 60 and int(rgb.max()) - int(rgb.min()) <= 6:
                out = [0, 0, 0, 1 if rgb.max() <= 24 else 1 - float(rgb.mean()) / 255 * 0.8]
            else:
                out = self.values(rgb)
            self.cache[key] = " ".join(_n(float(x)) for x in out)
        if self.to_cmyk:
            return f"{self.cache[key]} {'K' if stroke else 'k'}"
        return f"/Farbe {'CS' if stroke else 'cs'} {self.cache[key]} {'SC' if stroke else 'sc'}"


def _path(subs) -> str:
    out = []
    for pts, closed in subs:
        if len(pts) == 1:
            pts = [pts[0], pts[0]]
        out.append(f"{_n(pts[0][0])} {_n(pts[0][1])} m " + " ".join(f"{_n(x)} {_n(y)} l" for x, y in pts[1:]) + (" h" if closed else ""))
    return "\n".join(out)


class _Drawing:
    """Content stream and resources for the vector version."""

    def __init__(self, out: _File, ink: _Ink, space: str):
        self.out, self.ink, self.space = out, ink, space
        self.ops: list[str] = []
        self.alphas: dict[str, str] = {}
        self.shadings: list[int] = []
        self.pictures: dict = {}

    def alpha(self, fill: float, stroke: float) -> str:
        key = f"/ca {_n(fill)} /CA {_n(stroke)}"
        return self.alphas.setdefault(key, f"T{len(self.alphas)}")

    def gradient(self, g: Gradient, brightness: float) -> str:
        t = np.linspace(0, 1, 256)
        offs = [o for o, _ in g.stops]
        rgb = np.stack([np.interp(t, offs, [getattr(c, ch) / 255 for _, c in g.stops]) for ch in "rgb"], -1).astype(np.float32)
        table = np.round(self.ink.values(to_int(brighten(rgb, brightness))) * 255).astype(np.uint8)
        n = self.ink.n
        fn = self.out.stream(f"/FunctionType 0 /Domain [0 1] /Range [{'0 1 ' * n}] /Size [256] /BitsPerSample 8", table.tobytes())
        if g.kind == "linear":
            kind, coords = 2, g.coords
        else:
            cx, cy, r = g.coords
            kind, coords = 3, (cx, cy, 0, cx, cy, max(r, 1e-6))
        self.shadings.append(self.out.put(f"<< /ShadingType {kind} /ColorSpace {self.space} /Coords [{' '.join(f'{v:.6g}' for v in coords)}] "
                                          f"/Function {fn} 0 R /Extend [true true] >>".encode()))
        return f"V{len(self.shadings) - 1}"

    def picture(self, png: bytes, brightness: float) -> str:
        from PIL import Image
        key = id(png), brightness
        if key not in self.pictures:
            pic = Image.open(io.BytesIO(png)).convert("RGBA")
            a = np.asarray(pic)
            rgb = to_int(brighten(a[..., :3].astype(np.float32) / 255, brightness)) if brightness else a[..., :3]
            mask = ""
            if (a[..., 3] < 255).any():
                num = self.out.stream(f"/Type /XObject /Subtype /Image /Width {pic.width} /Height {pic.height} /ColorSpace /DeviceGray "
                                      "/BitsPerComponent 8 /Interpolate false", a[..., 3].tobytes())
                mask = f" /SMask {num} 0 R"
            data = (self.ink.to_cmyk(rgb[y:y + 256]).tobytes() if self.ink.to_cmyk else rgb[y:y + 256].tobytes()
                    for y in range(0, pic.height, 256))
            num = self.out.stream(f"/Type /XObject /Subtype /Image /Width {pic.width} /Height {pic.height} /ColorSpace {self.space} "
                                  f"/BitsPerComponent 8 /Interpolate false{mask}", data)
            self.pictures[key] = (f"P{len(self.pictures)}", num, png)
        return self.pictures[key][0]

    def draw(self, items, m, canvas, clip, brightness, caption=False):
        x, y, w, h = clip
        self.ops.append(f"q {_n(x)} {_n(y)} {_n(w)} {_n(h)} re W n")
        for it in items:
            st = it.style
            if it.kind == "background":
                paint = it.data.get("paint", st.fill)
                if isinstance(paint, Gradient):
                    self.ops.append(f"q {' '.join(f'{v:.6g}' for v in m)} cm /{self.gradient(paint, brightness)} sh Q")
                elif paint is not None and paint.a > 0:
                    gs = f"/{self.alpha(paint.a, 1)} gs " if paint.a < 0.999 else ""
                    self.ops.append(f"q {gs}{self.ink.op(paint, False, brightness)} {_n(x)} {_n(y)} {_n(w)} {_n(h)} re f Q")
                continue
            if it.kind == "image":
                d = it.data
                mm = mat_mul(mat_mul(m, it.matrix or (1, 0, 0, 1, 0, 0)), (d["w"], 0, 0, -d["h"], d["x"], d["y"] + d["h"]))
                self.ops.append(f"q {' '.join(f'{v:.6g}' for v in mm)} cm /{self.picture(d['png'], brightness)} Do Q")
                continue
            subs, mm = device_shape(it, m, canvas)
            subs = [(p, c) for p, c in subs if p]
            if not subs:
                continue
            fill = st.fill if any(len(p) >= 3 for p, _ in subs) else None
            width = st.weight * _scale_of(mm) if st.stroke is not None else 0
            stroke = st.stroke if width > 0 else None
            if isinstance(fill, Gradient):
                self.ops.append(f"q {_path([s for s in subs if len(s[0]) >= 3])} {'W*' if it.data.get('evenodd') else 'W'} n "
                                f"{' '.join(f'{v:.6g}' for v in mm)} cm /{self.gradient(fill, brightness)} sh Q")
                fill = None
            fill = fill if fill is not None and fill.a > 0 else None
            stroke = stroke if stroke is not None and stroke.a > 0 else None
            if fill is None and stroke is None:
                continue
            ops = ["q"]
            fa, sa = fill.a if fill else 1, stroke.a if stroke else 1
            if fa < 0.999 or sa < 0.999:
                ops.append(f"/{self.alpha(min(1, fa), min(1, sa))} gs")
            if fill:
                ops.append(self.ink.op(fill, False, brightness, fine=caption or bool(it.data.get("text"))))
            if stroke:
                ops.append(self.ink.op(stroke, True, brightness, fine=width < 3))
                ops.append(f"{_n(width)} w {CAPS.get(st.cap, 1)} J {JOINS.get(st.join, 1)} j 4 M")
            even = "*" if it.data.get("evenodd") else ""
            both = f"B{even}" if fill and stroke else f"f{even}" if fill else "S"
            self.ops.append(" ".join(ops) + "\n" + _path(subs) + f"\n{both} Q")
        self.ops.append("Q")


def _marks(w: float, h: float, off: float, bleed: float) -> str:
    """Cut marks in all inks. w, h: trimmed size, off: its position on the page."""
    gap, ln = bleed + MARK_GAP * MM, MARK_LENGTH * MM
    out = ["q /Passer CS 1 SCN 0.25 w 0 J"]
    for x, sx in ((off, -1), (off + w, 1)):
        for y, sy in ((off, -1), (off + h, 1)):
            out.append(f"{_n(x + sx * gap)} {_n(y)} m {_n(x + sx * (gap + ln))} {_n(y)} l S")
            out.append(f"{_n(x)} {_n(y + sy * gap)} m {_n(x)} {_n(y + sy * (gap + ln))} l S")
    return "\n".join([*out, "Q"])


def _xmp(title: str, artist: str, stamp: str, ident: str, standard: str) -> bytes:
    pdfx = f"<pdfxid:GTS_PDFXVersion>{standard}</pdfxid:GTS_PDFXVersion>" if standard == "PDF/X-4" else ""
    who = f"<dc:creator><rdf:Seq><rdf:li>{escape(artist)}</rdf:li></rdf:Seq></dc:creator>" if artist else ""
    return ('<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>\n<x:xmpmeta xmlns:x="adobe:ns:meta/">'
            '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description rdf:about="" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:xmp="http://ns.adobe.com/xap/1.0/" xmlns:pdf="http://ns.adobe.com/pdf/1.3/" '
            'xmlns:xmpMM="http://ns.adobe.com/xap/1.0/mm/" xmlns:pdfxid="http://www.npes.org/pdfx/ns/id/">'
            f'<dc:format>application/pdf</dc:format><dc:title><rdf:Alt><rdf:li xml:lang="x-default">{escape(title)}</rdf:li></rdf:Alt></dc:title>{who}'
            f'<xmp:CreateDate>{stamp}</xmp:CreateDate><xmp:ModifyDate>{stamp}</xmp:ModifyDate><xmp:MetadataDate>{stamp}</xmp:MetadataDate>'
            f'<xmp:CreatorTool>plotart</xmp:CreatorTool><pdf:Producer>plotart</pdf:Producer><pdf:Trapped>False</pdf:Trapped>'
            f'<xmpMM:DocumentID>uuid:{ident}</xmpMM:DocumentID><xmpMM:VersionID>1</xmpMM:VersionID>'
            f'<xmpMM:RenditionClass>default</xmpMM:RenditionClass>{pdfx}</rdf:Description></rdf:RDF></x:xmpmeta>\n'
            + (" " * 99 + "\n") * 20 + '<?xpacket end="w"?>').encode("utf-8")


def write_pdf(path: str | Path, sheet: Sheet, standard: str = "x4", profile: Profile | None = None, dpi: float = 300,
              intent: str = "relativ", ink_limit: float = 300, marks: bool = False, vector: bool = True, title: str = "",
              artist: str = "", progress=None) -> dict:
    if standard not in STANDARDS:
        raise PrintJobError(f"Unbekannte PDF-Art „{standard}“. Möglich: {', '.join(STANDARDS)}")
    cmyk = standard != "rgb"
    if cmyk and (profile is None or profile.space != "CMYK"):
        raise PrintJobError("Für ein Druckerei-PDF braucht es ein CMYK-Profil, zum Beispiel FOGRA39 oder PSO Coated v3")
    reason = sheet.why_not_vector(transparency=standard != "x1a") if vector else "so gewünscht"
    lay = sheet.lay
    margin = MARK_SPACE * MM if marks else 0.0
    bleed = lay.bleed * MM
    tw, th = lay.page_w * MM, lay.page_h * MM
    page_w, page_h = tw + 2 * (bleed + margin), th + 2 * (bleed + margin)
    now = datetime.now(timezone.utc)
    ident = uuid.uuid4()
    title = re.sub(r"[\x00-\x1f]", " ", title).strip() or "plotart"
    artist = re.sub(r"[\x00-\x1f]", " ", artist).strip()
    ink = _Ink(ToCmyk(profile, intent, ink_limit) if cmyk else None)
    with open(path, "wb") as f:
        out = _File(f, "1.4" if standard == "x1a" else "1.6")
        icc = out.stream(f"/N {4 if cmyk else 3}", profile.data if cmyk else rgb_profile("srgb"))
        space = "/DeviceCMYK" if cmyk else f"[/ICCBased {icc} 0 R]"
        d = _Drawing(out, ink, space)
        flip = (MM, 0, 0, -MM, margin, page_h - margin)
        W = H = None
        if reason is None:
            for i, (items, m, clip, bright) in enumerate(sheet.shapes()):
                x, y, w, h = clip
                d.draw(items, mat_mul(flip, m), sheet.canvas, (margin + x * MM, page_h - margin - (y + h) * MM, w * MM, h * MM),
                       bright, caption=i > 0)
        else:
            W, H = sheet.pixels(dpi)
            rng = np.random.default_rng(1)

            def rows():
                for y, a in sheet.bands(dpi, art_only=True):
                    if progress:
                        progress(y, H)
                    rgb = to_int(a, 8, rng)
                    yield (ink.to_cmyk(rgb) if cmyk else rgb).tobytes()
            num = out.stream(f"/Type /XObject /Subtype /Image /Width {W} /Height {H} /ColorSpace {space} /BitsPerComponent 8 "
                             "/Interpolate false", rows())
            d.pictures["bild"] = ("Bild", num, None)
            d.ops.append(f"q {_n(page_w - 2 * margin)} 0 0 {_n(page_h - 2 * margin)} {_n(margin)} {_n(margin)} cm /Bild Do Q")
            for items, m, (x, y, w, h), bright in list(sheet.shapes())[1:]:
                d.draw(items, mat_mul(flip, m), sheet.total, (margin + x * MM, page_h - margin - (y + h) * MM, w * MM, h * MM), bright, True)
        spaces = "" if cmyk else f"/Farbe {space} "
        if marks:
            n = ink.n
            full, none = ("1 " * 4, "0 " * 4) if cmyk else ("0 " * 3, "1 " * 3)
            spaces += (f"/Passer [/Separation /All {space} << /FunctionType 2 /Domain [0 1] /Range [{'0 1 ' * n}] /C0 [{none}] "
                       f"/C1 [{full}] /N 1 >>]")
            d.ops.append(_marks(tw, th, margin + bleed, bleed))
        content = out.stream("", "\n".join(d.ops).encode())
        res = [f"/ColorSpace << {spaces} >>"] if spaces else []
        if d.pictures:
            res.append("/XObject << " + " ".join(f"/{n} {num} 0 R" for n, num, _ in d.pictures.values()) + " >>")
        if d.shadings:
            res.append("/Shading << " + " ".join(f"/V{i} {num} 0 R" for i, num in enumerate(d.shadings)) + " >>")
        if d.alphas:
            res.append("/ExtGState << " + " ".join(f"/{n} << /Type /ExtGState {k} >>" for k, n in d.alphas.items()) + " >>")
        pages, page = out.new(), out.new()

        def box(o):
            return f"[{_n(o)} {_n(o)} {_n(page_w - o)} {_n(page_h - o)}]"
        group = "" if standard == "x1a" else f" /Group << /S /Transparency /CS {space} /I true >>"
        out.put(f"<< /Type /Page /Parent {pages} 0 R /MediaBox {box(0)} /BleedBox {box(margin)} /TrimBox {box(margin + bleed)} "
                f"/Resources << {' '.join(res)} >> /Contents {content} 0 R{group} >>".encode(), page)
        out.put(f"<< /Type /Pages /Kids [{page} 0 R] /Count 1 >>".encode(), pages)
        stamp = f"{now:%Y-%m-%dT%H:%M:%S}+00:00"
        extra = ""
        if standard != "x1a":
            extra = f" /Metadata {out.stream('/Type /Metadata /Subtype /XML', _xmp(title, artist, stamp, str(ident), STANDARDS[standard]), packed=False)} 0 R"
        if cmyk:
            cond = profile.condition or "Custom"
            registry = b" /RegistryName (http://www.color.org)" if profile.condition else b""
            num = out.put(b"<< /Type /OutputIntent /S /GTS_PDFX /OutputConditionIdentifier (" + cond.encode() + b")" + registry +
                          b" /Info " + _hex(profile.title) + f" /DestOutputProfile {icc} 0 R >>".encode())
            extra += f" /OutputIntents [{num} 0 R]"
        root = out.put(f"<< /Type /Catalog /Pages {pages} 0 R{extra} >>".encode())
        date = f"(D:{now:%Y%m%d%H%M%S}+00'00')"
        info = out.put(b"<< /Title " + _hex(title) + (b" /Author " + _hex(artist) if artist else b"") +
                       f" /Creator (plotart) /Producer (plotart) /CreationDate {date} /ModDate {date} /Trapped /False".encode() +
                       (f" /GTS_PDFXVersion ({STANDARDS[standard]})".encode() if cmyk else b"") + b" >>")
        out.finish(root, info, ident.hex)
        size = f.tell()
    return {"path": str(path), "bytes": size, "vector": reason is None, "reason": reason, "standard": STANDARDS[standard],
            "width": W or 0, "height": H or 0}
