"""From a sketch to a sheet that a pen can draw: paper and margins, tidy paths, and an honest list of what to expect.

Everything here works on a Drawing in mm. What happened is written to `drawing.report`:

    findings   [{"level": "warnung" | "hinweis", "key", "text", "tip"}, …]
    sheet      {"name", "width", "height", "margin", "area": [x0, y0, x1, y1], "scale": percent}
    saved      {"before": {...}, "after": {...}, "duplicates": n, "points": n}   (see Drawing.stats)
"""
from __future__ import annotations

import math

from .. import geometry as geo
from ..core import PAPER_SIZES, Drawing
from ..optimize import merge_paths, sort_paths
from . import MachineError

FITS = {"blatt": "Ganzes Werk in den Zeichenbereich", "zeichnung": "Nur die Linien, so groß wie möglich",
        "original": "Originalgröße, in die Mitte"}
DUPLICATES = ("behalten", "linien", "kanten")
ORDERS = ("kurz", "werk")
SHORT = 0.1               # mm; shorter pieces make a machine stutter
INVISIBLE = 0.02          # mm; how far simplified lines may be from the original
PENS_MANY, PENS_AUTO = 24, 8      # more colours than this are put together, unless the person decides
PASSES_MAX = 60           # pen changes nobody wants to do by hand


def finding(level: str, key: str, text: str, tip: str = "") -> dict:
    return {"level": level, "key": key, "text": text, "tip": tip}


def _number(value, what: str, lo: float, hi: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not lo <= value <= hi:
        raise MachineError(f"{what} muss zwischen {lo:g} und {hi:g} liegen (ist {value!r})")
    return float(value)


# ---------------------------------------------------------------------------- the sheet
def sheet_for(options: dict, width: float, height: float, own: bool = False) -> dict:
    """Paper, margin and drawing area. options: paper ("werk" or a name from PAPER_SIZES or "eigen" with width and
    height, or "auto": a work in mm (own=True) keeps its size and its own margins, everything else goes on A4), landscape (None = like the work), margin, fit (see FITS), scale in percent, shift [x, y] in mm."""
    name = str(options.get("paper") or "werk")
    if name == "auto":
        name = "werk" if own else "A4"
        options = {**options, "margin": 0} if own else options
    if name == "werk":
        w, h = width, height
    elif name == "eigen":
        w = _number(options.get("width"), "Die Blattbreite in mm", 10, 5000)
        h = _number(options.get("height"), "Die Blatthöhe in mm", 10, 5000)
    elif name in PAPER_SIZES:
        w, h = PAPER_SIZES[name]
        wide = options.get("landscape")
        if wide if wide is not None else width > height:
            w, h = h, w
    else:
        raise MachineError(f"Unbekanntes Papierformat {name!r}. Möglich: auto, werk, eigen, {', '.join(PAPER_SIZES)}")
    margin = _number(options.get("margin") or 0, "Der Rand in mm", 0, 2000)
    if margin * 2 >= min(w, h) - 1:
        raise MachineError(f"Bei {margin:g} mm Rand bleibt auf {w:g} × {h:g} mm kein Platz zum Zeichnen")
    fit = str(options.get("fit") or "blatt")
    if fit not in FITS:
        raise MachineError(f"Unbekannte Einpassung {fit!r}. Möglich: {', '.join(FITS)}")
    shift = options.get("shift") or (0, 0)
    if not isinstance(shift, (list, tuple)) or len(shift) != 2:
        raise MachineError("Die Verschiebung auf dem Blatt braucht zwei Zahlen")
    return {"name": name, "width": w, "height": h, "margin": margin, "area": [margin, margin, w - margin, h - margin],
            "fit": fit, "percent": _number(options.get("scale") or 100, "Die Größe in Prozent", 1, 1000),
            "shift": [_number(v, "Die Verschiebung in mm", -5000, 5000) for v in shift]}


def place(sheet: dict, box) -> tuple[float, float, float]:
    """(scale, dx, dy) that puts the box of the work into the drawing area."""
    x0, y0, x1, y1 = sheet["area"]
    bw, bh = max(box[2] - box[0], 1e-6), max(box[3] - box[1], 1e-6)
    s = sheet["percent"] / 100
    if sheet["fit"] != "original":
        s *= min((x1 - x0) / bw, (y1 - y0) / bh)
    sx, sy = sheet["shift"]
    return s, (x0 + x1) / 2 - (box[0] + box[2]) / 2 * s + sx, (y0 + y1) / 2 - (box[1] + box[3]) / 2 * s + sy


def bounds(d: Drawing):
    pts = [p for path in d.all_paths() for p in path]
    if not pts:
        return None
    return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))


