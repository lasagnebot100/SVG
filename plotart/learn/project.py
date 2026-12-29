"""Von der Übung zum eigenen Projekt: als Werk (gleicher Code) oder als Plotter-Projekt (Blatt in mm, Rand, Linien).

Echte Vektorlinien haben Vorrang:
  Python, Processing   der Code selbst, auf ein A4-Blatt mit Rand gelegt
  p5.js, TypeScript    die Pfade, die der Browser beim Zeichnen gesehen hat (req["paths"])
  R                    das Skript noch einmal auf Rs SVG-Ausgabe
  Three.js             bleibt Three.js; das Studio überträgt die Szene mit „Nach plotart“
Nur wo es keine Linien gibt (Shader, Kotlin, reine Bilder), wird aus den Helligkeiten ein Linienbild (req["grid"]),
und das steht als Näherung im Code und im Hinweis.
"""
from __future__ import annotations

import ast
import colorsys
import json
import re

from ..sketch.color import Color
from .model import find

MAX_CHARS = 700_000
PLOTTER = "area:plotter"


def make_project(req: dict) -> dict:
    """{"course", "lesson", "source", "kind": "werk"|"plotter", "params", "seed", "paths", "grid"}
    → {"lang", "source", "title", "panel", "note", "approx"}."""
    item = find(str(req.get("course")), str(req.get("lesson")))
    if item is None:
        return {"error": "Diese Lektion gibt es nicht"}
    lang, source = item.course.lang, str(req.get("source") or item.code)
    title = f"{item.title} – mein Projekt"
    source = keep_params(source, req.get("params") or {}, lang)
    if req.get("kind") != "plotter":
        return own_work(lang, source, title)
    return plotter(lang, source, title, req)


# ------------------------------------------------------------------------ eigenes Werk
def own_work(lang: str, source: str, title: str) -> dict:
    out = {"lang": lang, "source": source, "title": title, "panel": "", "note": "", "approx": False}
    if lang == "python":
        out["source"] = with_title(source, title)
    elif lang == "glsl":
        out.update(lang="python", source=shader_sketch(source, title),
                   note="Der Shader steckt jetzt in einer Python-Skizze. So kannst du ihn mit allem anderen verbinden.")
    elif lang == "r":
        out["source"] = f"# {title}\n{source}"
    else:
        out["source"] = f"// {title}\n{source}"
    return out


def with_title(source: str, title: str) -> str:
    try:
        if ast.get_docstring(ast.parse(source)):
            return source
    except SyntaxError:
        pass
    return f'"""{title}"""\n{source}'


def keep_params(source: str, params: dict, lang: str) -> str:
    """The slider values of the exercise become the start values in the code."""
    def literal(value, old: str) -> str:
        if isinstance(value, bool):
            return str(value) if lang == "python" else str(value).upper() if lang == "r" else str(value).lower()
        if isinstance(value, (int, float)):
            return f"{value:g}" if abs(value) < 1e6 and float(f"{value:g}") == value else repr(value)
        return json.dumps(str(value), ensure_ascii=False)
    for name, value in params.items():
        if str(name).startswith("__") or value is None:
            continue
        pattern = r"(\b(?:param|colorParam|plotart_param)\(\s*([\"'])" + re.escape(str(name)) + r"\2\s*,\s*)" \
                  r"(\"[^\"\n]*\"|'[^'\n]*'|-?[\d.]+|True|False|TRUE|FALSE|true|false)(f?)"
        source = re.sub(pattern, lambda m: m.group(1) + literal(value, m.group(3)) + m.group(4), source)
        if lang == "glsl" and isinstance(value, (int, float)):
            source = re.sub(r"(\buniform\s+(?:float|int)\s+" + re.escape(str(name)) + r"\s*;\s*//\s*)-?[\d.]+",
                            lambda m: m.group(1) + f"{value:g}", source)
    return source


def uniforms(source: str) -> list[dict]:
    """„uniform float zoom; // 6 1 20“ → sliders. lernen-lauf.js liest dieselbe Schreibweise."""
    out = []
    for kind, name, note in re.findall(r"(?m)^\s*uniform\s+(float|int)\s+(\w+)\s*;[ \t]*(?://([^\n]*))?", source):
        nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", note or "")]
        start = nums[0] if nums else 1.0
        lo, hi = (nums[1], nums[2]) if len(nums) > 2 else (0.0, max(1.0, start * 3))
        out.append({"name": name, "kind": kind, "default": start, "min": lo, "max": hi})
    return out


