"""Put artworks on websites: iframe snippet, React component and a React Three Fiber starter project.

    python -m plotart sketch 44 --embed      → output/44_muster_truchet_1_einbetten/
    python -m plotart react 25               → output/react-25_3d_saeulenstadt/ (npm install, npm run dev)

The artwork itself is the stand-alone page of plotart/viewer.py, opened with "?embed=1".
"""
from __future__ import annotations

import base64
import html
import io
import json
import re
import time
import zipfile
from pathlib import Path

from ..viewer import build_viewer, sketch_doc

HERE = Path(__file__).resolve().parent
PAGE = "werk.html"
MODEL = "modell.glb"
POSTER_PX = 1200
SANDBOX = "allow-scripts"                # the artwork cannot reach cookies or content of the surrounding page


class EmbedError(Exception):
    """The sketch cannot be exported (error in the sketch, folder already used)."""


# ---------------------------------------------------------------------------- picture shown while Python is loading
def poster(source: str, seed: int = 1, params: dict | None = None, frames: int = 60,
           budget_s: float = 4.0) -> tuple[str, bytes] | None:
    """(file extension, bytes) – WebP with Pillow; without it an SVG for still pictures of moderate size, else None."""
    from ..sketch.animation import Animation
    anim = Animation(source, params, seed)
    if anim.error:
        raise EmbedError(_where(anim.error))
    try:
        from ..sketch.export import make_canvas
        canvas = make_canvas(anim.sk, POSTER_PX / max(anim.sk.width, anim.sk.height), "pillow")
    except ImportError:
        fr = anim.next_frame()
        svg = anim.frame_svg(fr).encode("utf-8") if fr and not fr.error and not anim.animated else b""
        return ("svg", svg) if 0 < len(svg) < 600_000 else None
    t0 = time.perf_counter()
    for _ in range(max(1, min(frames, anim.total)) if anim.animated else 1):      # animations: let something build up first
        fr = anim.next_frame()
        if fr is None:
            break
        if fr.error:
            raise EmbedError(_where(fr.error))
        if fr.clears:
            canvas.clear()
        canvas.draw(fr.items)
        if time.perf_counter() - t0 > budget_s:
            break
    out = io.BytesIO()
    canvas.image().save(out, "WEBP", quality=86, method=5)
    return "webp", out.getvalue()


def _where(err: dict) -> str:
    return (f"Zeile {err['line']}: " if err.get("line") else "") + str(err.get("message", err))


# ---------------------------------------------------------------------------- snippets
def ratio(width: float, height: float) -> str:
    return f"{width:g} / {height:g}"


def iframe_snippet(title: str, width: float, height: float, url: str = PAGE, click: bool = False) -> str:
    """HTML to copy into any website. `click`: Python is loaded only after a click on the artwork."""
    src = url + ("&" if "?" in url else "?") + "embed=1&controls=1" + ("&start=click" if click else "")
    return (f'<iframe src="{html.escape(src)}" title="{html.escape(title)}"\n'
            f'        style="width: 100%; aspect-ratio: {ratio(width, height)}; border: 0"\n'
            f'        loading="lazy" sandbox="{SANDBOX}"></iframe>')


def react_snippet(title: str, width: float, height: float, seed: int = 1, url: str = "/" + PAGE) -> str:
    """JSX for the component in PlotartWerk.jsx."""
    return ('import PlotartWerk from "./PlotartWerk.jsx";\n\n'
            f'<PlotartWerk src={{{json.dumps(url, ensure_ascii=False)}}} title={{{json.dumps(title, ensure_ascii=False)}}}\n'
            f'             ratio="{ratio(width, height)}" seed={{{int(seed)}}} controls />')


