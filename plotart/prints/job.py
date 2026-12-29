"""Settings → files for lab, print shop or one's own printer, and the preview in the Studio."""
from __future__ import annotations

import base64
import io
import re
import time
from contextlib import contextmanager
from dataclasses import dataclass, field, fields
from datetime import date
from pathlib import Path

import numpy as np

from ..sketch.core import Sketch
from . import PrintJobError, need_packages
from .check import check
from .color import INTENTS, SPACES, Profile, list_profiles, load_profile, lost_colours, rgb_profile, soft_proof, srgb_to
from .compose import EDGES, Sheet
from .layout import CAPTIONS, MATS, PAPERS, caption, plan
from .pdfx import STANDARDS, write_pdf
from .raster import to_int
from .sheets import ProofSheet, certificate, fingerprint, parse_number, write_register
from .tiff import write_tiff

TARGETS = {
    "labor": {"title": "Fine-Art-Labor", "help": "TIFF mit 16 Bit für Pigmentdruck auf Kunstdruckpapier",
              "defaults": {"format": "tiff16", "space": "adobe", "border": 20.0, "bleed": 0.0, "profile": "", "marks": False}},
    "druckerei": {"title": "Druckerei", "help": "PDF/X in Druckfarben für Poster, Karten und größere Auflagen",
                  "defaults": {"format": "x4", "space": "srgb", "border": 0.0, "bleed": 3.0, "profile": "fogra51", "marks": False}},
    "drucker": {"title": "Eigener Drucker", "help": "PDF oder TIFF mit Papierprofil für den eigenen Fotodrucker",
                "defaults": {"format": "rgb", "space": "srgb", "border": 15.0, "bleed": 0.0, "profile": "", "marks": False}},
}
FORMATS = {"tiff16": "TIFF, 16 Bit", "tiff8": "TIFF, 8 Bit", "jpeg": "JPEG, höchste Qualität", "x4": "PDF/X-4", "x1a": "PDF/X-1a", "rgb": "PDF in RGB"}
OFFERS = {"labor": ["tiff16", "tiff8", "jpeg"], "druckerei": ["x4", "x1a"], "drucker": ["rgb", "tiff16", "jpeg"]}
SHADER_LIMIT = 8192


@dataclass
class Settings:
    target: str = "labor"
    width: float | None = None              # of the picture in mm
    paper: str = "motiv"
    border: float = 20.0
    bleed: float = 0.0
    edge: str = "auto"
    mat: str = "kein"
    frame: str = ""
    caption: str = "keine"
    title: str = ""
    artist: str = ""
    year: str = ""
    technique: str = "Pigmentdruck"
    stock: str = ""                         # name of the paper
    number: str = ""                        # "3/25"
    ap: int = 0                             # artist's proofs
    format: str = "tiff16"
    space: str = "adobe"
    dpi: int = 300
    profile: str = ""
    intent: str = "relativ"
    ink_limit: float = 300
    marks: bool = False
    vector: bool = True
    brightness: float = 0.0
    proof: bool = False
    certificate: str = ""                   # "", "eins" or "alle"
    register: bool = False
    extra: dict = field(default_factory=dict, repr=False)

    @classmethod
    def read(cls, data: dict | None) -> Settings:
        data = dict(data or {})
        target = data.get("target") or "labor"
        if target not in TARGETS:
            raise PrintJobError(f"Unbekanntes Ziel „{target}“. Möglich: {', '.join(TARGETS)}")
        values = dict(TARGETS[target]["defaults"], target=target)
        for f in fields(cls):
            if f.name in ("target", "extra") or data.get(f.name) is None:
                continue
            v = data[f.name]
            try:
                if f.name in ("border", "bleed", "ink_limit", "brightness"):
                    v = float(v)
                elif f.name == "width":
                    v = float(v) if v else None
                elif f.name in ("dpi", "ap"):
                    v = int(v)
                elif f.name in ("marks", "vector", "proof", "register"):
                    v = bool(v)
                else:
                    v = str(v).strip()[:300]
            except (TypeError, ValueError):
                raise PrintJobError(f"Ungültiger Wert für {f.name}: {v!r}") from None
            if isinstance(v, float) and not np.isfinite(v):
                raise PrintJobError(f"Ungültiger Wert für {f.name}")
            values[f.name] = v
        s = cls(**values)
        for name, table, word in (("format", FORMATS, "Dateiart"), ("space", SPACES, "Farbraum"), ("intent", INTENTS, "Umrechnung"),
                                  ("caption", CAPTIONS, "Beschriftung"), ("edge", EDGES, "Rand")):
            if getattr(s, name) not in table:
                raise PrintJobError(f"{word} „{getattr(s, name)}“ gibt es nicht. Möglich: {', '.join(table)}")
        if not 72 <= s.dpi <= 1200:
            raise PrintJobError("Die Auflösung muss zwischen 72 und 1200 dpi liegen")
        if not 200 <= s.ink_limit <= 400:
            raise PrintJobError("Der Farbauftrag muss zwischen 200 und 400 % liegen")
        if not 0 <= s.ap <= 50:
            raise PrintJobError("Höchstens 50 Künstlerexemplare")
        if s.certificate not in ("", "eins", "alle"):
            raise PrintJobError("Zertifikat: „eins“ oder „alle“")
        s.copy, s.total = parse_number(s.number)
        if s.format in ("x4", "x1a") and not s.profile:
            s.profile = "fogra51"
        return s


