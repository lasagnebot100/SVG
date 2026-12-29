"""Files for laser cutters and cutting plotters: every line knows whether it is cut, scored or engraved.

The colour of a line decides, as is usual for laser software: red = cut, blue = score, everything else is
marked lightly; filled areas are engraved. The order is engrave, score, cut – and inner cuts come before
outer ones, because a part that has fallen out can no longer be worked on precisely.
"""
from __future__ import annotations

import html
import math
from dataclasses import dataclass, field

from ..core import Drawing
from ..optimize import merge_paths, sort_paths
from ..svg import _fmt
from .color import Gradient, to_color
from .core import Sketch
from .export import MM_PER_PX, _place_text
from .flatten import flatten

OPS = {"gravieren": "#000000", "ritzen": "#0000ff", "schneiden": "#ff0000"}
HAIRLINE = 0.025         # mm; thin enough to be recognised as a cutting line ("hairline", 0.001 inch)


@dataclass
class LaserPlan:
    width: float
    height: float
    areas: list = field(default_factory=list)      # engraved: [[ring, …], …], even-odd, mm
    marks: list = field(default_factory=list)      # scored: polylines
    cuts: list = field(default_factory=list)       # cut: polylines, closed ones end where they start
    title: str = "plotart"

    def stats(self) -> dict:
        def length(ps):
            return round(sum(math.dist(a, b) for p in ps for a, b in zip(p, p[1:])), 1)
        return {"areas": len(self.areas), "marks": len(self.marks), "cuts": len(self.cuts),
                "mark_mm": length(self.marks), "cut_mm": length(self.cuts),
                "width": round(self.width, 2), "height": round(self.height, 2)}


def _closed(p) -> bool:
    return len(p) > 3 and math.dist(p[0], p[-1]) < 1e-6


def _area(p) -> float:
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:]))) / 2


def without_doubles(paths, tol: float = 0.01) -> list:
    """Drop segments that another path already contains (neighbouring tiles share edges)."""
    seen, out = set(), []
    for p in paths:
        cur = []
        for a, b in zip(p, p[1:]):
            ka, kb = ((round(q[0] / tol), round(q[1] / tol)) for q in (a, b))
            if ka == kb:
                continue
            key = (ka, kb) if ka <= kb else (kb, ka)
            if key in seen:
                if len(cur) > 1:
                    out.append(cur)
                cur = []
                continue
            seen.add(key)
            cur = cur or [a]
            cur.append(b)
        if len(cur) > 1:
            out.append(cur)
    return out


def inner_first(paths) -> list:
    """Open cuts, then closed ones from small to large: what lies inside another part is always smaller."""
    return sort_paths([p for p in paths if not _closed(p)]) + sorted((p for p in paths if _closed(p)), key=_area)


def _kerf(paths, kerf: float) -> list:
    """Move closed cuts by half the width of the beam: parts get larger, holes smaller."""
    from .geometry2d import offset, rings_of, to_geometry
    closed = [p for p in paths if _closed(p)]
    out = [p for p in paths if not _closed(p)]
    geoms = [to_geometry(p[:-1]) for p in closed]
    for i, p in enumerate(closed):
        inner = geoms[i].representative_point() if not geoms[i].is_empty else None
        depth = sum(1 for j, g in enumerate(geoms) if j != i and inner is not None
                    and g.area > geoms[i].area and g.contains(inner))
        for pts, c in rings_of(offset(geoms[i], kerf / 2 if depth % 2 == 0 else -kerf / 2, "mitre")):
            if c and len(pts) >= 3:
                out.append(pts + [pts[0]])
    return out


def _colors(value) -> set[str]:
    if value is None:
        return set()
    return {to_color((c,)).hex for c in ([value] if isinstance(value, str) else value)}


def plan_laser(sk: Sketch, cut="#ff0000", score="#0000ff", cut_all: bool = False, engrave: bool = True,
               kerf: float = 0.0, text_font: str = "sans", title: str = "plotart") -> LaserPlan:
    """Sort the sketch into engrave / score / cut. kerf = width of the beam in mm (needs shapely)."""
    if not 0 <= kerf <= 5:
        raise ValueError("Die Schnittbreite (kerf) muss zwischen 0 und 5 mm liegen")
    f = 1.0 if sk.unit == "mm" else MM_PER_PX
    plan = LaserPlan(sk.width * f, sk.height * f, title=title)
    cut, score = _colors(cut), _colors(score)
    for it in sk.items:
        if it.kind in ("background", "image"):
            continue
        st = it.style
        fill = st.fill.average() if isinstance(st.fill, Gradient) else st.fill
        line = st.stroke.average() if isinstance(st.stroke, Gradient) else st.stroke
        fill = fill if fill is not None and fill.a > 0 else None
        line = line if line is not None and line.a > 0 and st.weight > 0 else None
        if it.kind == "text":
            if fill is not None:
                (plan.cuts if fill.hex in cut else plan.marks).extend(_place_text(it, f, text_font))
            continue
        subs = [(pts, c) for pts, c in flatten(it, sk.width, sk.height, tol=0.02 / f, scale=f) if len(pts) > 1]
        rings = [pts + [pts[0]] for pts, _ in subs if len(pts) > 2]
        paths = [pts + [pts[0]] if c else pts for pts, c in subs]
        white = fill is not None and min(fill.r, fill.g, fill.b) > 250      # white means: leave the material alone
        if fill is not None and fill.hex in cut:
            plan.cuts += rings
        elif fill is not None and engrave and not white and rings:
            plan.areas.append(rings)
        if line is not None:
            if line.hex in cut or (cut_all and line.hex not in score):
                plan.cuts += paths
            else:
                plan.marks += paths
        elif cut_all and fill is not None and fill.hex not in cut:
            plan.cuts += rings
    plan.marks = sort_paths(merge_paths(without_doubles(plan.marks), 0.02))
    plan.cuts = _kerf(plan.cuts, kerf) if kerf > 0 else merge_paths(without_doubles(plan.cuts), 0.02)
    plan.cuts = inner_first(plan.cuts)
    return plan