def clip(d: Drawing, box) -> int:
    """Cut everything outside the box off. Returns how many lines were touched."""
    eps, touched = 1e-6, 0
    for n, paths in d.layers.items():
        out = []
        for p in paths:
            if all(box[0] - eps <= x <= box[2] + eps and box[1] - eps <= y <= box[3] + eps for x, y in p):
                out.append(p)
            else:
                touched += 1
                out += [q for q in geo.clip_polyline(p, box) if len(q) > 1]
        d.layers[n] = out
    return touched


# ---------------------------------------------------------------------------- tidy paths
def straighten(path, tol: float = INVISIBLE):
    """Leave out points that lie within `tol` of the line without them (Ramer–Douglas–Peucker). Ends stay."""
    n = len(path)
    if n < 3 or tol <= 0:
        return path
    keep = [False] * n
    keep[0] = keep[-1] = True
    todo, t2 = [(0, n - 1)], tol * tol
    while todo:
        a, b = todo.pop()
        ax, ay = path[a]
        dx, dy = path[b][0] - ax, path[b][1] - ay
        q, worst, at = dx * dx + dy * dy, t2, 0
        for i in range(a + 1, b):
            px, py = path[i][0] - ax, path[i][1] - ay
            k = max(0.0, min(1.0, (px * dx + py * dy) / q)) if q else 0.0       # distance to the piece, not to the endless line
            e = (px - k * dx) ** 2 + (py - k * dy) ** 2
            if e > worst:
                worst, at = e, i
        if at:
            keep[at] = True
            todo += [(a, at), (at, b)]
    return [p for p, k in zip(path, keep) if k]


def _key(p):
    return round(p[0] * 100), round(p[1] * 100)


def without_doubles(paths, edges: bool = False) -> tuple[list, int]:
    """Drop lines that are already there, in either direction. edges: also single pieces shared by two shapes."""
    seen, out, dropped = set(), [], 0
    for p in paths:
        keys = tuple(_key(q) for q in p)
        keys = min(keys, keys[::-1])
        if keys in seen:
            dropped += 1
        else:
            seen.add(keys)
            out.append(p)
    if not edges:
        return out, dropped
    seen, paths, out = set(), out, []
    for p in paths:
        run = [p[0]]
        for a, b in zip(p, p[1:]):
            ka, kb = _key(a), _key(b)
            k = (ka, kb) if ka <= kb else (kb, ka)
            if ka != kb and k in seen:
                dropped += 1
                if len(run) > 1:
                    out.append(run)
                run = [b]
            else:
                seen.add(k)
                run.append(b)
        if len(run) > 1:
            out.append(run)
    return out, dropped


def shorten(paths, start=(0.0, 0.0), reach: int = 40, rounds: int = 4):
    """2-opt: turn a stretch of the order around wherever that shortens the travel between the lines."""
    n = len(paths)
    if not 3 < n <= 6000:
        return paths
    out = list(paths)
    for _ in range(rounds):
        better = False
        for i in range(n - 1):
            before = out[i - 1][-1] if i else start
            for j in range(i + 1, min(n, i + reach)):
                after = out[j + 1][0] if j + 1 < n else None
                old = math.dist(before, out[i][0]) + (math.dist(out[j][-1], after) if after else 0)
                new = math.dist(before, out[j][-1]) + (math.dist(out[i][0], after) if after else 0)
                if new < old - 1e-6:
                    out[i:j + 1] = [p[::-1] for p in reversed(out[i:j + 1])]
                    better = True
        if not better:
            break
    return out


