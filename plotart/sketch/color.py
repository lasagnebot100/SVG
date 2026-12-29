"""Colours, colour modes, gradients and curated palettes for sketches."""
from __future__ import annotations

import colorsys
import math
from dataclasses import dataclass
from functools import lru_cache

CSS_COLORS = {
    "black": "#000000", "white": "#ffffff", "gray": "#808080", "grey": "#808080",
    "silver": "#c0c0c0", "red": "#ff0000", "crimson": "#dc143c", "tomato": "#ff6347",
    "coral": "#ff7f50", "orange": "#ffa500", "gold": "#ffd700", "yellow": "#ffff00",
    "khaki": "#f0e68c", "olive": "#808000", "lime": "#00ff00", "green": "#008000",
    "forestgreen": "#228b22", "seagreen": "#2e8b57", "teal": "#008080", "cyan": "#00ffff",
    "turquoise": "#40e0d0", "skyblue": "#87ceeb", "steelblue": "#4682b4", "blue": "#0000ff",
    "royalblue": "#4169e1", "navy": "#000080", "indigo": "#4b0082", "purple": "#800080",
    "violet": "#ee82ee", "magenta": "#ff00ff", "pink": "#ffc0cb", "hotpink": "#ff69b4",
    "brown": "#a52a2a", "chocolate": "#d2691e", "tan": "#d2b48c", "beige": "#f5f5dc",
    "ivory": "#fffff0", "linen": "#faf0e6", "salmon": "#fa8072", "maroon": "#800000",
    "slategray": "#708090", "darkslategray": "#2f4f4f", "lightgray": "#d3d3d3",
    "transparent": "#00000000",
}

# Curated palettes (first entry is usually a good background)
PALETTES: dict[str, list[str]] = {
    "kobalt": ["#f4f1ea", "#1f5fbf", "#163a7a", "#7fa6e0", "#0d1b3d"],
    "bauhaus": ["#f2ebdd", "#e63a2e", "#f5b700", "#1d4e9e", "#111111"],
    "sonnenuntergang": ["#2b1d3a", "#f25f5c", "#ffe066", "#f7a072", "#7b2d5b"],
    "risograph": ["#f6f1e7", "#ff48b0", "#0078bf", "#ffe800", "#00a95c"],
    "pastell": ["#fbf8f3", "#f6bd60", "#f28482", "#84a59d", "#f5cac3"],
    "wald": ["#eef0e5", "#2d4a3e", "#5f7f5b", "#a3b18a", "#d4a373"],
    "ozean": ["#e9f1f2", "#05445e", "#189ab4", "#75e6da", "#d4f1f4"],
    "neon": ["#0b0b12", "#ff2e88", "#20e3ff", "#c6ff3d", "#8a5cff"],
    "erde": ["#efe6d8", "#8c5a3c", "#c98b4f", "#4f3b2b", "#a3a380"],
    "terrakotta": ["#f3e9dc", "#c8553d", "#f28f3b", "#588b8b", "#2f2d2e"],
    "nacht": ["#0f1020", "#2c2f5b", "#e0e1f5", "#f2c14e", "#5b6ee1"],
    "mint": ["#f7fff7", "#2ec4b6", "#cbf3f0", "#ff9f1c", "#1a535c"],
    "herbst": ["#f4ede1", "#9e2a2b", "#e09f3e", "#540b0e", "#335c67"],
    "eis": ["#f8fbff", "#bde0fe", "#a2d2ff", "#5a7d9a", "#22333b"],
    "candy": ["#fff5fb", "#ff99c8", "#fcf6bd", "#d0f4de", "#a9def9"],
    "mono": ["#f5f5f2", "#1a1a1a", "#555555", "#999999", "#d0d0d0"],
}

# the user's own palettes (filled per run, see palettes.py)
USER_PALETTES: dict[str, list[str]] = {}