# ---------------------------------------------------------------------------- packages: {relative path: bytes}
def _artwork(source: str, seed: int, params: dict | None, title: str | None):
    """Run the sketch once → (sketch, title, page, poster)."""
    from ..sketch import execute
    sk, _log, err, _ms = execute(source, params, seed)
    if err:
        raise EmbedError(_where(err))
    title = title or sketch_doc(source)[0]
    pic = poster(source, seed, params)
    mime = {"webp": "image/webp", "svg": "image/svg+xml"}
    data_url = f"data:{mime[pic[0]]};base64,{base64.b64encode(pic[1]).decode()}" if pic else None
    return sk, title, build_viewer(source, seed, params, title=title, poster=data_url), pic


def _glb(sk) -> bytes | None:
    if not sk.meshes3d:
        return None
    from ..sketch.export3d import to_glb
    return to_glb(sk.meshes3d, sk.width, sk.height)


def _template(folder: str) -> dict[str, bytes]:
    root = HERE / folder
    # all templates are text; git may check them out with CRLF on Windows
    return {p.relative_to(root).as_posix(): p.read_bytes().replace(b"\r\n", b"\n") for p in sorted(root.rglob("*"))
            if p.is_file() and "node_modules" not in p.parts}


def build_embed(source: str, seed: int = 1, params: dict | None = None, title: str | None = None,
                url: str | None = None) -> dict[str, bytes]:
    """Everything to embed one artwork: page, preview picture, copy page, React component, 3D model (if there is one)."""
    sk, title, page, pic = _artwork(source, seed, params, title)
    files = {PAGE: page.encode("utf-8")}
    if pic:
        files[f"vorschau.{pic[0]}"] = pic[1]
    glb = _glb(sk)
    if glb:
        files[MODEL] = glb
    component = _template("component")
    copy_page = component.pop("einbetten.html").decode("utf-8")
    size = (sk.width, sk.height)
    data = {"page": PAGE, "url": url or "", "iframe": iframe_snippet(title, *size, url="%URL%"),
            "click": iframe_snippet(title, *size, url="%URL%", click=True),
            "react": react_snippet(title, *size, seed=seed, url="%URL%")}
    for key, val in {"%%TITLE%%": html.escape(title), "%%RATIO%%": ratio(*size),
                     "%%DATA%%": json.dumps(data, ensure_ascii=False).replace("</", "<\\/")}.items():
        copy_page = copy_page.replace(key, val)
    files["einbetten.html"] = copy_page.encode("utf-8")
    files.update(component)
    return files


def build_react_project(source: str, seed: int = 1, params: dict | None = None,
                        title: str | None = None) -> dict[str, bytes]:
    """A complete Vite project: the artwork as <PlotartWerk> and a React Three Fiber scene (with the .glb of 3D sketches)."""
    sk, title, page, _pic = _artwork(source, seed, params, title)
    files = _template("react")
    files[".gitignore"] = files.pop("gitignore")
    component = _template("component")
    for name in ("PlotartWerk.jsx", "PlotartWerk.d.ts"):
        files[f"src/{name}"] = component[name]
    files[f"public/{PAGE}"] = page.encode("utf-8")
    glb = _glb(sk)
    if glb:
        files[f"public/{MODEL}"] = glb
    info = {"title": title, "src": PAGE, "ratio": ratio(sk.width, sk.height), "seed": int(seed),
            "model": MODEL if glb else None}
    files["src/werk.json"] = (json.dumps(info, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    files["index.html"] = files["index.html"].replace(b"%%TITLE%%", html.escape(title).encode("utf-8"))
    return files


# ---------------------------------------------------------------------------- output
def write_files(files: dict[str, bytes], folder, keep_existing: bool = False) -> Path:
    """Write a package into a folder. `keep_existing`: refuse a folder that already has something in it."""
    folder = Path(folder)
    if keep_existing and folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        raise EmbedError(f"{folder} gibt es schon – bitte umbenennen, löschen oder mit -o einen anderen Ordner wählen")
    for name, data in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return folder


def to_zip(files: dict[str, bytes], folder: str) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(f"{folder}/{name}", data)
    return out.getvalue()


def folder_name(title: str) -> str:
    """"Geordnete Unruhe" → "geordnete_unruhe"."""
    text = title.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        text = text.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")[:40].strip("_") or "werk"