def shader_sketch(source: str, title: str) -> str:
    names = uniforms(source)
    number = (lambda u, v: str(int(v)) if u["kind"] == "int" else repr(float(v)))
    args = "".join(f",\n             {u['name']}=param(\"{u['name']}\", {number(u, u['default'])}, {number(u, u['min'])}, "
                   f"{number(u, u['max'])})" for u in names)
    glsl = source.strip("\n").replace("\\", "\\\\").replace("'''", "'")
    return f'"""{title}"""\nsize(900, 900)\n\nshader = create_shader(\'\'\'\n{glsl}\n\'\'\')\n\n\n' \
           f"def draw():\n    shader_image(shader{args.replace(chr(10), chr(10) + '    ')})\n"


# ------------------------------------------------------------------------ Plotter
def plotter(lang: str, source: str, title: str, req: dict) -> dict:
    out = {"lang": "python", "title": title, "panel": PLOTTER, "approx": False, "note": ""}
    if lang in ("python", "processing"):
        python = source
        if lang == "processing":
            from ..languages.pde_convert import convert_pde
            python = convert_pde(source, "")["source"]
        code, info = on_paper(python, title, int(req.get("seed") or 1))
        if info.get("lines"):
            note = "Echte Linien: Dein Code zeichnet jetzt auf ein A4-Blatt in Millimetern, mit Rand."
            if info.get("areas"):
                note += " Gefüllte Flächen werden zu Umrissen. Im Bereich Plotter kannst du sie schraffieren."
            if info.get("pale"):
                note += " Einige Linien sind sehr hell: Nimm dunkles Papier und einen hellen Stift, oder ändere die Farbe im Code."
            return {**out, "source": code, "note": note}
    elif lang in ("p5", "typescript") and (req.get("paths") or {}).get("shapes"):
        return {**out, **from_paths(req["paths"], title, "p5.js")}
    elif lang == "r":
        shapes = r_paths(source, req)
        if shapes:
            return {**out, **from_paths(shapes, title, "R")}
    elif lang == "three":
        return {**out, "lang": "three", "panel": "", "source": f"// {title}\n{source}",
                "note": "Führe die Szene im Studio aus und drück „Nach plotart“. Daraus werden echte Linien ohne verdeckte Kanten, "
                        "dann geht es im Bereich Plotter weiter."}
    grid = req.get("grid") or {}
    if not grid.get("rows"):
        return {"error": "Aus diesem Bild lassen sich noch keine Linien machen. Führ die Übung zuerst aus."}
    return {**out, "source": from_grid(grid, title), "approx": True,
            "note": "Näherung: Dieses Bild besteht aus Bildpunkten, nicht aus Linien. Die Wellen bilden nur die Helligkeiten nach."}


def _is_call(node, name: str) -> bool:
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and \
        isinstance(node.value.func, ast.Name) and node.value.func.id == name


def on_paper(source: str, title: str, seed: int = 1) -> tuple[str, dict]:
    """Python sketch in pixels → the same sketch on an A4 sheet with margin. Also says what it draws."""
    from ..sketch.runner import execute
    first, _, err, _ = execute(source, {}, seed)
    if err:
        return source, {}
    if first.unit == "mm":
        return with_title(source, title), measure(first)
    w, h = first.width, first.height
    tree, lines = ast.parse(source), source.splitlines()
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    draw, setup = functions.get("draw"), functions.get("setup")
    edits: list[tuple[int, int, list[str]]] = []          # (ab Zeile, so viele weg, neue Zeilen), 0-basiert
    home = next((n for n in tree.body if _is_call(n, "size")), None)
    where = home or next((n for n in (setup.body if setup else []) if _is_call(n, "size")), None)
    landscape = ", landscape=True" if w > h else ""
    pad = " " * (where.col_offset if where else 0)
    sheet = [f'size("A4"{landscape})  # Papier in Millimetern', "blatt()  # Übung mit Rand auf das Papier legen"]
    if where:
        edits.append((where.lineno - 1, where.end_lineno - where.lineno + 1, [pad + x for x in sheet]))
    else:
        doc = tree.body[0].end_lineno if ast.get_docstring(tree) else 0
        edits.append((doc, 0, sheet))
    if draw:
        a, b = draw.body[0], draw.body[-1]
        inner = " " * a.col_offset
        edits.append((a.lineno - 1, 0, [inner + "blatt()"]))
        edits.append((b.end_lineno, 0, [inner + "trim(RAND)  # was über den Rand geht, wird abgeschnitten"]))
    for at, cut, new in sorted(edits, key=lambda e: -e[0]):
        lines[at:at + cut] = new
    if not draw:
        lines += ["", "trim(RAND)  # was über den Rand geht, wird abgeschnitten"]
    text = "\n".join(lines)
    head = f'''RAND = param("Rand (mm)", 15, 5, 50)
BREIT, HOCH = {_n(w)}, {_n(h)}  # Maße der Übung


def blatt():
    """Verkleinert die Übung so, dass sie mit Rand auf das Papier passt. Danach gelten wieder ihre Maße."""
    global width, height
    papier = (297, 210) if BREIT > HOCH else (210, 297)
    k = min((papier[0] - 2 * RAND) / BREIT, (papier[1] - 2 * RAND) / HOCH)
    translate((papier[0] - BREIT * k) / 2, (papier[1] - HOCH * k) / 2)
    scale(k)
    stroke_weight(1)
    width, height = BREIT, HOCH


'''
    doc = ast.get_docstring(tree)
    if doc:                                               # Titel bleibt vorne
        n = tree.body[0].end_lineno
        body = text.split("\n")
        text = "\n".join(body[:n]) + "\n\n" + head + "\n".join(body[n:]).lstrip("\n")
    else:
        text = f'"""{title}"""\n\n' + head + text
    # from __future__ und Importe dürfen nach dem Kopf stehen; nur __future__ nicht
    text = text.rstrip("\n") + "\n"
    sk, _, err, _ = execute(text, {}, seed)
    if err:
        return source, {}
    return text, measure(sk)


