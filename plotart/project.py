"""Projekt als eine Datei (.plotart): Skizze, Bilder, Töne, Schriften, Regler, Favoriten und Paletten gemeinsam.

Eine .plotart-Datei ist ein gewöhnliches ZIP und lässt sich auch ohne plotart öffnen:
    skizze.py (oder .js, .pde, .r, .kt)   der Code
    projekt.json                          Seed, Regler, Bewegung, Favoriten, Paletten
    daten/…                               alle Dateien, die der Code verwendet
    vorschau.png                          ein kleines Bild

read() prüft nur und führt nichts aus. install() legt die Dateien in daten/ ab, ohne etwas zu überschreiben:
Gibt es dort schon eine andere Datei mit demselben Namen, bekommt die neue einen anderen, und der Code wird angepasst.
"""
from __future__ import annotations

import ast
import base64
import binascii
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path, PurePosixPath

from .sketch import data as sketch_data
from .sketch import recipe

FORMAT = 1
SUFFIXES = {"python": ".py", "p5": ".js", "processing": ".pde", "r": ".r", "kotlin": ".kt",
            "hydra": ".js", "openscad": ".scad", "openframeworks": ".cpp",
            "typescript": ".ts", "three": ".js"}
TYPES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".csv", ".json", ".txt", ".svg", ".ttf",
         ".ttc", ".otf", ".wav", ".mp3", ".ogg", ".flac", ".m4a", ".aac", ".opus", ".glsl", ".frag", ".vert", ".glb", ".hdr"}
MAX_FILES = 200
MAX_TOTAL = 200 * 1024 * 1024
MAX_TEXT = 5 * 1024 * 1024
_PART = re.compile(r"^[^\x00-\x1f<>:\"|?*\\/]{1,120}$")
_DEVICES = {"con", "prn", "aux", "nul", *(f"{d}{i}" for d in ("com", "lpt") for i in range(1, 10))}


class ProjectError(Exception):
    pass


# ------------------------------------------------------------------------------- find files
def _strings(source: str, lang: str) -> tuple[list[str], list[str]]:
    """(texts in the code, patterns from f-strings such as f"bild{i}.png" → "bild*.png")."""
    if lang == "python":
        try:
            tree = ast.parse(source)
        except SyntaxError:
            tree = None
        if tree is not None:
            texts, patterns, parts = [], [], set()
            for node in ast.walk(tree):
                if isinstance(node, ast.JoinedStr):
                    parts.update(id(v) for v in node.values)
                    patterns.append("".join(v.value if isinstance(v, ast.Constant) else "*" for v in node.values))
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in parts:
                    texts.append(node.value)
            return texts, patterns
    return [a or b for a, b in re.findall(r'"([^"\n]{1,300})"|\'([^\'\n]{1,300})\'', source)], []


def _is_file_name(text: str) -> bool:
    return isinstance(text, str) and 3 < len(text) < 400 and "\n" not in text \
        and PurePosixPath(text.replace("\\", "/")).suffix.lower() in TYPES


def find_files(source: str, params: dict | None, dirs: list, lang: str = "python") -> tuple[dict[str, Path], list[str]]:
    """({name as written in the code: file on disk}, [names that were not found])."""
    texts, patterns = _strings(source, lang)
    texts += [v for v in (params or {}).values() if isinstance(v, str)]
    found, missing = {}, []
    for pattern in patterns:
        if not _is_file_name(pattern) or pattern.startswith(("/", "~", "*")) or ".." in pattern or ":" in pattern:
            continue
        for base in dirs:
            for folder in (Path(base), Path(base) / "daten"):
                for p in sorted(folder.glob(pattern.replace("\\", "/"))):
                    if p.is_file():
                        found.setdefault(p.relative_to(folder).as_posix(), p)
    before = list(sketch_data.ASSET_DIRS)
    sketch_data.ASSET_DIRS[:] = [str(d) for d in dirs]
    try:
        for text in dict.fromkeys(texts):
            if not _is_file_name(text) or text.startswith(sketch_data.SAMPLE_PREFIX):
                continue
            try:
                path = sketch_data.resolve(text)
            except (sketch_data.DataError, OSError, ValueError):
                missing.append(text)
                continue
            if path.is_file():
                found.setdefault(text, path)
    finally:
        sketch_data.ASSET_DIRS[:] = before
    return found, [m for m in missing if "*" not in m and " " not in m.strip()]