@dataclass(frozen=True)
class Color:
    """RGBA colour; r, g, b in 0–255, a in 0–1."""
    r: float
    g: float
    b: float
    a: float = 1.0

    @property
    def hex(self) -> str:
        r, g, b = self.r, self.g, self.b
        return "#%02x%02x%02x" % (0 if r <= 0 else 255 if r >= 255 else round(r), 0 if g <= 0 else 255 if g >= 255 else round(g),
                                  0 if b <= 0 else 255 if b >= 255 else round(b))

    @property
    def rgba(self) -> tuple[int, int, int, int]:
        r, g, b, a = self.r, self.g, self.b, self.a
        return (0 if r <= 0 else 255 if r >= 255 else round(r), 0 if g <= 0 else 255 if g >= 255 else round(g),
                0 if b <= 0 else 255 if b >= 255 else round(b), 0 if a <= 0 else 255 if a >= 1 else round(a * 255))

    def alpha(self, a: float) -> "Color":
        """Same colour with a new alpha (0–1)."""
        return Color(self.r, self.g, self.b, a)

    def lighter(self, amount: float = 0.2) -> "Color":
        return lerp_color(self, Color(255, 255, 255, self.a), amount)

    def darker(self, amount: float = 0.2) -> "Color":
        return lerp_color(self, Color(0, 0, 0, self.a), amount)

    def __str__(self):
        return self.hex


@lru_cache(maxsize=4096)
def _parse_hex(s: str) -> Color:
    h = s.lstrip("#")
    if len(h) in (3, 4):
        h = "".join(c * 2 for c in h)
    if len(h) not in (6, 8):
        raise ValueError(f"Ungültige Farbe: {s!r}")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
    return Color(r, g, b, a)


def to_color(args, mode: str = "rgb") -> Color:
    """Accepts the many p5-style colour forms:
    gray | gray, alpha | r, g, b | r, g, b, a | '#hex' | '#hex', alpha | 'name' | Color | (r, g, b[, a]).
    In RGB mode alpha is 0–255 (like p5); in HSB mode h 0–360, s/b 0–100, alpha 0–1."""
    if len(args) == 1:
        v = args[0]
        if type(v) is Color or isinstance(v, Color):
            return v
        if isinstance(v, str):
            if v[:1] == "#":
                return _parse_hex(v.strip().lower())
            s = v.strip().lower()
            if s.startswith("#"):
                return _parse_hex(s)
            if s in CSS_COLORS:
                return _parse_hex(CSS_COLORS[s])
            raise ValueError(f"Unbekannte Farbe: {v!r}")
        if isinstance(v, (tuple, list)):
            return to_color(tuple(v), mode)
        args = (v,)
    if len(args) == 2 and isinstance(args[0], (str, Color)):      # p5: fill("#ff0000", 128)
        base = to_color((args[0],), mode)
        return base.alpha(float(args[1]) / (1.0 if mode == "hsb" else 255.0))
    nums = [float(x) for x in args]
    if mode == "hsb":
        if len(nums) == 1:
            return Color(nums[0] * 2.55, nums[0] * 2.55, nums[0] * 2.55)
        h, s, b = nums[0], nums[1] if len(nums) > 1 else 100, nums[2] if len(nums) > 2 else 100
        a = nums[3] if len(nums) > 3 else 1.0
        r, g, bb = colorsys.hsv_to_rgb((h % 360) / 360, s / 100, b / 100)
        return Color(r * 255, g * 255, bb * 255, a)
    if len(nums) == 1:
        return Color(nums[0], nums[0], nums[0])
    if len(nums) == 2:
        return Color(nums[0], nums[0], nums[0], nums[1] / 255)
    if len(nums) == 3:
        return Color(*nums)
    return Color(nums[0], nums[1], nums[2], nums[3] / 255)


MIX_MODES = ("rgb", "oklab", "pigment")