def _d(p) -> str:
    pts = p[:-1] if _closed(p) else p
    return "M" + "L".join(f"{x:.3f} {y:.3f}" for x, y in pts) + ("Z" if _closed(p) else "")


def _svg_head(w, h, title) -> list[str]:
    return ['<?xml version="1.0" encoding="UTF-8"?>',
            '<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
            f'width="{_fmt(w)}mm" height="{_fmt(h)}mm" viewBox="0 0 {_fmt(w)} {_fmt(h)}">',
            f"<title>{html.escape(title)}</title>"]


def laser_svg(plan: LaserPlan) -> str:
    """SVG in mm with one layer per operation: black areas, blue and red hairlines."""
    out = _svg_head(plan.width, plan.height, plan.title)

    def layer(name, attrs, items):
        if items:
            out.append(f'<g inkscape:groupmode="layer" inkscape:label="{name}" id="{name}" {attrs}>')
            out.extend(items)
            out.append("</g>")
    line = f'fill="none" stroke-width="{HAIRLINE}" stroke='
    layer("gravieren", f'fill="{OPS["gravieren"]}" fill-rule="evenodd" stroke="none"',
          [f'<path d="{"".join(_d(r) for r in rings)}"/>' for rings in plan.areas])
    layer("ritzen", f'{line}"{OPS["ritzen"]}"', [f'<path d="{_d(p)}"/>' for p in plan.marks])
    layer("schneiden", f'{line}"{OPS["schneiden"]}"', [f'<path d="{_d(p)}"/>' for p in plan.cuts])
    return "\n".join(out + ["</svg>"])


def laser_drawing(plan: LaserPlan, line_distance: float = 0.15) -> tuple[Drawing, dict]:
    """(Drawing, {layer number: name}) for controlling a GRBL laser; areas become close parallel lines."""
    from .fills import fill_paths
    if not 0.02 <= line_distance <= 5:
        raise ValueError("Der Linienabstand beim Gravieren muss zwischen 0,02 und 5 mm liegen")
    d = Drawing(plan.width, plan.height, margin=0, pen_width=line_distance)
    d.colors = {i + 1: c for i, c in enumerate(OPS.values())}
    for rings in plan.areas:
        for p in fill_paths([r[:-1] for r in rings], "schraffur", line_distance, 0.0):
            d.add(p, 1)
    for p in plan.marks:
        d.add(p, 2)
    for p in plan.cuts:
        d.add(p, 3)
    d.clip_to_box()
    if 1 in d.layers:
        d.layers[1] = sort_paths(d.layers[1])
    return d, {i + 1: name for i, name in enumerate(OPS)}


# ---------------------------------------------------------------------------- cutting plotter
def cutter_svg(sk: Sketch, weld: bool = True, mirror: bool = False, title: str = "plotart") -> tuple[str, dict]:
    """Contours for a cutting plotter (Cricut, Silhouette, Brother …): one layer per colour of foil.

    weld: shapes of one colour that overlap become one contour (needs shapely). mirror: for iron-on foil.
    """
    f = 1.0 if sk.unit == "mm" else MM_PER_PX
    w, h = sk.width * f, sk.height * f
    areas: dict[str, list] = {}
    lines: dict[str, list] = {}
    for it in sk.items:
        if it.kind in ("background", "image", "text"):
            continue
        st = it.style
        subs = [(pts, c) for pts, c in flatten(it, sk.width, sk.height, tol=0.02 / f, scale=f) if len(pts) > 1]
        paint = st.fill if st.fill is not None else st.stroke
        paint = paint.average() if isinstance(paint, Gradient) else paint
        if paint is None or paint.a <= 0:
            continue
        rings = [pts for pts, _ in subs if len(pts) > 2]
        if st.fill is not None and rings:
            areas.setdefault(paint.hex, []).append(rings)
        elif st.fill is None:
            lines.setdefault(paint.hex, []).extend(pts + [pts[0]] if c else pts for pts, c in subs)
    out, count, total = _svg_head(w, h, title), 0, 0.0
    if mirror:
        out.append(f'<g transform="translate({_fmt(w)} 0) scale(-1 1)">')
    colors = list(dict.fromkeys([*areas, *lines]))
    for color in colors:
        paths = list(lines.get(color, []))
        if color in areas and weld:
            from .geometry2d import rings_of, union
            paths += [pts + [pts[0]] for pts, c in rings_of(union(*areas[color])) if c and len(pts) > 2]
        else:
            paths += [r + [r[0]] for rings in areas.get(color, []) for r in rings]
        paths = inner_first(without_doubles(paths))
        count += len(paths)
        total += sum(math.dist(a, b) for p in paths for a, b in zip(p, p[1:]))
        out.append(f'<g inkscape:groupmode="layer" inkscape:label="Folie {color}" id="folie-{color[1:]}" '
                   f'fill="none" stroke="{color}" stroke-width="{HAIRLINE}">')
        out += [f'<path d="{_d(p)}"/>' for p in paths] + ["</g>"]
    if mirror:
        out.append("</g>")
    return "\n".join(out + ["</svg>"]), {"colors": colors, "paths": count, "cut_mm": round(total, 1),
                                          "width": round(w, 2), "height": round(h, 2)}