@contextmanager
def print_resolution(px: int):
    """Shaders are computed anew in this size (long side) instead of being enlarged."""
    from ..sketch import export
    old, export.PRINT_PIXELS = export.PRINT_PIXELS, min(int(px), SHADER_LIMIT)
    try:
        yield
    finally:
        export.PRINT_PIXELS = old


def run_sketch(source: str, params: dict | None, seed: int, frame: int = 0) -> Sketch:
    """The sketch, for animations at the given frame (including what earlier frames left on the canvas)."""
    from ..sketch import execute
    if frame <= 0:
        sk, _log, err, _ms = execute(source, params, seed)
    else:
        from ..sketch.animation import Animation
        anim = Animation(source, params, seed)
        items, err = [], anim.error
        while not err and not anim.done and anim.frame <= frame:
            fr = anim.next_frame()
            err = fr.error
            items = list(fr.items) if fr.clears else items + fr.items
        sk = anim.sk
        sk.items = items
    if err:
        line = f" (Zeile {err['line']})" if err.get("line") else ""
        raise PrintJobError(f"Die Skizze hat einen Fehler: {err['message']}{line}")
    if not sk.items:
        raise PrintJobError("Die Skizze zeichnet nichts, es gibt nichts zu drucken")
    return sk


def _short_title(source: str) -> str:
    """First line of the description without its subtitle ("Morgenlicht – weiche Verläufe")."""
    from ..viewer import sketch_doc
    return sketch_doc(source)[0].split(" – ")[0].strip() or "Ohne Titel"


def make_sheet(sk: Sketch, s: Settings, title: str = "") -> Sheet:
    lay = plan(sk, s.width, s.paper, s.border, s.bleed, s.mat, s.frame)
    text = None
    if s.caption != "keine":
        need = 9 if s.caption == "gedruckt" else 12
        if lay.below < need:
            raise PrintJobError(f"Für die Beschriftung braucht es unten mindestens {need} mm Rand")
        if s.caption == "gedruckt":
            text = caption(lay, s.number, s.title or title, s.artist)
    return Sheet(sk, lay, s.edge, text, s.brightness)


def _small(sheet: Sheet, px: int = 500):
    """The picture alone (without border), small, 8 bit."""
    from PIL import Image
    x, y, w, h = sheet.art_box
    k = px / max(w, h)
    area = tuple(round(v * k) for v in (x, y, x + w, y + h))
    W, H = sheet.pixels(k * 25.4)
    area = area[0], area[1], min(W, max(area[2], area[0] + 1)), min(H, max(area[3], area[1] + 1))
    return Image.fromarray(to_int(sheet.image(k * 25.4, area)))


def _png(im) -> str:
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


VIEWS = ("normal", "druck", "papier", "warnung")