def _inside(name: str) -> str | None:
    """Path below daten/ for a name from the code: „fotos/a.jpg“ stays, „C:/Bilder/a.jpg“ and „../a.jpg“ become „a.jpg“."""
    text = name.replace("\\", "/")
    path = PurePosixPath(text)
    outside = text.startswith(("/", "~")) or re.match(r"^[A-Za-z]:", text) or ".." in path.parts
    parts = [path.name] if outside else [p for p in path.parts if p != "."]
    if len(parts) > 1 and parts[0] == "daten":
        parts = parts[1:]
    return "/".join(parts) if _parts_ok(parts) else None


def _parts_ok(parts) -> bool:
    return 0 < len(parts) <= 5 and all(
        _PART.match(p) and not p.startswith(".") and not p.endswith((".", " ")) and p.split(".")[0].lower() not in _DEVICES
        for p in parts)


def _free(name: str, taken) -> str:
    path, n, out = PurePosixPath(name), 2, name
    while out.lower() in taken:
        out, n = path.with_name(f"{path.stem}_{n}{path.suffix}").as_posix(), n + 1
    return out


def _rename(source: str, params: dict, names: dict[str, str], lang: str) -> tuple[str, dict]:
    """Write new file names into the code and the sliders."""
    names = {a: b for a, b in names.items() if a != b}
    if not names:
        return source, params
    params = {k: names.get(v, v) if isinstance(v, str) else v for k, v in params.items()}
    if lang == "python":
        try:
            tree = ast.parse(source)
        except SyntaxError:
            tree = None
        if tree is not None:
            lines = source.encode().splitlines(keepends=True)
            spots = [n for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
                     and n.value in names and n.lineno == n.end_lineno]
            for n in sorted(spots, key=lambda n: (n.lineno, n.col_offset), reverse=True):
                line = lines[n.lineno - 1]
                new = json.dumps(names[n.value], ensure_ascii=False).encode()
                lines[n.lineno - 1] = line[:n.col_offset] + new + line[n.end_col_offset:]
            return b"".join(lines).decode(), params
    for a, b in names.items():
        for q in "\"'":
            source = source.replace(q + a + q, q + b + q)
    return source, params


# ------------------------------------------------------------------------------- write
def pack(source: str, seed: int = 1, params: dict | None = None, keys: dict | None = None, *, dirs=(), title: str = "",
         lang: str = "python", palettes: dict | None = None, favorites: list | None = None, track: dict | None = None,
         preview: bytes | None = None) -> tuple[bytes, dict]:
    """(ZIP data, {"files": […], "missing": […]})."""
    if not (source or "").strip():
        raise ProjectError("Die Skizze ist leer")
    found, missing = find_files(source, params, list(dirs), lang)
    files, by_path, names, total = {}, {}, {}, 0
    for written, path in found.items():
        key = path.resolve()
        if key in by_path:                          # the same file under two spellings
            names[written] = by_path[key]
            continue
        inside = _inside(written)
        if inside is None or path.suffix.lower() not in TYPES:
            missing.append(written)
            continue
        inside = _free(inside, {f.lower() for f in files})
        total += path.stat().st_size
        if len(files) >= MAX_FILES or total > MAX_TOTAL:
            raise ProjectError("Das Projekt ist zu groß (höchstens 200 Dateien und 200 MB)")
        files[inside], by_path[key] = path, inside
        # „daten/foto.jpg“ still finds the file, so only spellings from outside need a new name
        names[written] = written if _inside(written) == inside and not _is_outside(written) else inside
    book = recipe.make(source, seed, params, keys, palettes, lang)
    book["source"], book["params"] = _rename(source, book["params"], names, lang)
    code = book.pop("source")
    info = {**book, "projekt": FORMAT, "title": str(title or "")[:120], "files": sorted(files),
            "favorites": favorites or []}
    if track:
        info["track"] = track
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("projekt.json", json.dumps(info, ensure_ascii=False, indent=1))
        z.writestr("skizze" + SUFFIXES.get(lang, ".py"), code)
        if preview:
            z.writestr("vorschau.png", preview)
        for inside, path in files.items():
            z.write(path, "daten/" + inside)
    return out.getvalue(), {"files": sorted(files), "missing": missing}


def _is_outside(name: str) -> bool:
    text = name.replace("\\", "/")
    return bool(text.startswith(("/", "~")) or re.match(r"^[A-Za-z]:", text) or ".." in PurePosixPath(text).parts
                or "\\" in name)


# ------------------------------------------------------------------------------- read
def _open(data: bytes) -> zipfile.ZipFile:
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ProjectError("Das ist keine plotart-Projektdatei") from None
    if len(z.infolist()) > MAX_FILES + 10 or sum(i.file_size for i in z.infolist()) > MAX_TOTAL + 2 * MAX_TEXT:
        raise ProjectError("Das Projekt ist zu groß (höchstens 200 Dateien und 200 MB)")
    return z