def _n(v: float) -> str:
    return f"{v:g}"


def measure(sk) -> dict:
    """Does the sketch draw lines, and are there filled areas?"""
    kinds = [it for it in sk.items if it.kind in ("path", "rect", "ellipse")]
    pens = [it.style.stroke for it in kinds if isinstance(it.style.stroke, Color)]
    return {"lines": len(kinds), "areas": sum(it.style.fill is not None for it in kinds),
            "pale": sum(pen_colour(c.hex) != c.hex for c in pens) > len(pens) / 4}


def r_paths(source: str, req: dict) -> dict | None:
    """The drawing of an R script as shapes, from R's own SVG device."""
    from ..languages.r import RError, run_r
    from ..sketch.svgimport import parse_svg
    try:
        r = run_r(source, req.get("params") or {}, int(req.get("seed") or 1), vector=True)
    except RError:
        return None
    if r["error"] or not r["frames"]:
        return None
    svg = parse_svg(r["frames"][-1].decode("utf-8", "replace"))
    k = r["width"] / svg.width if svg.width else 1.0
    shapes = []
    for s in svg.shapes:
        for pts, closed in s.paths:
            flat = [round(v * k, 2) for p in pts for v in p]
            if s.fill is not None and s.fill.hex != "#ffffff":
                shapes.append(["f", s.fill.hex, 0, flat, 1])
            if s.stroke is not None:
                shapes.append(["s", s.stroke.hex, round(s.stroke_width * k, 2), flat, int(closed)])
    if len(shapes) > 20_000:                             # image() besteht aus einem Kästchen je Bildpunkt: nur die Linien bleiben
        shapes = [x for x in shapes if x[0] == "s"][:20_000]
    return {"w": r["width"], "h": r["height"], "shapes": shapes} if shapes else None