def preview(req: dict) -> dict:
    """Picture of the sheet, sizes and checks. view: normal, druck (soft proof), papier (with paper white), warnung (lost colours)."""
    need_packages()
    from PIL import Image

    s = Settings.read(req.get("settings"))
    view = req.get("view") or "normal"
    if view not in VIEWS:
        raise PrintJobError(f"Unbekannte Ansicht „{view}“")
    size = max(200, min(2400, int(req.get("size") or 1000)))
    sk = run_sketch(req.get("source", ""), req.get("params"), int(req.get("seed") or 1), int(req.get("frame") or 0))
    title = _short_title(req.get("source", ""))
    sheet = make_sheet(sk, s, title)
    profile, problem = None, ""
    if s.profile:
        try:
            profile = load_profile(s.profile, req.get("profile_dir"))
        except PrintJobError as exc:
            problem = str(exc)
    dpi = size / max(sheet.total) * 25.4
    im = Image.fromarray(to_int(sheet.image(dpi)))
    lost = None
    if profile and view == "warnung":
        mask, lost = lost_colours(im, profile)
        a = np.asarray(im).copy()
        a[mask] = (255, 0, 255) if np.asarray(im)[mask].astype(int)[:, 1].mean() < 150 else (60, 60, 60)
        im = Image.fromarray(a) if mask.any() else im
    elif profile and view in ("druck", "papier"):
        im = soft_proof(im, profile, s.intent, view == "papier")
    pdf = s.format in STANDARDS
    reason = sheet.why_not_vector(s.format != "x1a") if pdf and s.vector else "Pixel"
    checks = check(sheet, s.target, s.dpi, profile, _small(sheet), vector=pdf and reason is None)
    if problem:
        checks.insert(0, {"level": "fehler", "title": "Farbprofil fehlt", "text": problem, "fetch": s.profile})
    W, H = sheet.pixels(s.dpi)
    return {"png_base64": _png(im), "layout": sheet.lay.to_json(), "checks": checks, "pixels": [W, H], "edge": sheet.edge,
            "vector": pdf and reason is None, "title": s.title or title, "has_profile": profile is not None,
            "unit": sk.unit, "animated": callable((sk.ns or {}).get("draw")) and sk.looping,
            "megabytes": round(W * H * 3 * (2 if s.format == "tiff16" else 1) / 1e6) if s.format.startswith("tiff") else None}


def options(own=None) -> dict:
    return {"targets": {k: {**v, "formats": [[f, FORMATS[f]] for f in OFFERS[k]]} for k, v in TARGETS.items()},
            "papers": [[k, round(w / 10, 1), round(h / 10, 1)] for k, (w, h) in PAPERS.items()],
            "mats": MATS, "captions": CAPTIONS, "edges": EDGES, "spaces": SPACES, "profiles": list_profiles(own)}


# ---------------------------------------------------------------------------- files
def _name(s: str) -> str:
    return re.sub(r"[^\w\-]+", "_", s).strip("_")[:60] or "druck"


def _write_jpeg(path: Path, sheet, dpi: float, space: str):
    from PIL import Image
    W, H = sheet.pixels(dpi)
    if max(W, H) > 65_000:
        raise PrintJobError("JPEG kann höchstens 65.000 Bildpunkte pro Seite. Bitte TIFF wählen.")
    page = np.empty((H, W, 3), np.uint8)
    rng = np.random.default_rng(1)
    for y, a in sheet.bands(dpi):
        page[y:y + len(a)] = to_int(srgb_to(space, a), 8, rng)
    Image.fromarray(page).save(path, "JPEG", quality=100, subsampling=0, dpi=(dpi, dpi), icc_profile=rgb_profile(space))


def _write(path: Path, sheet, s: Settings, profile: Profile | None, title: str, progress) -> dict:
    if s.format in STANDARDS:
        return write_pdf(path, sheet, s.format, profile if s.format != "rgb" else None, s.dpi, s.intent, s.ink_limit, s.marks,
                         s.vector, title, s.artist, progress)
    W, H = sheet.pixels(s.dpi)
    if s.format == "jpeg":
        _write_jpeg(path, sheet, s.dpi, s.space)
    else:
        bits = 16 if s.format == "tiff16" else 8
        rng = np.random.default_rng(1)

        def rows():
            for y, a in sheet.bands(s.dpi):
                progress(y, H)
                yield to_int(srgb_to(s.space, a), bits, rng)
        write_tiff(path, W, H, rows(), s.dpi, rgb_profile(s.space), bits, title=title, artist=s.artist)
    return {"width": W, "height": H, "vector": False, "reason": None}


