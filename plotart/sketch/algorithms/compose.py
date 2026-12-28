"""Colour theory, arrangements and movement over time – what toxiclibs' colorutils, HYPE and Ani do for Processing.

Colours turn in OKLCH (the round form of OKLab, https://bottosson.github.io/posts/oklab/), so that a harmony keeps
its lightness; colours a screen cannot show lose saturation, never their hue. All written from scratch.
"""
from __future__ import annotations

import math

from ..color import Color, _from_oklab, _oklab, lerp_color, to_color
from ..tools import ease_in, ease_in_out_cubic, ease_out, ease_out_elastic, tool

_HARMONIES = {"analog": (0, 30, -30, 60, -60), "komplementaer": (0, 180), "geteilt": (0, 150, 210),
              "triade": (0, 120, 240), "tetrade": (0, 60, 180, 240), "quadrat": (0, 90, 180, 270)}


def _lch(c):
    L, a, b = _oklab(c)
    return L, math.hypot(a, b), math.atan2(b, a)


def _linear(L, C, h):
    a, b = C * math.cos(h), C * math.sin(h)
    l, m, s = ((L + 0.3963377774 * a + 0.2158037573 * b) ** 3, (L - 0.1055613458 * a - 0.0638541728 * b) ** 3,
               (L - 0.0894841775 * a - 1.2914855480 * b) ** 3)
    return (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
            -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
            -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)


def _from_lch(L, C, h, alpha=1.0):
    L, C = min(max(L, 0.0), 1.0), max(C, 0.0)

    def shown(c):
        return all(-1e-3 <= v <= 1.001 for v in _linear(L, c, h))
    if not shown(C):
        lo, hi = 0.0, C
        for _ in range(16):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if shown(mid) else (lo, mid)
        C = lo
    return Color(*_from_oklab(L, C * math.cos(h), C * math.sin(h)), alpha)


@tool("Farbe & Stil")
def harmony(color, kind="triade", count=5):
    """Farben, die zu einer Farbe passen → Liste. Die Ausgangsfarbe steht vorne.

    kind: "analog" (Nachbarn), "komplementaer", "geteilt" (Komplementär aufgespalten), "triade", "tetrade",
    "quadrat" oder "monochrom" (ein Ton, von dunkel bis hell). Bei mehr Farben, als die Harmonie Töne hat,
    kommen hellere und dunklere Abstufungen dazu.
    """
    base, count = to_color((color,)), max(1, int(count))
    L, C, h = _lch(base)
    if kind == "monochrom":
        steps = [0.25 + 0.67 * i / max(1, count - 2) for i in range(count - 1)]
        return [base] + [_from_lch(v, C * (1 - 0.5 * abs(v - 0.6)), h, base.a) for v in steps]
    if kind not in _HARMONIES:
        raise ValueError(f"harmony(): kind muss {', '.join(map(repr, [*_HARMONIES, 'monochrom']))} sein")
    turns, out = _HARMONIES[kind], [base]
    for i in range(1, count):
        turn, level = turns[i % len(turns)], i // len(turns)
        shift = 0.0 if not level else (0.16 if level % 2 else -0.16) * ((level + 1) // 2)
        if shift and not 0.15 < L + shift < 0.95:
            shift = -shift
        out.append(_from_lch(min(max(L + shift, 0.12), 0.96), C, h + math.radians(turn), base.a))
    return out


@tool("Farbe & Stil", needs_rng=True)
def vary_color(color, hue=10, saturation=0.1, lightness=0.05, rng=None):
    """Zufällige Spielart einer Farbe, wie Blätter an einem Baum. hue: Streuung in Grad, sonst Anteile 0 … 1."""
    c = to_color((color,))
    L, C, h = _lch(c)
    return _from_lch(L + rng.uniform(-lightness, lightness), C * (1 + rng.uniform(-saturation, saturation)),
                     h + math.radians(rng.uniform(-hue, hue)), c.a)


@tool("Farbe & Stil")
def sort_colors(colors, by="helligkeit", reverse=False):
    """Sortiert Farben. by: "helligkeit", "farbton", "saettigung" oder "weg" (jede Farbe neben der ähnlichsten)."""
    cols = [to_color((c,)) for c in colors]
    keys = {"helligkeit": lambda c: _lch(c)[0], "saettigung": lambda c: _lch(c)[1],
            "farbton": lambda c: _lch(c)[2] % math.tau if _lch(c)[1] > 0.02 else -1 + _lch(c)[0]}   # greys first
    if by == "weg":
        rest = sorted(cols, key=keys["helligkeit"])
        out = [rest.pop(0)] if rest else []
        while rest:
            here = _oklab(out[-1])
            out.append(rest.pop(min(range(len(rest)), key=lambda i: math.dist(here, _oklab(rest[i])))))
        return out[::-1] if reverse else out
    if by not in keys:
        raise ValueError('sort_colors(): by muss "helligkeit", "farbton", "saettigung" oder "weg" sein')
    return sorted(cols, key=keys[by], reverse=reverse)


# ---------------------------------------------------------------------------- arrangements
def _heart(t):
    a = t * math.tau
    return 16 * math.sin(a) ** 3 / 17, -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a) - 2.5) / 17


