"""One frame of a running sketch as picture, lines and 3D bodies – for cables, TouchDesigner & co.

Runs in the sketch process (called by bridge.anim_live). Lines and bodies share one coordinate
system, the usual one in both programs: origin in the middle of the canvas, x to the right, y up,
z towards the viewer. The longer side of the canvas goes from −1 to 1.
"""
from __future__ import annotations

import io

from ..sketch.color import Gradient
from ..sketch.export3d import _face_normal, _to_world
from ..sketch.core import IDENTITY
from ..sketch.flatten import _scale_of, flatten

FORMATS = ("png", "jpeg", "webp")
MAX_WIDTH = 4096
MAX_POINTS = 200_000
MAX_TRIANGLES = 60_000


def _paint(p):
    if isinstance(p, Gradient):
        p = p.average()
    return p


def _rgba(c) -> list[float]:
    r, g, b, a = c.rgba
    return [round(r / 255, 4), round(g / 255, 4), round(b / 255, 4), round(a / 255, 4)]


def frame_lines(items, width: float, height: float) -> dict:
    """{"points": [x, y, z, …], "counts": [points per line], "colors": [r, g, b, a per line], "widths": […]}.

    Shapes without a stroke give their outline in the fill colour. Closed lines repeat the first point.
    """
    k = 2 / max(width, height)
    points, counts, colors, widths, background, cut = [], [], [], [], None, False
    for it in items:
        if it.kind == "background":
            c = _paint(it.style.fill)
            background = _rgba(c) if c is not None else background
            continue
        stroke, fill = _paint(it.style.stroke), _paint(it.style.fill)
        color = stroke if stroke is not None else fill
        if color is None or it.kind in ("image", "text"):
            continue
        rgba = _rgba(color)
        for pts, closed in flatten(it, width, height, tol=0.5):
            if closed and len(pts) > 2:
                pts = [*pts, pts[0]]
            if len(pts) < 2:
                continue
            if len(points) // 3 + len(pts) > MAX_POINTS:
                cut = True
                break
            for x, y in pts:
                points += (round((x - width / 2) * k, 5), round((height / 2 - y) * k, 5), 0.0)
            counts.append(len(pts))
            colors += rgba
            widths.append(round((it.style.weight * _scale_of(it.matrix or IDENTITY) if stroke is not None else 1.0) * k, 5))
    return {"points": points, "counts": counts, "colors": colors, "widths": widths,
            "background": background, "cut": cut}


def frame_mesh(meshes, width: float, height: float) -> dict:
    """All 3D bodies as one list of triangles: {"vertices": 9 numbers per triangle, "normals", "colors": 4 per vertex}."""
    vertices, normals, colors, cut = [], [], [], False
    for m in _to_world(meshes, width, height, 2 / max(width, height)):
        if m.get("line"):
            continue
        rgba = [round(c / 255, 4) for c in m.get("color", (200, 200, 200, 255))]
        for face in m["faces"]:
            pts = [m["verts"][i] for i in face]
            if len(pts) < 3:
                continue
            if len(vertices) // 9 + len(pts) - 2 > MAX_TRIANGLES:
                cut = True
                break
            n = [round(v, 4) for v in _face_normal(pts)]
            for i in range(1, len(pts) - 1):
                for p in (pts[0], pts[i], pts[i + 1]):
                    vertices += (round(p[0], 5), round(p[1], 5), round(p[2], 5))
                    normals += n
                    colors += rgba
    return {"vertices": vertices, "normals": normals, "colors": colors, "cut": cut}


class Streamer:
    """Keeps one canvas per size, so frames without background() accumulate as in the Studio."""

    def __init__(self):
        self.canvases: dict = {}
        self.sk = None

    def frame(self, sk, frame, wants: dict) -> dict:
        """wants: {"images": [[format, width], …], "lines": bool, "mesh": bool}
        → {"images": {"png:1280": bytes}, "lines": …, "mesh": …}"""
        out: dict = {"images": {}}
        if self.sk is not sk:
            self.canvases, self.sk = {}, sk
        sizes = {int(w): None for _fmt, w in wants.get("images") or []}
        self.canvases = {w: c for w, c in self.canvases.items() if w in sizes}
        for w in sizes:
            canvas = self.canvases.get(w)
            if canvas is None:
                from ..sketch.export import PillowCanvas
                canvas = self.canvases[w] = PillowCanvas(sk.width, sk.height, w / sk.width)
            if frame.clears or frame.index == 0:
                canvas.clear()
            canvas.draw(frame.items)
            sizes[w] = canvas.image()
        for fmt, w in wants.get("images") or []:
            out["images"][f"{fmt}:{int(w)}"] = encode_image(sizes[int(w)], fmt)
        if wants.get("lines"):
            out["lines"] = frame_lines(frame.items, sk.width, sk.height)
        if wants.get("mesh"):
            out["mesh"] = frame_mesh(frame.meshes, sk.width, sk.height)
        return out


def encode_image(img, fmt: str) -> bytes:
    buf = io.BytesIO()
    if fmt == "jpeg":
        from PIL import Image
        paper = Image.new("RGB", img.size, (255, 255, 255))
        paper.paste(img, mask=img.getchannel("A"))
        paper.save(buf, "JPEG", quality=90)
    elif fmt == "webp":
        img.save(buf, "WEBP", quality=90, method=0)
    else:
        img.save(buf, "PNG", compress_level=1)
    return buf.getvalue()


STREAMER = Streamer()


# --------------------------------------------------------------------- pictures coming in
# name → (version, bytes); filled by bridge.dispatch, read by live_image() in sketches
LIVE_IMAGES: dict = {}
_DECODED: dict = {}


def picture_type(data: bytes) -> str | None:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def live_image(name: str = "", fallback: str | None = "beispiel:kugeln"):
    """Newest picture of a connected program as Img, or the fallback (None: nothing) while none has arrived."""
    from ..sketch.data import DataError
    from ..sketch.raster import Img, _pil, load_image
    if not name and LIVE_IMAGES:
        name = max(LIVE_IMAGES, key=lambda k: LIVE_IMAGES[k][0])
    entry = LIVE_IMAGES.get(name)
    if entry is None and fallback is None:
        return None
    if entry is None:
        key, make = ("fallback", fallback), lambda: load_image(fallback)
    else:
        version, data = entry
        key = (name, version)

        def make():
            pic = _pil().open(io.BytesIO(data), formats=["PNG", "JPEG", "WEBP"])
            if pic.width * pic.height > MAX_WIDTH * MAX_WIDTH:
                raise DataError(f"Das Live-Bild ist mit {pic.width} × {pic.height} Pixeln zu groß.")
            return Img(pic)
    if _DECODED.get("key") != key:
        _DECODED.update(key=key, img=make())
    return _DECODED["img"].copy()