def tidy(d: Drawing, options: dict) -> dict:
    """options: duplicates (see DUPLICATES), simplify in mm, order "kurz" or "werk" (as drawn in the work)."""
    doubles, order = str(options.get("duplicates") or "linien"), str(options.get("order") or "kurz")
    if doubles not in DUPLICATES or order not in ORDERS:
        raise MachineError(f"Aufräumen: möglich sind {', '.join(DUPLICATES)} und {', '.join(ORDERS)}")
    tol = _number(INVISIBLE if options.get("simplify") is None else options["simplify"], "Die Vereinfachung in mm", 0, 2)
    before, dropped = d.stats(), 0
    for n, paths in d.layers.items():
        if doubles != "behalten":
            paths, k = without_doubles(paths, doubles == "kanten")
            dropped += k
        if order == "kurz":
            paths = merge_paths(paths, max(0.02, d.pen_width * 0.1))
        paths = [straighten(p, tol) for p in paths]
        d.layers[n] = shorten(sort_paths(paths)) if order == "kurz" else paths
    after = d.stats()
    return {"before": before, "after": after, "duplicates": dropped, "points": before["points"] - after["points"]}


# ---------------------------------------------------------------------------- what to expect
def _count(n: int, one: str, many: str) -> str:
    return f"{'Ein' if one.split()[0] in ('Bild', 'Text') else 'Eine'} {one}" if n == 1 else f"{n} {many}"


def check_work(sk, pens: dict, pen_width: float) -> list[dict]:
    """What a pen cannot do the way the screen shows it."""
    from ..sketch.color import Gradient
    images = texts = fills = gradients = 0
    for it in sk.items:
        if it.kind == "background":
            continue
        if it.kind == "image":
            images += 1
        elif it.kind == "text":
            texts += 1
        else:
            fill = it.style.fill
            if isinstance(fill, Gradient):
                gradients += 1
            if fill is not None and (isinstance(fill, Gradient) or fill.a > 0):
                fills += 1
    out = []
    if images:
        out.append(finding("warnung", "bilder", _count(images, "Bild aus Pixeln fehlt", "Bilder aus Pixeln fehlen")
                           + " in der Zeichnung, denn ein Stift braucht Linien.",
                           "Unter „Werk“ das Bild in Linien übersetzen lassen. Das ist eine Annäherung."))
    if texts and not pens.get("text_font"):
        out.append(finding("warnung", "text", _count(texts, "Text fehlt", "Texte fehlen") + " in der Zeichnung.",
                           "Unter „Linien“ eine Einstrich-Schrift wählen."))
    if fills and not pens.get("fill") and not pens.get("fills"):
        out.append(finding("hinweis", "flaechen", _count(fills, "Fläche bekommt", "Flächen bekommen") + " nur einen Umriss.",
                           "Unter „Linien“ eine Füllung wählen, damit der Stift sie schraffiert."))
    elif gradients:
        out.append(finding("hinweis", "verlauf", _count(gradients, "Farbverlauf wird", "Farbverläufe werden").replace("Eine Farbverlauf", "Ein Farbverlauf")
                           + " mit einer einzigen Farbe gezeichnet."))
    return out


def check_lines(d: Drawing, cut: int, sheet: dict | None) -> list[dict]:
    out = []
    pieces = short = 0
    for path in d.all_paths():
        for a, b in zip(path, path[1:]):
            pieces += 1
            short += math.dist(a, b) < SHORT
    if cut:
        out.append(finding("warnung", "ausserhalb", _count(cut, "Linie ragt", "Linien ragen") + " über den Zeichenbereich hinaus und "
                           + ("wird" if cut == 1 else "werden") + " am Rand abgeschnitten.",
                           "Kleiner zeichnen, verschieben oder den Rand verkleinern."))
    if pieces and short > 200 and short / pieces > 0.2:
        out.append(finding("hinweis", "mikro", f"{short} sehr kurze Teilstücke unter {SHORT:g} mm: Das Gerät fährt dort langsam und kann ruckeln."
                           .replace(".", ",", 0), "Unter „Linien“ stärker vereinfachen, etwa 0,05 mm."))
    box = bounds(d)
    if box and sheet and min(box[0], box[1], d.width - box[2], d.height - box[3]) < 5:
        out.append(finding("hinweis", "rand", "Die Zeichnung reicht bis auf weniger als 5 mm an den Blattrand.",
                           "Dort liegen oft Klebeband oder Klemmen. Ein Rand von 10 mm ist sicherer."))
    count = sum(len(p) for p in d.layers.values())
    if count > 8000:
        out.append(finding("hinweis", "heben", f"{count} einzelne Linien: Der Stift hebt und senkt sich ebenso oft.",
                           "Verbundene Formen oder ein größerer Linienabstand sparen viel Zeit."))
    passes = sum(1 for p in d.layers.values() if p)
    if passes > 8:
        out.append(finding("hinweis", "stifte", f"{passes} Stiftdurchgänge, also {passes - 1} Wechsel von Hand.",
                           "Unter „Stifte“ ähnliche Farben zusammenlegen."))
    return out