@tool("Werkzeuge")
def arrange(n, kind="raster", x=0, y=0, size=300, shape=None):
    """Ordnet n Dinge an → Liste (x, y, Richtung). (x, y): Mitte, size: halbe Größe.

    kind: "raster", "waben", "kreis", "ringe", "spirale", "sonnenblume", "welle", "herz" oder "form"
    (gleichmäßig auf dem Umriss shape, einer Liste von Punkten; x, y und size gelten dann nicht).
    """
    from .lettering import path_points
    n = int(n)
    if n < 1:
        return []
    if kind == "form":
        if not shape:
            raise ValueError('arrange(): kind="form" braucht shape=[(x, y), …]')
        return path_points(shape, count=n, closed=True)
    if kind == "raster":
        cols = math.ceil(math.sqrt(n))
        rows = math.ceil(n / cols)
        step = 2 * size / max(1, cols - 1)
        return [(x + (i % cols) * step - (cols - 1) * step / 2, y + (i // cols) * step - (rows - 1) * step / 2, 0.0)
                for i in range(n)]
    if kind == "waben":
        cells, r = [(0.0, 0.0, 0.0)], 0
        while len(cells) < n:
            r += 1
            for side in range(6):
                a, b = side * math.pi / 3, (side + 2) * math.pi / 3
                for k in range(r):
                    cells.append((r * math.cos(a) + k * math.cos(b), r * math.sin(a) + k * math.sin(b), a))
        return [(x + u * size / max(r, 1), y + v * size / max(r, 1), a) for u, v, a in cells[:n]]
    if kind == "kreis":
        return [(x + size * math.cos(a), y + size * math.sin(a), a + math.pi / 2)
                for a in (math.tau * i / n - math.pi / 2 for i in range(n))]
    if kind == "ringe":
        rings = max(1, round(math.sqrt(n / 3)))
        total, out = rings * (rings + 1) / 2, []
        for r in range(1, rings + 1):
            m = n - len(out) if r == rings else round(n * r / total)
            out += [(x + size * r / rings * math.cos(a), y + size * r / rings * math.sin(a), a + math.pi / 2)
                    for a in (math.tau * i / max(m, 1) for i in range(m))]
        return out
    if kind == "spirale":
        turns = max(2, math.sqrt(n) / 3)
        line = [(x + size * t * math.cos(math.tau * turns * t), y + size * t * math.sin(math.tau * turns * t))
                for t in (i / 600 for i in range(601))]
        return path_points(line, count=n)
    if kind == "sonnenblume":
        golden = math.pi * (3 - math.sqrt(5))
        return [(x + size * math.sqrt((i + 0.5) / n) * math.cos(i * golden),
                 y + size * math.sqrt((i + 0.5) / n) * math.sin(i * golden), i * golden % math.tau) for i in range(n)]
    if kind == "welle":
        rows = max(1, round(math.sqrt(n / 4)))
        cols, out = math.ceil(n / rows), []
        for i in range(n):
            u, row = (i % cols) / max(1, cols - 1), i // cols
            a = u * math.tau * 1.5 + row * 0.5
            out.append((x + (2 * u - 1) * size, y + ((row + 0.5) / rows * 2 - 1) * size * 0.8 + math.sin(a) * size * 0.12,
                        math.atan(math.cos(a) * 0.12 * math.tau * 0.75)))
        return out
    if kind == "herz":
        line = [(x + u * size, y + v * size) for u, v in (_heart(i / 240) for i in range(240))]
        return path_points(line, count=n, closed=True)
    raise ValueError('arrange(): kind muss "raster", "waben", "kreis", "ringe", "spirale", "sonnenblume", "welle", '
                     '"herz" oder "form" sein')


# ---------------------------------------------------------------------------- movement over time
def _bounce(t):
    for a, b, c in ((1 / 2.75, 0, 0), (2 / 2.75, 1.5 / 2.75, 0.75), (2.5 / 2.75, 2.25 / 2.75, 0.9375)):
        if t < a:
            return 7.5625 * (t - b) ** 2 + c
    return 7.5625 * (t - 2.625 / 2.75) ** 2 + 0.984375


_EASES = {"linear": lambda t: t, "sanft": ease_in_out_cubic, "ein": ease_in, "aus": ease_out, "sprung": _bounce,
          "elastisch": ease_out_elastic, "zurueck": lambda t: 1 + 2.70158 * (t - 1) ** 3 + 1.70158 * (t - 1) ** 2}


def _ease(ease):
    if callable(ease):
        return ease
    if ease not in _EASES:
        raise ValueError(f"Unbekannter Übergang {ease!r}. Möglich: {', '.join(_EASES)} oder eine eigene Funktion")
    return _EASES[ease]


def _blend(a, b, t):
    if isinstance(a, (Color, str)):
        return lerp_color(a, b, min(max(t, 0.0), 1.0), "oklab")
    if isinstance(a, (tuple, list)):
        if len(a) != len(b):
            raise ValueError("keyframes(): alle Werte müssen gleich viele Zahlen haben")
        return tuple(_blend(u, v, t) for u, v in zip(a, b))
    return a + (b - a) * t


@tool("Animation")
def keyframes(t, keys, ease="sanft", loop=False):
    """Wert zur Zeit t zwischen Schlüsselbildern: keyframes(frame_count, [(0, 100), (30, 700), (60, 400)]).

    Werte: Zahlen, Tupel oder Farben. ease: "linear", "sanft", "ein", "aus", "sprung", "elastisch", "zurueck" oder
    eine eigene Funktion. loop=True beginnt nach dem letzten Schlüsselbild von vorne.
    """
    keys = sorted(keys, key=lambda k: k[0])
    if not keys:
        raise ValueError("keyframes(): braucht mindestens ein Schlüsselbild (zeit, wert)")
    first, last = keys[0][0], keys[-1][0]
    if loop and last > first:
        t = first + (t - first) % (last - first)
    f = _ease(ease)
    if t <= first or len(keys) == 1:
        return _blend(keys[0][1], keys[0][1], 0.0)
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t < t1:
            return _blend(a, b, f((t - t0) / (t1 - t0)))
    return _blend(keys[-1][1], keys[-1][1], 0.0)


@tool("Animation")
def stagger(t, i, n, overlap=0.7, ease="sanft"):
    """Versetzter Start: Fortschritt 0 … 1 von Element i aus n, während t von 0 bis 1 läuft.

    overlap: 0 = eines nach dem anderen, 1 = alle zugleich.
    """
    span = 1 / (1 + (max(1, n) - 1) * (1 - min(max(overlap, 0.0), 1.0)))
    start = (1 - span) * (i / (n - 1) if n > 1 else 0.0)
    return _ease(ease)(min(max((t - start) / span, 0.0), 1.0))


@tool("Animation")
def oscillate(t, low=0.0, high=1.0, wave="sinus", phase=0.0):
    """Schwingt zwischen low und high, eine Schwingung je t = 1. wave: "sinus", "dreieck", "saege" oder "rechteck"."""
    u = (t + phase) % 1.0
    shapes = {"sinus": 0.5 - 0.5 * math.cos(math.tau * u), "dreieck": 1 - abs(2 * u - 1), "saege": u,
              "rechteck": float(u >= 0.5)}
    if wave not in shapes:
        raise ValueError('oscillate(): wave muss "sinus", "dreieck", "saege" oder "rechteck" sein')
    return low + (high - low) * shapes[wave]
