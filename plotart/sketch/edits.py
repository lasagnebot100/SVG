"""Changes made in Inkscape, Illustrator, Affinity or Figma, brought back into a sketch.

    diff(before, after)   two SVG files → the changes as plain data (JSON)
    merge(old, new)       a second round of changes on top of the first
    apply(items, edits)   the changes on the drawing of the sketch, whatever its sliders say

Shapes are recognised by their id ("form12" = the 13th thing the sketch draws). A moved shape is stored as a
movement and not as new points. So it stays moved when a slider changes it.

    {"version": 1, "canvas": [w, h],
     "shapes": {"12": {"matrix": [a, b, c, d, e, f], "fill": "#rrggbbaa" | null, "stroke": …, "weight": 2,
                       "paths": [[closed, [x, y, …]], …], "text": "…", "delete": true}},
     "added": [{"name": "n0", "after": "12" | null, "paths": …, "fill": …, "stroke": …, "weight": …}],
     "order": ["3", "1", …]}            only if shapes were brought to the front or back
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import replace

from .core import IDENTITY, Item, SketchError, Style, mat_mul
from .svgimport import SvgDrawing, SvgMark, _apply as map_points, parse_svg

VERSION = 1
SEGMENTS = 24
_FORM = re.compile(r"^form(\d+|n\d+)$")
_KEYS = {"matrix", "fill", "stroke", "weight", "paths", "text", "delete"}


# ----------------------------------------------------------------------- compare two files
def _hex(c) -> str | None:
    if c is None:
        return None
    r, g, b, a = c.rgba
    return f"#{int(r):02x}{int(g):02x}{int(b):02x}" + (f"{int(a):02x}" if a < 255 else "")


def _same_color(a, b) -> bool:
    if a is None or b is None:
        return a is b
    return all(abs(x - y) <= 2 for x, y in zip(a.rgba, b.rgba))


def _solve3(m, v):
    d = (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
         + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))
    if abs(d) < 1e-9 * max(1e-9, abs(m[0][0] * m[1][1] * m[2][2])):
        return None
    out = []
    for i in range(3):
        c = [list(r) for r in m]
        for j in range(3):
            c[j][i] = v[j]
        out.append((c[0][0] * (c[1][1] * c[2][2] - c[1][2] * c[2][1]) - c[0][1] * (c[1][0] * c[2][2] - c[1][2] * c[2][0])
                    + c[0][2] * (c[1][0] * c[2][1] - c[1][1] * c[2][0])) / d)
    return out


def _error(m, a, b) -> float:
    return max(math.dist(p, q) for p, q in zip(map_points(m, a), b))


def fit(a: list, b: list, tol: float):
    """The matrix that takes the points a to b, or None. Tries the simplest movement first."""
    n = len(a)
    ax, ay = sum(p[0] for p in a) / n, sum(p[1] for p in a) / n
    bx, by = sum(p[0] for p in b) / n, sum(p[1] for p in b) / n
    m = (1.0, 0.0, 0.0, 1.0, bx - ax, by - ay)
    if _error(m, a, b) <= tol:
        return m
    A, B = [(x - ax, y - ay) for x, y in a], [(x - bx, y - by) for x, y in b]
    s = sum(x * x + y * y for x, y in A)
    if s > 0:                                            # turned and scaled evenly
        c = sum(x * u + y * v for (x, y), (u, v) in zip(A, B)) / s
        d = sum(x * v - y * u for (x, y), (u, v) in zip(A, B)) / s
        m = (c, d, -d, c, bx - c * ax + d * ay, by - d * ax - c * ay)
        if _error(m, a, b) <= tol:
            return m
    xx, xy, yy = sum(x * x for x, _ in A), sum(x * y for x, y in A), sum(y * y for _, y in A)
    M = [[xx, xy, 0.0], [xy, yy, 0.0], [0.0, 0.0, float(n)]]
    p = _solve3(M, [sum(x * u for (x, _), (u, _v) in zip(A, B)), sum(y * u for (_, y), (u, _v) in zip(A, B)), 0.0])
    q = _solve3(M, [sum(x * v for (x, _), (_u, v) in zip(A, B)), sum(y * v for (_, y), (_u, v) in zip(A, B)), 0.0])
    if p is None or q is None:
        return None
    m = (p[0], q[0], p[1], q[1], bx - p[0] * ax - p[1] * ay, by - q[0] * ax - q[1] * ay)
    return m if _error(m, a, b) <= tol else None


def _box(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _near_line(p, pts_list, tol) -> bool:
    for pts, closed in pts_list:
        prev = pts[-1] if closed else pts[0]
        for q in pts:
            dx, dy = q[0] - prev[0], q[1] - prev[1]
            ll = dx * dx + dy * dy
            t = max(0.0, min(1.0, ((p[0] - prev[0]) * dx + (p[1] - prev[1]) * dy) / ll)) if ll else 0.0
            if math.hypot(p[0] - prev[0] - t * dx, p[1] - prev[1] - t * dy) <= tol:
                return True
            prev = q
    return False


def _movement(old: list, new: list, tol: float):
    """Matrix from one shape to the other, or None if its outline was really changed.

    Programs like to rewrite shapes (a circle becomes a path with other points), so with different point
    counts the outlines are compared: same after stretching one box onto the other?"""
    a, b = [p for s, _ in old for p in s], [p for s, _ in new for p in s]
    if len(a) == len(b) and [len(s) for s, _ in old] == [len(s) for s, _ in new]:
        m = fit(a, b, tol)
        if m is not None:
            return m
    if len(old) != len(new):
        return None
    ba, bb = _box(a), _box(b)
    sx = (bb[2] - bb[0]) / (ba[2] - ba[0]) if ba[2] - ba[0] > tol else 1.0
    sy = (bb[3] - bb[1]) / (ba[3] - ba[1]) if ba[3] - ba[1] > tol else 1.0
    if sx <= 0 or sy <= 0:
        return None
    if abs(sx - 1) < 2e-3 and abs(sy - 1) < 2e-3:
        sx = sy = 1.0
    m = (sx, 0.0, 0.0, sy, bb[0] - ba[0] * sx, bb[1] - ba[1] * sy)
    moved = [(map_points(m, s), c) for s, c in old]
    step = max(1, len(b) // 200), max(1, len(a) // 200)
    if all(_near_line(p, moved, tol * 3) for p in b[::step[0]]) and \
            all(_near_line(p, new, tol * 3) for p in [q for s, _ in moved for q in s][::step[1]]):
        return m
    return None


def _is_still(m, size: float, tol: float) -> bool:
    return max(math.dist(p, q) for p, q in zip(((0, 0), (size, 0), (0, size)),
                                                map_points(m, ((0, 0), (size, 0), (0, size))))) <= tol


def _paths(shape) -> list:
    return [[bool(c), [round(v, 3) for p in pts for v in p]] for pts, c in shape.paths]


def _named(d: SvgDrawing) -> tuple[dict, list]:
    """{form id: element}, [(element, form id or None)] from back to front. Copies keep their id in some
    programs; only the first one is the original."""
    known, order = {}, []
    for el in d.order:
        m = _FORM.match(el.id)
        key = m.group(1) if m and m.group(1) not in known else None
        if key is not None:
            known[key] = el
        order.append((el, key))
    return known, order


def _scaled(d: SvgDrawing, w: float, h: float) -> SvgDrawing:
    """Programs change the unit of the file (Illustrator: points). The canvas is still the same canvas."""
    k = w / d.width if d.width else 1.0
    if abs(k - 1) < 1e-9:
        return d
    m = (k, 0, 0, k, 0, 0)
    for el in d.order:
        if isinstance(el, SvgMark):
            el.matrix = mat_mul(m, el.matrix)
        else:
            el.paths = [(map_points(m, pts), c) for pts, c in el.paths]
            el.stroke_width *= k
    return d


def _inverse(m):
    a, b, c, d, e, f = m
    det = a * d - b * c
    if abs(det) < 1e-12:
        return None
    return (d / det, -b / det, -c / det, a / det, (c * f - d * e) / det, (b * e - a * f) / det)


def diff(before: str, after: str) -> dict:
    """What somebody changed between the file plotart wrote and the file as it is now."""
    old = parse_svg(before, SEGMENTS)
    w, h = old.width, old.height
    raw = parse_svg(after, SEGMENTS)
    if raw.width <= 0 or abs(raw.height / raw.width - h / w) > 0.01 * h / w:
        raise SketchError("Die Zeichenfläche hat jetzt ein anderes Seitenverhältnis. Bitte die ganze Zeichenfläche "
                          "speichern oder exportieren, nicht nur die Auswahl.")
    new = _scaled(raw, w, h)
    size = max(w, h)
    tol = size / 4000
    a, a_order = _named(old)
    b, b_order = _named(new)
    if a and not b and b_order:
        # every name got lost: whatever is still in its place is the same shape, the rest is new
        b, b_order = _by_place(a, b_order, tol)
    shapes, added, skipped = {}, [], 0
    for key, o in a.items():
        n = b.get(key)
        if n is None:
            shapes[key] = {"delete": True}
            continue
        e: dict = {}
        if isinstance(o, SvgMark) or isinstance(n, SvgMark):
            if type(o) is not type(n):               # a text turned into outlines
                if isinstance(n, SvgMark):
                    skipped += 1
                    continue
                e.update(paths=_paths(n), fill=_hex(n.fill), stroke=_hex(n.stroke), weight=round(n.stroke_width, 4))
                shapes[key] = e
                continue
            inv = _inverse(o.matrix)
            if inv is not None:
                m = mat_mul(n.matrix, inv)
                if not _is_still(m, size, tol * 4):
                    e["matrix"] = [round(v, 6) for v in m]
            if o.kind == "text":
                if o.text != n.text:
                    e["text"] = n.text
                if not n.keep_fill and not o.keep_fill and not _same_color(o.fill, n.fill):
                    e["fill"] = _hex(n.fill)
        else:
            m = _movement(o.paths, n.paths, tol)
            stretched = 1.0
            if m is None:
                e["paths"] = _paths(n)
            elif not _is_still(m, size, tol):
                e["matrix"] = [round(v, 6) for v in m]
                stretched = math.sqrt(abs(m[0] * m[3] - m[1] * m[2])) or 1.0
            for name, keep in (("fill", "keep_fill"), ("stroke", "keep_stroke")):
                if getattr(n, keep):
                    skipped += not getattr(o, keep)      # a new gradient cannot be taken over
                elif getattr(o, keep) or not _same_color(getattr(o, name), getattr(n, name)):
                    e[name] = _hex(getattr(n, name))
            # the matrix scales the line along with the shape; "weight" is the width that is meant on the canvas
            if n.stroke is not None and abs(o.stroke_width * stretched - n.stroke_width) > 0.02 * max(n.stroke_width, 1e-6):
                e["weight"] = round(n.stroke_width, 4)
        if e:
            shapes[key] = e
    last = None
    for el, key in b_order:
        if key is not None and key in a:
            last = key
        elif isinstance(el, SvgMark):
            skipped += 1                                  # texts and pictures of other programs stay there
        else:
            added.append({"name": f"n{len(added)}", "after": last, "paths": _paths(el), "fill": _hex(el.fill),
                          "stroke": _hex(el.stroke), "weight": round(el.stroke_width, 4)})
    out = {"version": VERSION, "canvas": [w, h], "shapes": shapes, "added": added}
    now = [k for _, k in b_order if k in a]
    if now != [k for _, k in a_order if k in b]:
        out["order"] = now
    if skipped:
        out["skipped"] = skipped
    return out


def _by_place(a: dict, order: list, tol: float):
    boxes: dict = {}
    for key, o in a.items():
        if not isinstance(o, SvgMark):
            boxes.setdefault(len(o.paths), []).append((key, _box([p for s, _ in o.paths for p in s]), o))
    known, out = {}, []
    for el, _ in order:
        found = None
        if not isinstance(el, SvgMark):
            bb = _box([p for s, _ in el.paths for p in s])
            for key, ba, o in boxes.get(len(el.paths), []):
                if key not in known and max(abs(x - y) for x, y in zip(ba, bb)) <= tol * 3 and \
                        _movement(o.paths, el.paths, tol) is not None:
                    found = key
                    break
        if found is not None:
            known[found] = el
        out.append((el, found))
    return known, out


def is_empty(e: dict) -> bool:
    return not (e.get("shapes") or e.get("added") or e.get("order"))


def summary(e: dict) -> str:
    """„3 verschoben, 1 gelöscht, 2 neu“"""
    s = list(e.get("shapes", {}).values())
    n = [(sum("matrix" in x for x in s), "verschoben oder gedreht"),
         (sum("paths" in x for x in s), "umgeformt"),
         (sum(bool({"fill", "stroke", "weight"} & set(x)) and "paths" not in x for x in s), "umgefärbt"),
         (sum("text" in x for x in s), "Texte geändert"), (sum(bool(x.get("delete")) for x in s), "gelöscht"),
         (len(e.get("added") or []), "neu")]
    parts = [f"{k} {name}" for k, name in n if k]
    if e.get("order"):
        parts.append("Reihenfolge geändert")
    return ", ".join(parts) or "keine Änderungen"


# ----------------------------------------------------------------------- a second round
def _merge_one(old: dict, new: dict) -> dict:
    if new.get("delete"):
        return {"delete": True}
    out = {**old, **{k: v for k, v in new.items() if k != "matrix"}}
    if "paths" in new:
        out.pop("matrix", None)
    elif "matrix" in new:
        out["matrix"] = [round(v, 6) for v in mat_mul(new["matrix"], old.get("matrix") or IDENTITY)]
        if "weight" in old and "weight" not in new:       # the width on the canvas grew along
            m = new["matrix"]
            out["weight"] = round(old["weight"] * (math.sqrt(abs(m[0] * m[3] - m[1] * m[2])) or 1.0), 4)
    return out


def merge(old: dict | None, new: dict) -> dict:
    """`new` was made on a drawing that already had the changes `old`."""
    if not old:
        return new
    shapes = dict(old.get("shapes") or {})
    added = [dict(a) for a in old.get("added") or []]
    index = {a["name"]: a for a in added}
    for key, e in new["shapes"].items():
        if key not in index:
            shapes[key] = _merge_one(shapes.get(key) or {}, e)
            continue
        a = index[key]                                    # a shape added in an earlier round: change it directly
        if e.get("delete"):
            added.remove(a)
            continue
        if "matrix" in e:
            m = e["matrix"]
            a["paths"] = [[c, [round(v, 3) for p in map_points(m, list(zip(xy[::2], xy[1::2]))) for v in p]]
                          for c, xy in a["paths"]]
            a["weight"] = round(a["weight"] * (math.sqrt(abs(m[0] * m[3] - m[1] * m[2])) or 1.0), 4)
        a.update({k: v for k, v in e.items() if k in ("paths", "fill", "stroke", "weight")})
    free = 1 + max((int(a["name"][1:]) for a in old.get("added") or []), default=-1)
    gone = {a["name"] for a in old.get("added") or []} - {a["name"] for a in added}
    for i, a in enumerate(new["added"]):
        added.append({**a, "name": f"n{free + i}", "after": None if a["after"] in gone else a["after"]})
    out = {"version": VERSION, "canvas": new["canvas"], "shapes": shapes, "added": added}
    if new.get("order") or old.get("order"):
        out["order"] = new.get("order") or old["order"]
    return out


# ----------------------------------------------------------------------- on the drawing
def check(e) -> dict:
    """The file may have been edited by hand: complain clearly instead of failing somewhere in a renderer."""
    def numbers(v, n=None):
        return isinstance(v, list) and (n is None or len(v) == n) and \
            all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in v)

    def paths(v):
        return isinstance(v, list) and all(isinstance(p, list) and len(p) == 2 and numbers(p[1]) and len(p[1]) % 2 == 0
                                           for p in v)
    ok = isinstance(e, dict) and e.get("version") == VERSION and isinstance(e.get("shapes"), dict) \
        and isinstance(e.get("added"), list)
    ok = ok and all(isinstance(s, dict) and set(s) <= _KEYS and ("matrix" not in s or numbers(s["matrix"], 6))
                    and ("paths" not in s or paths(s["paths"])) for s in e["shapes"].values())
    ok = ok and all(isinstance(a, dict) and isinstance(a.get("name"), str) and paths(a.get("paths")) for a in e["added"])
    if not ok:
        raise SketchError("Die Datei mit den Änderungen ist beschädigt oder stammt aus einer anderen Version.")
    return e


def load_edits(file) -> dict:
    if isinstance(file, dict):
        return check(file)
    from .data import read_text
    try:
        return check(json.loads(read_text(file)))
    except ValueError as exc:
        raise SketchError(f"„{file}“ ist keine Datei mit Änderungen: {exc}") from exc


def _color(v):
    from .color import to_color
    return None if v is None else to_color((v,))


def _path_item(paths, style, tag) -> Item:
    subs, closed = [], []
    for c, xy in paths:
        pts = list(zip(xy[::2], xy[1::2]))
        if len(pts) >= 2:
            subs.append([("M", *pts[0])] + [("L", *p) for p in pts[1:]])
            closed.append(bool(c))
    return Item("path", {"subpaths": subs, "closed": closed, "evenodd": len(subs) > 1}, style, None, tag=tag)


def _edited(it: Item, e: dict, tag: str) -> Item:
    st = it.style
    data = it.data
    matrix = it.matrix
    if "fill" in e:
        st = replace(st, fill=_color(e["fill"]))
        if it.kind == "background":
            data = {**data, "paint": st.fill}
    if "stroke" in e:
        st = replace(st, stroke=_color(e["stroke"]))
    if "paths" in e:
        return _path_item(e["paths"], replace(st, weight=float(e.get("weight", st.weight))), tag)
    if "matrix" in e:
        if it.kind == "background":                       # a background fills the canvas; moved, it is a rectangle
            return it
        matrix = mat_mul(e["matrix"], matrix or IDENTITY)
    if "weight" in e:
        k = math.sqrt(abs(matrix[0] * matrix[3] - matrix[1] * matrix[2])) if matrix else 1.0
        st = replace(st, weight=float(e["weight"]) / (k or 1.0))
    if "text" in e and it.kind == "text":
        data = {**data, "s": str(e["text"])}
    return Item(it.kind, data, st, matrix, tag=tag)


def apply(items: list, e: dict, width: float, height: float) -> list:
    """The drawing with all changes. Numbers the sketch no longer draws (a slider made fewer shapes) are skipped."""
    k = width / e["canvas"][0] if e.get("canvas") and e["canvas"][0] else 1.0
    if abs(k - 1) > 1e-6:                                 # the canvas was resized since: scale the changes along
        e = _resized(e, k)
    shapes = e["shapes"]
    out: dict[str, Item] = {}
    for i, it in enumerate(items):
        tag = str(i)
        change = shapes.get(tag) or {}
        if change.get("delete"):
            continue
        out[tag] = _edited(it, change, tag) if change else Item(it.kind, it.data, it.style, it.matrix, tag=tag)
        if getattr(it, "layer", None) is not None:
            out[tag].layer = it.layer
    keys = list(out)
    if e.get("order"):
        rank = {t: i for i, t in enumerate(t for t in e["order"] if t in out)}
        slots = iter(sorted(rank, key=rank.get))          # unknown shapes keep their place
        keys = [next(slots) if t in rank else t for t in keys]
    base = Style(fill=None, stroke=None)
    tail: dict = {}
    for a in e["added"]:
        style = replace(base, fill=_color(a.get("fill")), stroke=_color(a.get("stroke")), weight=float(a.get("weight") or 1))
        out[a["name"]] = _path_item(a["paths"], style, a["name"])
        tail.setdefault(a.get("after"), []).append(a["name"])
    result: list[Item] = []

    def put(tag):
        result.append(out[tag])
        for t in tail.pop(tag, []):
            put(t)
    for t in tail.pop(None, []):
        put(t)
    for t in keys:
        put(t)
    while tail:                                           # the shape below is gone: on top
        for t in tail.pop(next(iter(tail))):
            put(t)
    return result


def _resized(e: dict, k: float) -> dict:
    def one(s):
        s = dict(s)
        if "matrix" in s:
            a, b, c, d, x, y = s["matrix"]
            s["matrix"] = [a, b, c, d, x * k, y * k]
        if "paths" in s:
            s["paths"] = [[c, [v * k for v in xy]] for c, xy in s["paths"]]
        if "weight" in s:
            s["weight"] *= k
        return s
    return {**e, "shapes": {t: one(s) for t, s in e["shapes"].items()}, "added": [one(a) for a in e["added"]]}
