"""SVG with named layers and numbered shapes, for Inkscape, Illustrator, Affinity and Figma.

Inkscape shows the groups as layers. The other programs show them as groups under the same name, because
SVG itself has no layers. The numbers ("form12") are what brings changes back into the sketch, see edits.py.
"""
from __future__ import annotations

import re
import unicodedata

from .color import Color, Gradient
from .core import Sketch, SketchError
from .flatten import flatten
from .layers import runs
from .render_svg import render_svg

MAX_LAYERS = 40
GRID = 48                    # raster for "do these shapes touch?"


def _mask(item, w: float, h: float) -> int:
    """The bounding box of an item (with its stroke) as bits of a coarse grid."""
    if item.kind in ("background", "text", "image"):
        if item.kind == "background":
            return (1 << GRID * GRID) - 1
        from .core import IDENTITY, mat_apply
        d, m = item.data, item.matrix or IDENTITY
        if item.kind == "image":
            pts = [mat_apply(m, d["x"] + a * d["w"], d["y"] + b * d["h"]) for a in (0, 1) for b in (0, 1)]
        else:
            ww, hh = len(d["s"]) * item.style.text_size, item.style.text_size * 1.5      # generous, any alignment
            pts = [mat_apply(m, d["x"] + a * ww, d["y"] + b * hh) for a in (-1, 1) for b in (-1, 1)]
    else:
        pts = [p for sub, _ in flatten(item, w, h, tol=1.0) for p in sub]
    if not pts:
        return 0
    pad = item.style.weight if item.style.stroke is not None else 0
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    clamp = lambda v: max(0, min(GRID - 1, int(v)))   # noqa: E731
    x0, x1 = clamp((min(xs) - pad) / w * GRID), clamp((max(xs) + pad) / w * GRID)
    y0, y1 = clamp((min(ys) - pad) / h * GRID), clamp((max(ys) + pad) / h * GRID)
    row = ((1 << (x1 - x0 + 1)) - 1) << x0
    out = 0
    for y in range(y0, y1 + 1):
        out |= row << (y * GRID)
    return out


def _name_of(item) -> str:
    named = getattr(item, "layer", None)
    if named:
        return str(named)
    if item.kind == "background":
        return "Hintergrund"
    if item.kind == "text":
        return "Text"
    if item.kind == "image":
        return "Bilder"
    st = item.style
    stroke = st.stroke if st.weight > 0 else None
    paint, what = (st.fill, "Flächen") if st.fill is not None else (stroke, "Linien")
    if isinstance(paint, Gradient):
        return f"{what} Verlauf"
    return f"{what} {paint.hex}" if isinstance(paint, Color) else "Unsichtbar"


def split_layers(items, w: float, h: float) -> list[tuple[str, list[int]]]:
    """[(name, [item numbers])] from back to front. A shape only joins an earlier layer if nothing in between
    lies over it, so the picture stays exactly the same."""
    layers: list[list] = []                    # [name, numbers, mask]
    for i, it in enumerate(items):
        # a layer("…") of the sketch never mixes with a group that only happens to have the same name
        name, mask = (_name_of(it), it.layer is not None), _mask(it, w, h)
        above = 0
        for layer in reversed(layers):
            if layer[0] == name:
                layer[1].append(i)
                layer[2] |= mask
                break
            above |= layer[2]
            if above & mask:
                layers.append([name, [i], mask])
                break
        else:
            layers.append([name, [i], mask])
        if len(layers) > MAX_LAYERS:           # too interwoven: order matters more than tidy layers
            first = [0] if items and items[0].kind == "background" else []
            rest = list(range(len(first), len(items)))
            if any(it.layer is not None for it in items):      # those of the sketch stay, with opacity and blending
                numbers = iter(range(len(items)))
                layers = [[(str(lay or "Zeichnung"), lay is not None), [next(numbers) for _ in members], 0]
                          for lay, members in runs(items)]
                break
            return [("Hintergrund", first), ("Zeichnung", rest)] if first else [("Zeichnung", rest)]
    seen: dict[str, int] = {}
    out = []
    for (name, _own), numbers, _mask_ in layers:
        seen[name] = seen.get(name, 0) + 1
        out.append((name if seen[name] == 1 else f"{name} ({seen[name]})", numbers))
    return out


def _slug(name: str) -> str:
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss"), ("Ä", "Ae"), ("Ö", "Oe"), ("Ü", "Ue")):
        name = name.replace(a, b)
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    name = re.sub(r"[^A-Za-z0-9]+", "-", name).strip("-") or "Ebene"
    return name if name[0].isalpha() else "Ebene-" + name


def layered_svg(sk: Sketch, meta: dict | None = None) -> str:
    items = sk.items
    tagged = any(it.tag is not None for it in items)
    if tagged and any(it.tag is None for it in items):
        raise SketchError("apply_edits() muss die letzte Zeile der Skizze sein: Danach wurde noch etwas gezeichnet.")
    layers, used = [], set()
    for name, numbers in split_layers(items, sk.width, sk.height):
        base = gid = _slug(name)
        n = 2
        while gid in used or re.fullmatch(r"form\w*", gid):
            gid, n = f"{base}-{n}", n + 1
        used.add(gid)
        layers.append((name, gid, [(items[i], f"form{items[i].tag if tagged else i}") for i in numbers]))
    return render_svg(sk, meta, layers=layers)