# ---------------------------------------------------------------------------- other sources than the lines of the sketch
def from_svg(text: str):
    """An SVG file as a sketch in mm."""
    from ..sketch.core import Sketch
    from ..sketch.svgimport import parse_svg
    if len(text) > 30_000_000:
        raise MachineError("Die SVG-Datei ist zu groß (höchstens 30 MB)")
    try:
        svg = parse_svg(text)
    except Exception as exc:                          # noqa: BLE001 – broken XML, unknown units …
        raise MachineError(f"Die SVG-Datei lässt sich nicht lesen: {exc}") from None
    w, h = _svg_size(text, svg)
    f = min(w / svg.width, h / svg.height)
    sk = Sketch()
    sk.size(w, h, "mm")
    for s in svg.shapes:
        sk.fill(s.fill) if s.fill is not None else sk.no_fill()
        if s.stroke is not None:
            sk.stroke(s.stroke)
            sk.stroke_weight(max(0.01, s.stroke_width * f))
        else:
            sk.no_stroke()
        for pts, closed in s.paths:
            p = [((x - svg.x) * f, (y - svg.y) * f) for x, y in pts]
            sk.polygon(p) if closed else sk.polyline(p)
    if not sk.items:
        raise MachineError("In der SVG-Datei sind keine Linien oder Formen")
    return sk


UNITS = {"mm": 1.0, "cm": 10.0, "in": 25.4, "pt": 25.4 / 72, "pc": 25.4 / 6, "px": 25.4 / 96, "": 25.4 / 96}


def _svg_size(text: str, svg) -> tuple[float, float]:
    """Real size in mm from width and height; without them one unit is one CSS pixel."""
    import re
    root = re.search(r"<(?:\w+:)?svg\b[^>]*>", text)
    size = []
    for name in ("width", "height"):
        m = re.search(rf"""\s{name}\s*=\s*["']\s*([\d.]+)\s*(mm|cm|in|pt|pc|px|)\s*["']""", root.group(0)) if root else None
        size.append(float(m.group(1)) * UNITS[m.group(2)] if m else None)
    w, h = size
    if w and h:
        return w, h
    k = w / svg.width if w else h / svg.height if h else UNITS["px"]
    return svg.width * k, svg.height * k


def from_pixels(sk, options: dict, pen_width: float):
    """The rendered picture of a sketch as layers of curved hatching: an approximation, not the work itself."""
    import random

    from ..sketch.algorithms.penlines import bow_hatch
    from ..sketch.core import Sketch
    from ..sketch.export import render_png
    try:
        import io

        from PIL import Image
    except ImportError:
        raise MachineError("Für Linien aus Pixeln wird Pillow gebraucht: pip install pillow") from None
    f = 1.0 if sk.unit == "mm" else 25.4 / 96
    w, h = sk.width * f, sk.height * f
    space = _number(options.get("spacing") or max(0.8, pen_width * 2), "Der Linienabstand in mm", 0.2, 20)
    levels = int(_number(options.get("levels") or 3, "Die Anzahl der Stufen", 1, 6))
    bend = _number(options.get("bend") or 0, "Die Wölbung", -1, 1)
    cols = max(8, min(700, round(w / space * 2)))
    grey = Image.open(io.BytesIO(render_png(sk, scale=max(0.05, min(2.0, cols / sk.width))))).convert("RGBA")
    sheet = Image.new("RGBA", grey.size, "white")
    grey = Image.alpha_composite(sheet, grey).convert("L").resize((cols, max(8, round(cols * h / w))))
    pix, rows = grey.load(), grey.height
    out = Sketch()
    out.size(w, h, "mm")
    out.no_fill()
    out.stroke(str(options.get("color") or "#1a1a1a"))
    rng = random.Random(sk.seed)

    def dark(x, y):
        return 1 - pix[min(cols - 1, max(0, int(x / w * cols))), min(rows - 1, max(0, int(y / h * rows)))] / 255

    for i in range(levels):
        limit = (i + 0.6) / (levels + 0.6)
        for line in bow_hatch(lambda x, y, g=limit: dark(x, y) > g, space, bend * (-1) ** i,
                              angle=-0.6 + i * 2.4, box=(0, 0, w, h), rng=rng):
            out.polyline(line)
    return out