# Pigment mixing (Kubelka–Munk) on 16 wavelength bands, 400–700 nm.
# _REFLECTANCE: smooth spectra of the sRGB primaries that add up to 1 (white), idea after Mallett & Yuksel 2019,
# "Spectral Primary Decomposition for Rendering with sRGB Reflectance"; computed for plotart from the analytic
# CIE fits by Wyman, Sloan & Shirley 2013. _TO_LINEAR turns a spectrum back into linear sRGB.
_REFLECTANCE = (
    (0.0187, 0.021, 0.0191, 0.0277, 0, 0, 0, 0,
     0, 0.0743, 0.6804, 1, 1, 1, 1, 0.9993),
    (0, 0, 0, 0, 0.3244, 0.7694, 1, 1,
     1, 0.8184, 0.251, 0, 0, 0, 0, 0.0002),
    (0.9813, 0.979, 0.9809, 0.9723, 0.6756, 0.2306, 0, 0,
     0, 0.1073, 0.0686, 0, 0, 0, 0, 0.0005),
)
_TO_LINEAR = (
    (0.00008, 0.01291, 0.02411, -0.02479, -0.06479, -0.12061, -0.17154, -0.11325,
     0.06244, 0.27998, 0.42653, 0.385, 0.21219, 0.0737, 0.01599, 0.00204),
    (-0.00103, -0.01683, -0.04045, -0.01469, 0.03832, 0.11684, 0.23666, 0.28623,
     0.24394, 0.14745, 0.04055, -0.01606, -0.01691, -0.00479, 0.00024, 0.00054),
    (0.01325, 0.14257, 0.37877, 0.36301, 0.17134, 0.04637, -0.00778, -0.02921,
     -0.0311, -0.02409, -0.01375, -0.00582, -0.0022, -0.0009, -0.00035, -0.00011),
)


def _to_linear(v: float) -> float:
    v = max(0.0, min(255.0, v)) / 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def _from_linear(v: float) -> float:
    v = max(0.0, min(1.0, v))
    return 255 * (v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)


def _cbrt(v: float) -> float:
    return v ** (1 / 3) if v >= 0 else -((-v) ** (1 / 3))


@lru_cache(maxsize=4096)
def _oklab(c: Color) -> tuple[float, float, float]:
    """Linear sRGB → OKLab (Björn Ottosson, https://bottosson.github.io/posts/oklab/)."""
    r, g, b = _to_linear(c.r), _to_linear(c.g), _to_linear(c.b)
    l = _cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m = _cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s = _cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def _from_oklab(L: float, a: float, b: float) -> tuple[float, float, float]:
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (_from_linear(4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s),
            _from_linear(-1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s),
            _from_linear(-0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s))


@lru_cache(maxsize=4096)
def _pigment(r: float, g: float, b: float):
    """Colour as paint: (K/S per band, tinting strength, linear RGB, rounding error of the spectrum)."""
    lin = (_to_linear(r), _to_linear(g), _to_linear(b))
    # a floor keeps K/S finite: no real paint swallows all light
    spec = [max(0.01, min(1.0, sum(v * band for v, band in zip(lin, bands)))) for bands in zip(*_REFLECTANCE)]
    ks = tuple((1 - v) ** 2 / (2 * v) for v in spec)
    back = [sum(t * v for t, v in zip(row, spec)) for row in _TO_LINEAR]
    # dark paints cover far more strongly than bright ones; the root of the luminance evens that out
    strength = max(0.001, 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]) ** 0.5
    return ks, strength, lin, tuple(v - w for v, w in zip(lin, back))