def cm(*mm: float) -> str:
    return " × ".join(f"{v / 10:.1f}".rstrip("0").rstrip(".").replace(".", ",") for v in mm) + " cm"


def _order(s: Settings, sheet: Sheet, files: list[str], title: str, profile, res: dict) -> str:
    """Text for the order: what the files are and which settings to choose at the lab or in the printer driver."""
    lay = sheet.lay
    out = [f"Druckauftrag: {title}" + (f" von {s.artist}" if s.artist else ""), "", f"Blatt:  {cm(lay.page_w, lay.page_h)}",
           f"Bild:   {cm(lay.w, lay.h)}"]
    if not lay.full:
        out.append(f"Rand:   oben {cm(lay.y)}, unten {cm(lay.below)}, seitlich {cm(lay.x)} (ist in der Datei enthalten)")
    if lay.bleed:
        out.append(f"Beschnitt: {lay.bleed:g} mm rundherum, die Datei misst {cm(*sheet.total)}")
    if s.stock:
        out.append(f"Papier: {s.stock}")
    if s.total:
        out.append(f"Auflage: {s.total}" + (f" und {s.ap} E. A." if s.ap else ""))
    if lay.mat:
        m = lay.mat
        out += ["", "Passepartout", f"Rahmen {cm(*m['frame'])}, Ausschnitt {cm(*m['opening'][2:])}",
                f"Karton: seitlich {cm(m['sides'])}, oben {cm(m['top'])}, unten {cm(m['bottom'])}"]
    out += ["", "Dateien", *(f"  {f}" for f in files), "", "Beim Bestellen oder Drucken"]
    if s.target == "labor":
        out += ["- In Originalgröße drucken, nicht einpassen und nicht zuschneiden.",
                "- Automatische Bildverbesserung und Schärfung ausschalten.",
                f"- Farbraum der Datei: {SPACES[s.space]}, das Profil ist eingebettet." + (" Falls das Labor nur sRGB annimmt, "
                                                                                           "die Datei mit sRGB neu speichern." if s.space != "srgb" else ""),
                "- Papier: Baumwolle oder Alpha-Zellulose ohne optische Aufheller hält am längsten.",
                "- Vor einer Auflage zuerst den Probedruck auf demselben Papier bestellen."]
    elif s.target == "druckerei":
        out += [f"- Art der Datei: {STANDARDS.get(s.format, 'PDF')}, Farben für: {profile.title if profile else ''}.",
                "- Das Profil muss zum Papier passen: gestrichen (glänzend oder matt) oder Naturpapier. Im Zweifel die Druckerei fragen.",
                "- Farbauftrag höchstens " + f"{s.ink_limit:g} %. Schriften sind in Kurven umgewandelt.",
                "- Bei wichtigen Aufträgen einen farbverbindlichen Proof mitbestellen."]
        if res.get("reason"):
            out.append(f"- Das Bild ist als Pixelbild mit {s.dpi} dpi enthalten ({res['reason']}).")
    else:
        out += ["- Im Druckfenster „Tatsächliche Größe“ oder 100 % wählen, nicht „An Seite anpassen“.",
                "- Im Druckertreiber das richtige Papier und die beste Qualität einstellen.",
                "- Farben nur einmal umrechnen: entweder der Drucker verwaltet die Farben, oder das Programm mit dem Papierprofil. Nie beides."]
    out += ["", f"Erstellt mit plotart am {date.today():%d.%m.%Y}, Startwert (Seed) im Dateinamen."]
    return "\r\n".join(out) + "\r\n"