def pen_colour(color: str) -> str:
    """A colour that can be seen on white paper: pale colours get darker, near-white ones become dark ink."""
    r, g, b = (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    light = 0.2126 * r + 0.7152 * g + 0.0722 * b
    if light < 0.62:
        return color
    if max(r, g, b) - min(r, g, b) < 0.16:
        return "#1d2430"
    hue, _, sat = colorsys.rgb_to_hls(r, g, b)
    rgb = colorsys.hls_to_rgb(hue, 0.36, sat)
    return "#" + "".join(f"{round(v * 255):02x}" for v in rgb)


def from_paths(paths: dict, title: str, origin: str) -> dict:
    """Recorded shapes [kind "s"|"f", colour, weight, [x, y, …], closed] → a Python sketch that draws them."""
    w, h = float(paths.get("w") or 600), float(paths.get("h") or 600)
    rows, size, left_out = [], 0, 0
    shapes, darker = paths["shapes"], False
    for n, (kind, color, weight, flat, closed) in enumerate(shapes):
        if len(flat) < 4 or not re.fullmatch(r"#[0-9a-fA-F]{6}", str(color)):
            continue
        if kind == "f" and any(x[0] == "s" and x[3] == flat for x in shapes[n + 1:n + 3]):
            kind = "h"                                    # die eigene Kontur kommt ohnehin gleich danach
        pen = pen_colour(color)
        darker |= pen != color
        row = f"{kind if kind in 'fh' else 'g' if closed else 's'} {pen} {float(weight):g} " + \
              " ".join(f"{float(v):.4g}" if abs(float(v)) < 1000 else f"{float(v):.1f}" for v in flat)
        size += len(row) + 1
        if size > MAX_CHARS:
            left_out += 1
            continue
        rows.append(row)
    landscape = ", landscape=True" if w > h else ""
    source = f'''"""{title}"""
# Die Linien stammen aus {origin}, genau so, wie sie gezeichnet wurden (Vektoren, keine Näherung).
# Jede Zeile in FORMEN: Art (s = Linie, g = geschlossen, f = Fläche, h = Fläche mit eigener Kontur), Farbe, Strichstärke, dann x und y im Wechsel.
size("A4"{landscape})
RAND = param("Rand (mm)", 15, 5, 50)
STIFT = param("Strichstärke (mm)", 0.35, 0.1, 2.0)
FLAECHEN = param("Flächen", "Umriss", ["Umriss", "Schraffur", "weglassen"])
ABSTAND = param("Schraffur-Abstand (mm)", 1.2, 0.4, 5.0)
BREIT, HOCH = {_n(w)}, {_n(h)}

FORMEN = """
{chr(10).join(rows)}
"""

background("#fdfcf8")
no_fill()
stroke_weight(STIFT)
k = min((width - 2 * RAND) / BREIT, (height - 2 * RAND) / HOCH)
links, oben = (width - BREIT * k) / 2, (height - HOCH * k) / 2

for zeile in FORMEN.strip().splitlines():
    art, farbe, _, *zahlen = zeile.split()
    werte = [float(z) for z in zahlen]
    punkte = [(links + x * k, oben + y * k) for x, y in zip(werte[::2], werte[1::2])]
    stroke(farbe)
    if art in "fh":
        if FLAECHEN == "Schraffur":
            fill_lines(punkte, "schraffur", ABSTAND)
    if art in "sg" or art == "f" and FLAECHEN == "Umriss":
        begin_shape()
        for x, y in punkte:
            vertex(x, y)
        end_shape(CLOSE) if art != "s" else end_shape()

trim(RAND)  # was über den Rand geht, wird abgeschnitten
'''
    note = f"Echte Linien aus {origin}, auf A4 in Millimetern. Ein Regler macht aus Flächen Umrisse oder Schraffuren."
    if darker:
        note += " Sehr helle Farben sind dunkler, damit man sie auf weißem Papier sieht."
    if left_out:
        note += f" {left_out} Formen haben nicht mehr Platz gehabt, das Bild war sehr dicht."
    return {"source": source, "note": note}


def from_grid(grid: dict, title: str) -> str:
    """Darkness rows ("0" light … "z" dark, base 36) → waves whose height follows the darkness."""
    rows = [re.sub(r"[^0-9a-z]", "0", str(r)) for r in grid["rows"]][:240]
    w, h = float(grid.get("w") or 1), float(grid.get("h") or 1)
    landscape = ", landscape=True" if w > h else ""
    return f'''"""{title}"""
# Näherung: Das Vorbild besteht aus Bildpunkten. Hier schwingen waagrechte Linien umso stärker, je dunkler es dort ist.
size("A4"{landscape})
RAND = param("Rand (mm)", 15, 5, 50)
ABSTAND = param("Zeilenabstand (mm)", 2.4, 1.0, 8.0)
WELLE = param("Wellenlänge (mm)", 1.6, 0.8, 6.0)
KONTRAST = param("Kontrast", 1.2, 0.4, 3.0)
NEGATIV = param("Umkehren", False)
FARBE = param("Stift", "#1d2b4f")
SEITEN = {_n(w)} / {_n(h)}

# Helligkeiten des Bildes, Zeile für Zeile: 0 = hell … z = dunkel
BILD = """
{chr(10).join(rows)}
"""

background("#fdfcf8")
no_fill()
stroke(FARBE)
stroke_weight(0.35)
zeilen = [[int(z, 36) / 35 for z in zeile] for zeile in BILD.split()]


def dunkel(u, v):
    """Dunkelheit an der Stelle u, v (0 bis 1), weich zwischen den Bildpunkten."""
    x, y = u * (len(zeilen[0]) - 1), v * (len(zeilen) - 1)
    i, j = min(int(x), len(zeilen[0]) - 2), min(int(y), len(zeilen) - 2)
    a = lerp(zeilen[j][i], zeilen[j][i + 1], x - i)
    b = lerp(zeilen[j + 1][i], zeilen[j + 1][i + 1], x - i)
    d = lerp(a, b, y - j)
    return min(1, (1 - d if NEGATIV else d) ** (1 / KONTRAST))


breit = min(width - 2 * RAND, (height - 2 * RAND) * SEITEN)
hoch = breit / SEITEN
links, oben = (width - breit) / 2, (height - hoch) / 2
anzahl = int(hoch / ABSTAND)
schritte = int(breit / (WELLE / 6))
for n in range(anzahl):
    y = oben + (n + 0.5) * hoch / anzahl
    begin_shape()
    for s in range(schritte + 1):
        i = s if n % 2 == 0 else schritte - s  # hin und zurück spart Wege mit gehobenem Stift
        u = i / schritte
        h = dunkel(u, (n + 0.5) / anzahl) * ABSTAND * 0.48
        vertex(links + u * breit, y + sin(u * breit / WELLE * TWO_PI) * h)
    end_shape()
'''