def mix_paint(colors, weights=None) -> Color:
    """Mix any number of colours like paint; weights = parts of each colour (default: equal parts)."""
    cols = [to_color((c,)) for c in colors]
    if not cols:
        raise ValueError("mix_paint(): mindestens eine Farbe angeben")
    w = [1.0] * len(cols) if weights is None else [float(v) for v in weights]
    if len(w) != len(cols):
        raise ValueError(f"mix_paint(): {len(cols)} Farben, aber {len(w)} Anteile")
    if min(w) < 0 or sum(w) <= 0:
        raise ValueError("mix_paint(): Anteile dürfen nicht negativ sein, und mindestens einer muss größer als 0 sein")
    used = [(c, v / sum(w)) for c, v in zip(cols, w) if v > 0]
    alpha = sum(c.a * v for c, v in used)
    if len(used) == 1:
        c = used[0][0]
        return Color(c.r, c.g, c.b, alpha)
    paints = [(_pigment(c.r, c.g, c.b), v) for c, v in used]
    total = sum(p[1] * v for p, v in paints)
    spec = []
    for band in range(len(_REFLECTANCE[0])):
        ks = sum(p[0][band] * p[1] * v for p, v in paints) / total
        spec.append(1 + ks - math.sqrt(ks * ks + 2 * ks))
    # adding the weighted rounding error makes the pure colours come out exactly
    lin = [sum(t * v for t, v in zip(row, spec)) + sum(p[3][i] * v for p, v in paints)
           for i, row in enumerate(_TO_LINEAR)]
    return Color(*(_from_linear(v) for v in lin), alpha)


def lerp_color(c1, c2, t: float, mode: str = "rgb") -> Color:
    a, b = to_color((c1,)), to_color((c2,))
    if mode == "rgb":
        return Color(a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t,
                     a.b + (b.b - a.b) * t, a.a + (b.a - a.a) * t)
    if mode not in MIX_MODES:
        raise ValueError(f"Unbekannte Farbmischung {mode!r}. Möglich: {', '.join(MIX_MODES)}")
    t = max(0.0, min(1.0, t))
    if mode == "pigment":
        return mix_paint((a, b), (1 - t, t))
    p, q = _oklab(a), _oklab(b)
    return Color(*_from_oklab(*(u + (v - u) * t for u, v in zip(p, q))), a.a + (b.a - a.a) * t)


def hsb(h: float, s: float = 100, b: float = 100, a: float = 1.0) -> Color:
    """Colour from hue (0–360), saturation and brightness (0–100), alpha (0–1)."""
    return to_color((h, s, b, a), "hsb")


def color_ramp(colors, t: float, mode: str = "rgb") -> Color:
    """Sample a smooth colour ramp through a list of colours at t (0–1)."""
    cols = colors if isinstance(colors, (list, tuple)) else list(colors)
    if len(cols) == 1:
        return to_color((cols[0],))
    t = max(0.0, min(1.0, t)) * (len(cols) - 1)
    i = min(int(t), len(cols) - 2)
    return lerp_color(cols[i], cols[i + 1], t - i, mode)


class Gradient:
    """Linear or radial gradient usable as fill() or stroke() paint."""

    def __init__(self, kind: str, coords: tuple, stops):
        self.kind = kind
        self.coords = coords
        stops = list(stops)
        if len(stops) < 1:
            raise ValueError("Ein Verlauf braucht mindestens eine Farbe")

        def is_stop(s):  # (offset, colour) pair
            return (isinstance(s, (tuple, list)) and len(s) == 2
                    and isinstance(s[0], (int, float)) and not isinstance(s[1], (int, float)))

        if not all(is_stop(s) for s in stops):  # plain colours → evenly spaced
            n = len(stops)
            stops = [(i / max(1, n - 1), c) for i, c in enumerate(stops)]
        self.stops = sorted(((float(o), to_color((c,))) for o, c in stops), key=lambda s: s[0])

    def color_at(self, t: float) -> Color:
        st = self.stops
        if t <= st[0][0]:
            return st[0][1]
        for (o0, c0), (o1, c1) in zip(st, st[1:]):
            if t <= o1:
                return lerp_color(c0, c1, (t - o0) / (o1 - o0) if o1 > o0 else 0)
        return st[-1][1]

    def average(self) -> Color:
        cs = [c for _, c in self.stops]
        n = len(cs)
        return Color(sum(c.r for c in cs) / n, sum(c.g for c in cs) / n,
                     sum(c.b for c in cs) / n, sum(c.a for c in cs) / n)