def _member(z: zipfile.ZipFile, name: str, limit: int) -> bytes:
    try:
        with z.open(name) as f:
            data = f.read(limit + 1)
    except (KeyError, zipfile.BadZipFile, RuntimeError, NotImplementedError, OSError):
        raise ProjectError(f"In der Projektdatei fehlt „{name}“ oder es ist beschädigt") from None
    if len(data) > limit:
        raise ProjectError(f"„{name}“ in der Projektdatei ist zu groß")
    return data


def _assets(z: zipfile.ZipFile) -> dict[str, str]:
    """{path below daten/: name in the ZIP} – only allowed types and harmless names."""
    out = {}
    for info in z.infolist():
        if info.is_dir() or not info.filename.startswith("daten/"):
            continue
        inside = info.filename[len("daten/"):]
        if _parts_ok(inside.split("/")) and PurePosixPath(inside).suffix.lower() in TYPES:
            out[inside] = info.filename
    return out


def read(data: bytes) -> dict:
    """What the file contains, as a checked recipe. Nothing is written or run."""
    z = _open(data)
    try:
        info = json.loads(_member(z, "projekt.json", MAX_TEXT).decode("utf-8"))
        if not isinstance(info, dict):
            raise ValueError
        if int(info.get("projekt") or 0) > FORMAT:
            raise ProjectError("Das Projekt stammt aus einer neueren Version von plotart")
        lang = info.get("lang") if info.get("lang") in SUFFIXES else "python"
        source = _member(z, "skizze" + SUFFIXES[lang], MAX_TEXT).decode("utf-8")
    except (ValueError, TypeError, AttributeError):
        raise ProjectError("Die Projektdatei ist beschädigt") from None
    book = recipe.check({**info, "source": source, "lang": lang})
    if book is None:
        raise ProjectError("Die Projektdatei enthält keine Skizze")
    fav = info.get("favorites")
    return {"recipe": book, "title": str(info.get("title") or "")[:120],
            "favorites": [f for f in fav if isinstance(f, dict)][:200] if isinstance(fav, list) else [],
            "track": info["track"] if isinstance(info.get("track"), dict) else None,
            "files": [{"name": n, "size": z.getinfo(m).file_size} for n, m in sorted(_assets(z).items())]}


def install(data: bytes, folder) -> dict:
    """Put the files into folder/daten/ and return read() with a code that finds them."""
    out, z = read(data), _open(data)
    target = Path(folder).resolve() / "daten"
    names, written = {}, []
    for inside, member in _assets(z).items():
        content = _member(z, member, MAX_TOTAL)
        name, n = inside, 2
        while True:
            path = target / name
            if target not in path.resolve().parents:            # a link inside daten/ could lead outside
                raise ProjectError(f"„{inside}“ lässt sich nicht ablegen")
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content)
                written.append(name)
                break
            if path.is_file() and hashlib.sha256(path.read_bytes()).digest() == hashlib.sha256(content).digest():
                break                                           # already there
            p = PurePosixPath(inside)
            name, n = p.with_name(f"{p.stem}_{n}{p.suffix}").as_posix(), n + 1
        if name != inside:
            names[inside] = name
            names["daten/" + inside] = "daten/" + name
    book = out["recipe"]
    book["source"], book["params"] = _rename(book["source"], book["params"], names, book["lang"])
    out.update(written=written, renamed={a: b for a, b in names.items() if not a.startswith("daten/")})
    return out


# ------------------------------------------------------------------------------- commands of the Studio
def _decode(text) -> bytes:
    try:
        return base64.b64decode(text or "", validate=True)
    except (binascii.Error, ValueError, TypeError):
        raise ProjectError("Die Datei wurde nicht vollständig übertragen") from None


def pack_request(req: dict) -> dict:
    preview = _decode(req["preview"]) if req.get("preview") else None
    data, info = pack(req.get("source", ""), int(req.get("seed") or 1), req.get("params"), req.get("keys"),
                      dirs=req.get("asset_dirs") or [str(Path.cwd())], title=req.get("title") or "",
                      lang=req.get("lang") or "python", palettes=req.get("used_palettes"),
                      favorites=req.get("favorites"), track=req.get("track"), preview=preview)
    return {"zip_base64": base64.b64encode(data).decode(), "bytes": len(data), **info}


def read_request(req: dict) -> dict:
    return read(_decode(req.get("data")))


def install_request(req: dict) -> dict:
    return install(_decode(req.get("data")), (req.get("asset_dirs") or [Path.cwd()])[0])