def make_print(req: dict, folder: str | Path, stem: str = "druck", progress=None) -> dict:
    """Write everything into folder. req: source, params, seed, frame, settings, profile_dir."""
    need_packages()
    t0 = time.perf_counter()
    progress = progress or (lambda i, n: None)
    source, seed, params = req.get("source", ""), int(req.get("seed") or 1), req.get("params")
    s = Settings.read(req.get("settings"))
    title = s.title or _short_title(source)
    profile = load_profile(s.profile, req.get("profile_dir")) if s.format in ("x4", "x1a") else None
    if s.certificate and not s.total:
        raise PrintJobError("Für das Zertifikat bitte das Exemplar angeben, z. B. 3/25")
    if s.register and not s.total:
        raise PrintJobError("Für das Verzeichnis bitte die Auflage angeben, z. B. 25")
    if s.certificate == "eins" and not s.copy:
        raise PrintJobError("Welches Exemplar? Bitte zum Beispiel 3/25 angeben")
    if s.certificate == "alle" and s.total > 100:
        raise PrintJobError("Zertifikate gibt es für höchstens 100 Exemplare auf einmal")
    progress(0, 1)
    frame = int(req.get("frame") or 0)
    sk = run_sketch(source, params, seed, frame)
    sheet = make_sheet(sk, s, title)
    if re.search(r"\b(shader_image|apply_shader|shaderImage|applyShader)\b", source):
        with print_resolution(round(max(sheet.art_box[2:]) * s.dpi / 25.4)):
            sheet = make_sheet(run_sketch(source, params, seed, frame), s, title)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    ext = {"jpeg": "jpg"}.get(s.format, "tif" if s.format.startswith("tiff") else "pdf")
    base = _name(stem)
    files = [f"{base}_{'x'.join(f'{v / 10:g}'.replace('.', ',') for v in (round(sheet.lay.page_w), round(sheet.lay.page_h)))}cm.{ext}"]
    res = _write(folder / files[0], sheet, s, profile, title, progress)
    mark = fingerprint(source, seed, {**(params or {}), **({"__bild__": frame} if frame else {})})
    if s.proof:
        proof = ProofSheet(sheet, title)
        files.append(f"{base}_probedruck.{ext}")
        _write(folder / files[-1], proof, s, profile, f"Probedruck {title}", lambda i, n: None)
    if s.certificate:
        small = io.BytesIO()
        _small(sheet, 1400).save(small, "PNG")
        lay = sheet.lay
        info = {"title": title, "artist": s.artist, "year": s.year or str(date.today().year), "technique": s.technique, "paper": s.stock,
                "picture": cm(lay.w, lay.h), "sheet": "" if lay.full else cm(lay.page_w, lay.page_h), "size": s.total, "ap": s.ap,
                "fingerprint": mark, "seed": seed}
        numbers = [s.copy] if s.certificate == "eins" else range(1, s.total + 1)
        sub = "" if len(list(numbers)) == 1 else "zertifikate/"
        (folder / sub).mkdir(exist_ok=True)
        for n in numbers:
            name = f"{sub}{base}_zertifikat_{n:0{len(str(s.total))}d}.pdf"
            write_pdf(folder / name, certificate({**info, "number": f"{n} / {s.total}"}, small.getvalue(), (lay.w, lay.h)), "rgb",
                      title=f"Zertifikat {title} {n}/{s.total}", artist=s.artist)
            if sub == "" or n == 1:
                files.append(name if not sub else f"zertifikate/ ({s.total} Dateien)")
    if s.register:
        files.append(f"{base}_auflage.csv")
        write_register(folder / files[-1], title, s.total, s.ap, mark)
    (folder / f"{base}_druckauftrag.txt").write_text(_order(s, sheet, files, title, profile, res), encoding="utf-8-sig", newline="")
    files.append(f"{base}_druckauftrag.txt")
    progress(1, 1)
    return {**res, "folder": str(folder), "files": files, "main": files[0], "layout": sheet.lay.to_json(), "dpi": s.dpi,
            "bytes": sum(f.stat().st_size for f in folder.rglob("*") if f.is_file()), "seconds": round(time.perf_counter() - t0, 1)}


def make_zip(folder: str | Path) -> Path:
    """One file for the download. TIFF and PDF are stored as they are, compressing them again only costs time."""
    import zipfile
    folder = Path(folder)
    path = folder.with_suffix(".zip") if not folder.suffix else folder.parent / (folder.name + ".zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        for f in sorted(folder.rglob("*")):
            if f.is_file():
                kind = zipfile.ZIP_STORED if f.suffix in (".jpg", ".pdf") else zipfile.ZIP_DEFLATED
                z.write(f, f"{folder.name}/{f.relative_to(folder).as_posix()}", kind)
    return path


__all__ = ["Settings", "make_print", "make_sheet", "make_zip", "options", "preview", "print_resolution", "run_sketch"]
