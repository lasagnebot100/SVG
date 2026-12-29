"""The Sketch: a p5.js/Processing-like drawing API that records a display list.

Every public method marked with @api(...) becomes a global function inside sketch
files (e.g. `circle(100, 100, 50)`), and shows up in the editor's API reference.
"""
from __future__ import annotations

import math
import random as _random
from dataclasses import dataclass, replace

from ..core import PAPER_SIZES
from ..noise import Perlin
from ..params import Param
from .color import PALETTES, USER_PALETTES, Color, Gradient, color_ramp, hsb, lerp_color, mix_paint, to_color
from .errors import suggest
from .layers import BLENDS, PARAM as LAYER_PARAM, Layer, LayerContext, arrange, clean as clean_layers, ordered
from .png import to_png
from .three import (I4, Scene3D, from_2d, geo_box, geo_cylinder, geo_ellipsoid, geo_plane, geo_torus, m4_apply,
                    m4_mul, m4_rot_x, m4_rot_y, m4_rot_z, m4_scale, m4_translate)

IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)

OSC_VALUES: dict = {}       # address → list of values (latest message), shared by all sketches

CATEGORIES = ["Leinwand", "Farbe & Stil", "Formen", "Eigene Formen", "Geometrie", "Transformation", "3D",
              "Text & Bild", "Bilder & Daten", "Pixel & Filter", "Shader", "GPU-Partikel", "Animation", "Ton & Interaktion", "Wachstum", "Simulation", "Muster", "Stiftlinien", "Mathe-Kunst", "Farbe & Material", "Glitch & Bild", "Zufall & Noise", "Mathe",
              "Parameter", "Edition", "Werkzeuge"]


def api(category: str):
    def deco(fn):
        fn._api_category = category
        return fn
    return deco


def mat_mul(m, n):
    a1, b1, c1, d1, e1, f1 = m
    a2, b2, c2, d2, e2, f2 = n
    return (a1 * a2 + c1 * b2, b1 * a2 + d1 * b2,
            a1 * c2 + c1 * d2, b1 * c2 + d1 * d2,
            a1 * e2 + c1 * f2 + e1, b1 * e2 + d1 * f2 + f1)


def mat_apply(m, x, y):
    return (m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])


@dataclass(frozen=True)
class Style:
    fill: object = Color(255, 255, 255)      # Color | Gradient | None
    stroke: object = Color(0, 0, 0)
    weight: float = 1.0
    cap: str = "round"                       # round | square | project
    join: str = "miter"                      # miter | round | bevel
    blend: str = "normal"
    text_size: float = 16.0
    text_font: str = "Helvetica, Arial, sans-serif"
    text_align: str = "left"
    text_valign: str = "baseline"
    text_style: str = "normal"


class Item:
    """One recorded drawing operation."""
    __slots__ = ("kind", "data", "style", "matrix", "layer", "tag")

    def __init__(self, kind, data, style, matrix, layer=None, tag=None):
        self.tag = tag                   # number of the shape in files for Inkscape & co. (see edits.py)
        self.kind = kind
        self.data = data
        self.style = style
        self.matrix = matrix
        self.layer = layer                       # None or a Layer (its name as text, see layers.py)


class _PushContext:
    def __init__(self, sketch):
        self.sketch = sketch

    def __enter__(self):
        return self.sketch

    def __exit__(self, *exc):
        self.sketch.pop()
        return False


class _CaptureContext:
    """with capture() as img: … – collects what is drawn inside as an image instead of putting it on the canvas."""

    def __init__(self, sketch, colors, scale):
        from .raster import create_image
        self.sketch, self.colors, self.scale = sketch, colors, scale
        self.img = create_image(1, 1)

    def __enter__(self):
        sk = self.sketch
        sk._flush3d()
        self.saved = sk.items, sk.meshes3d, sk._s3d, sk._layer
        sk.items, sk.meshes3d, sk._s3d, sk._layer = [], [], None, None
        sk.push()
        sk.reset_matrix()
        if self.colors:
            sk.background(*self.colors)
        return self.img

    def __exit__(self, kind, *exc):
        sk = self.sketch
        if kind is None:
            self.img._pil, self.img._luma = sk.snapshot(self.scale)._pil, None
        sk.items, sk.meshes3d, sk._s3d, sk._layer = self.saved
        sk.pop()
        return False


class _Scene3DContext:
    """with scene3d(): … – own camera and lights; the shapes are drawn when the block ends."""

    def __init__(self, sketch):
        self.sketch = sketch

    def __enter__(self):
        sk = self.sketch
        sk._flush3d()
        self.saved, sk._s3d = sk._s3d, None
        sk.push()
        return sk

    def __exit__(self, kind, *exc):
        sk = self.sketch
        if kind is None:
            sk._flush3d()
        sk._s3d = self.saved
        sk.pop()
        return False


class SketchError(Exception):
    pass


class Sketch:
    def __init__(self, seed: int = 1, param_values: dict | None = None):
        self.seed = int(seed)
        self.rng = _random.Random(self.seed)
        self._perlin = Perlin(self.seed)
        self._noise_octaves = 4
        self._noise_falloff = 0.5
        self.width = 800.0
        self.height = 800.0
        self.unit = "px"
        self.items: list[Item] = []
        self._style = Style()
        self._matrix = IDENTITY
        self._stack: list[tuple] = []
        self._color_mode = "rgb"
        self._rect_mode = "corner"
        self._ellipse_mode = "center"
        self._shape = None
        self._param_values = dict(param_values or {})
        # keyframes per slider: {"Name": [[frame, value], …]} – applied per frame by apply_keys()
        self._param_keys = self._param_values.pop("__keys__", None) or {}
        # recorded mouse/keyboard input, one entry per frame (live mode → export)
        self.input_track = self._param_values.pop("__input__", None) or []
        # layers: name → Layer in order of appearance; the Studio's settings come along as a hidden parameter
        self._layer_set = clean_layers(self._param_values.pop(LAYER_PARAM, None))
        self.layers: dict[str, Layer] = {}
        self._layer: Layer | None = None
        self._hid_background = False         # an opaque background() on a hidden layer still clears the frame
        self.handles_used: dict[str, dict] = {}      # handle(), handles(): draggable points
        self.param_specs: list[Param] = []
        self.features: dict = {}             # feature("Palette", "nacht") – traits of this variant (editions)
        self.ns: dict | None = None          # namespace of the running sketch
        # 3D state (see three.py) and input (mouse/keyboard/OSC, filled by the runner)
        self._m4 = I4
        self._s3d = None
        self.meshes3d: list = []
        self._orbit = None
        self.input: dict = {}
        self.input_events: list = []                 # events since the last frame
        self.keys_down: set = set()                  # keys that are held right now, lower case
        self._osc: dict = OSC_VALUES          # shared: filled by the OSC receiver / TouchDesigner
        self._frames_explicit = False
        self.audio_sources: list = []
        self._audio_sync = None
        self._osc_out: list = []
        # animation settings (used when the sketch defines draw())
        self.anim_frames = 120
        self.anim_fps = 30.0
        self.looping = True
        # tempo for VJ work: tempo() sets bpm; in live mode the Studio sends its own clock (tap, Ableton Link)
        self.bpm = 120.0
        self.beats_per_bar = 4
        self.beat = 0.0
        self._cloud_count: tuple | None = None      # draw_fractal_cloud(): wanted and possible number of points

    # ------------------------------------------------------------------ helpers
    def _c(self, args):
        if len(args) == 1 and (args[0] is None or isinstance(args[0], Gradient)):
            return args[0]
        return to_color(args, self._color_mode)

    def _add(self, kind, data, style=None):
        if self._s3d is not None and not self._s3d.empty:
            self._flush3d()                   # 2D drawn after 3D lies on top of it
        if self._layer is not None and not self._layer.visible:
            if kind == "background" and getattr(data["paint"], "a", 1.0) >= 0.999:
                self._hid_background = True
            return
        self.items.append(Item(kind, data, style or self._style,
                               None if self._matrix == IDENTITY else self._matrix, self._layer))

    def _path(self, subpaths, closed, evenodd=False, fill=True):
        style = self._style if fill else replace(self._style, fill=None)
        self._add("path", {"subpaths": subpaths, "closed": closed, "evenodd": evenodd}, style)

    def _update_ns(self, **kw):
        if self.ns is not None:
            self.ns.update(kw)

    # ------------------------------------------------------------------ canvas
    @api("Leinwand")
    def size(self, w, h=None, unit=None, landscape=False):
        """Leinwandgröße: size(800, 600) in Pixel oder size("A3") in Millimeter."""
        if isinstance(w, str):
            if w not in PAPER_SIZES:
                raise SketchError(f"Unbekanntes Format {w!r}. Möglich: {', '.join(PAPER_SIZES)}")
            w, h = PAPER_SIZES[w]
            unit = "mm"
        if h is None:
            h = w
        if landscape and h > w:
            w, h = h, w
        self.width, self.height = float(w), float(h)
        self.unit = unit or "px"
        if self.unit == "mm" and self._style.weight == 1.0:
            self._style = replace(self._style, weight=0.35, text_size=6.0)
        # like p5: whole numbers are ints, so range(0, width, 10) works
        self._update_ns(width=_num(self.width), height=_num(self.height))

    @api("Leinwand")
    def background(self, *c):
        """Füllt die ganze Leinwand mit einer Farbe oder einem Verlauf."""
        paint = self._c(c)
        self._add("background", {"paint": paint}, Style(fill=paint, stroke=None))

    @api("Leinwand")
    def clear(self):
        """Löscht alles bisher Gezeichnete."""
        self.items = []

    @api("Leinwand")
    def trim(self, margin=15):
        """Schneidet alles bisher Gezeichnete am Rand ab, margin in der Einheit des Blattes (bei size("A4") Millimeter).
        Für den Plotter: am Ende der Skizze (oder von draw()) aufrufen, dann bleibt jede Linie im Zeichenbereich."""
        from .trim import trim
        margin = max(0.0, float(margin))
        if margin * 2 >= min(self.width, self.height):
            raise SketchError(f"trim({margin:g}): Der Rand ist größer als das halbe Blatt")
        self._flush3d()
        trim(self, (margin, margin, self.width - margin, self.height - margin))

    @api("Leinwand")
    def layer(self, name=None, opacity=1.0, blend="normal", visible=True):
        """Ebene: with layer("Himmel"): … oder layer("Himmel") für alles danach; layer() beendet sie.
        Im Studio lassen sich Ebenen ausblenden, umordnen und mischen (opacity 0–1, blend wie bei blend_mode())."""
        before = self._layer
        self._flush3d()                          # 3D shapes so far belong to the layer before
        name = "" if name is None else str(name).strip()
        if not name:
            self._layer = None
            return LayerContext(self, before)
        blend = str(blend or "normal").lower()
        if blend not in BLENDS:
            hit = suggest(blend, BLENDS)
            raise SketchError(f"layer(): unbekannter Mischmodus „{blend}“." + (f" Meinst du „{hit}“?" if hit else "")
                              + f" Möglich: {', '.join(BLENDS)}")
        lay = self.layers.get(name)
        if lay is None:
            lay = self.layers[name] = Layer(name)
        lay.own = {"opacity": min(1.0, max(0.0, float(opacity))), "blend": blend, "visible": bool(visible)}
        wish = self._layer_set["set"].get(name, {})
        lay.opacity = wish.get("opacity", lay.own["opacity"])
        lay.blend = wish.get("blend", blend)
        lay.visible = bool(visible) and not wish.get("hidden")
        self._layer = lay
        return LayerContext(self, before)

    def arranged(self) -> list:
        """The shapes so far with every layer collected at its place."""
        return arrange(self.items, self.layers, self._layer_set["order"])

    def layer_info(self) -> list[dict]:
        """All layers from bottom to top, for the Studio."""
        return [{"name": str(n), "opacity": self.layers[n].opacity, "blend": self.layers[n].blend,
                 "visible": self.layers[n].visible, "own": self.layers[n].own}
                for n in ordered(self.layers, self._layer_set["order"])]

    def _take_picture(self, scale=None):
        """What filter() and apply_shader() work on as a picture: the current layer, or without one the whole canvas."""
        self._flush3d()
        if self._layer is None:
            return self.snapshot(scale)
        kept = self.items                        # opacity and blending of the layer come later, only once
        self.items = [Item(it.kind, it.data, it.style, it.matrix) for it in kept if it.layer is self._layer]
        try:
            return self.snapshot(scale)
        finally:
            self.items = kept

    def _put_picture(self, png):
        """Replace the canvas (or everything on the current layer, at the same place) by one image."""
        lay = self._layer
        if lay is not None and not lay.visible:
            return
        pic = Item("image", {"png": png, "x": 0, "y": 0, "w": self.width, "h": self.height, "smooth": True},
                   self._style, None, lay)
        if lay is None:
            self.items = [pic]
            return
        place = next((i for i, it in enumerate(self.items) if it.layer is lay), len(self.items))
        self.items = self.items[:place] + [pic] + [it for it in self.items[place:] if it.layer is not lay]

    # ------------------------------------------------------------------ colour & style
    @api("Farbe & Stil")
    def fill(self, *c):
        """Füllfarbe: fill(255), fill(255, 0, 0), fill("#1f5fbf"), fill("tomato"), fill(verlauf)."""
        self._style = replace(self._style, fill=self._c(c))

    @api("Farbe & Stil")
    def no_fill(self):
        """Formen nicht füllen."""
        self._style = replace(self._style, fill=None)

    @api("Farbe & Stil")
    def stroke(self, *c):
        """Linienfarbe (gleiche Formen wie fill)."""
        self._style = replace(self._style, stroke=self._c(c))

    @api("Farbe & Stil")
    def no_stroke(self):
        """Keine Umrisslinien."""
        self._style = replace(self._style, stroke=None)

    @api("Farbe & Stil")
    def stroke_weight(self, w):
        """Linienstärke (in px bzw. mm)."""
        self._style = replace(self._style, weight=float(w))

    @api("Farbe & Stil")
    def stroke_cap(self, cap):
        """Linienenden: ROUND, SQUARE oder PROJECT."""
        self._style = replace(self._style, cap=cap)

    @api("Farbe & Stil")
    def stroke_join(self, join):
        """Ecken: MITER, ROUND oder BEVEL."""
        self._style = replace(self._style, join=join)

    @api("Farbe & Stil")
    def blend_mode(self, mode="normal"):
        """Mischmodus: NORMAL, MULTIPLY, SCREEN, OVERLAY, DARKEN, LIGHTEN, DIFFERENCE, …"""
        self._style = replace(self._style, blend=str(mode).lower())

    @api("Farbe & Stil")
    def color_mode(self, mode):
        """RGB (0–255, Alpha 0–255) oder HSB (Farbton 0–360, S/B 0–100, Alpha 0–1)."""
        self._color_mode = str(mode).lower()

    @api("Farbe & Stil")
    def color(self, *c) -> Color:
        """Erzeugt ein Farbobjekt (.hex, .alpha(0.5), .lighter(), .darker())."""
        return to_color(c, self._color_mode)

    @api("Farbe & Stil")
    def hsb(self, h, s=100, b=100, a=1.0) -> Color:
        """Farbe aus Farbton (0–360), Sättigung und Helligkeit (0–100)."""
        return hsb(h, s, b, a)

    @api("Farbe & Stil")
    def lerp_color(self, c1, c2, t, mode="rgb") -> Color:
        """Mischt zwei Farben (t = 0 … 1). mode: "rgb", "oklab" (gleichmäßig fürs Auge) oder "pigment" (wie Malfarbe)."""
        return lerp_color(c1, c2, t, mode)

    @api("Farbe & Stil")
    def color_ramp(self, colors, t, mode="rgb") -> Color:
        """Weicher Farbverlauf durch eine Liste von Farben, abgefragt bei t (0 … 1); mode wie bei lerp_color()."""
        return color_ramp(colors, t, mode)

    @api("Farbe & Stil")
    def mix_paint(self, colors, weights=None) -> Color:
        """Mischt beliebig viele Farben wie Malfarbe (Blau + Gelb = Grün); weights = Anteile, z. B. [2, 1]."""
        return mix_paint(colors, weights)

    @api("Farbe & Stil")
    def palette(self, name=None, shuffle=False) -> list:
        """Palette (Liste von Farben), eingebaut oder deine eigene aus „Farben“. Ohne Name: zufällig. palettes() listet alle."""
        if name is None:
            name = self.rng.choice(sorted(PALETTES))
        if name not in PALETTES and name not in USER_PALETTES:        # „Bauhaus“ meint „bauhaus“
            name = next((n for n in (*USER_PALETTES, *PALETTES) if n.lower() == str(name).lower()), name)
        if name not in PALETTES and name not in USER_PALETTES:
            hit = suggest(str(name), [*USER_PALETTES, *PALETTES])
            raise SketchError(f"Unbekannte Palette „{name}“." + (f" Meinst du „{hit}“?" if hit else "")
                              + f" Möglich: {', '.join([*USER_PALETTES, *PALETTES])}")
        cols = list(PALETTES.get(name) or USER_PALETTES[name])
        if shuffle:
            self.rng.shuffle(cols)
        return cols

    @api("Farbe & Stil")
    def palettes(self) -> list:
        """Namen aller Paletten: zuerst die eingebauten, dann deine eigenen."""
        return [*PALETTES, *USER_PALETTES]

    @api("Farbe & Stil")
    def linear_gradient(self, x0, y0, x1, y1, colors) -> Gradient:
        """Linearer Verlauf von (x0, y0) nach (x1, y1); colors = [farbe, …] oder [(0, farbe), (1, farbe)]."""
        return Gradient("linear", (x0, y0, x1, y1), colors)

    @api("Farbe & Stil")
    def radial_gradient(self, cx, cy, r, colors) -> Gradient:
        """Radialer Verlauf um (cx, cy) mit Radius r."""
        return Gradient("radial", (cx, cy, r), colors)

    # ------------------------------------------------------------------ transforms
    # every transform updates the 2D matrix and the 3D matrix (z = 0 plane = 2D canvas)
    @api("Transformation")
    def push(self):
        """Speichert Stil und Transformation. Auch als `with push(): …` verwendbar."""
        self._stack.append((self._style, self._matrix, self._color_mode, self._rect_mode, self._ellipse_mode,
                            self._m4))
        return _PushContext(self)

    @api("Transformation")
    def pop(self):
        """Stellt den mit push() gespeicherten Zustand wieder her."""
        if not self._stack:
            raise SketchError("pop() ohne vorheriges push()")
        (self._style, self._matrix, self._color_mode, self._rect_mode, self._ellipse_mode,
         self._m4) = self._stack.pop()

    @api("Transformation")
    def translate(self, x, y=0, z=0):
        """Verschiebt den Ursprung (z optional, für 3D)."""
        self._matrix = mat_mul(self._matrix, (1, 0, 0, 1, float(x), float(y)))
        self._m4 = m4_mul(self._m4, m4_translate(float(x), float(y), float(z)))

    @api("Transformation")
    def rotate(self, angle):
        """Dreht um den Ursprung (Winkel im Bogenmaß, z. B. radians(45) oder PI / 4)."""
        c, s = math.cos(angle), math.sin(angle)
        self._matrix = mat_mul(self._matrix, (c, s, -s, c, 0, 0))
        self._m4 = m4_mul(self._m4, m4_rot_z(angle))

    @api("Transformation")
    def scale(self, sx, sy=None, sz=None):
        """Skaliert (sy, sz optional; ein Wert skaliert in 3D alle Achsen)."""
        sy2 = float(sx if sy is None else sy)
        self._matrix = mat_mul(self._matrix, (float(sx), 0, 0, sy2, 0, 0))
        sz2 = float(sx if sy is None else (1.0 if sz is None else sz))
        self._m4 = m4_mul(self._m4, m4_scale(float(sx), sy2, sz2))

    @api("Transformation")
    def shear_x(self, angle):
        """Schert entlang der x-Achse."""
        self._matrix = mat_mul(self._matrix, (1, 0, math.tan(angle), 1, 0, 0))
        self._m4 = m4_mul(self._m4, from_2d((1, 0, math.tan(angle), 1, 0, 0)))

    @api("Transformation")
    def shear_y(self, angle):
        """Schert entlang der y-Achse."""
        self._matrix = mat_mul(self._matrix, (1, math.tan(angle), 0, 1, 0, 0))
        self._m4 = m4_mul(self._m4, from_2d((1, math.tan(angle), 0, 1, 0, 0)))

    @api("Transformation")
    def apply_matrix(self, a, b, c, d, e, f):
        """Eigene Transformation: x' = a·x + c·y + e, y' = b·x + d·y + f (Reihenfolge wie bei p5.js und SVG)."""
        m = tuple(float(v) for v in (a, b, c, d, e, f))
        self._matrix = mat_mul(self._matrix, m)
        self._m4 = m4_mul(self._m4, from_2d(m))

    @api("Muster")
    def wallpaper(self, motif, group="p6m", size=160, w=None, h=None):
        """Wandmuster: zeichnet motif() in einer der 17 Symmetriegruppen über die Leinwand (oder w × h).

        def motiv(): circle(40, 10, 20)
        wallpaper(motiv, "p4g", 160)
        Der Ursprung des Motivs ist die Ecke der Grundzelle, size ihre Kantenlänge.
        """
        from .algorithms.ornament import wallpaper_matrices
        if not callable(motif):
            raise SketchError("wallpaper(): motif ist eine Funktion ohne Klammern, z. B. wallpaper(motiv, \"p4\")")
        for m in wallpaper_matrices(group, w or self.width, h or self.height, size):
            with self.push():
                self.apply_matrix(*m)
                motif()

    @api("Glitch & Bild")
    def rgb_split(self, motif, dx=6, dy=0, colors=("#ff0000", "#00ff00", "#0000ff")):
        """Farbversatz: zeichnet motif(farbe) einmal je Farbe, um dx, dy verschoben und als Licht gemischt.

        def motiv(farbe): stroke(farbe); circle(400, 400, 300)
        rgb_split(motiv, 8)
        Auf dunklem Grund ergibt Rot, Grün und Blau übereinander Weiß. Alle Farben liegen symmetrisch um die Mitte.
        """
        if not callable(motif) or not colors:
            raise SketchError("rgb_split(): motif ist eine Funktion mit der Farbe als Parameter, z. B. rgb_split(motiv, 8)")
        middle = (len(colors) - 1) / 2
        for k, c in enumerate(colors):
            with self.push():
                self.translate(dx * (k - middle), dy * (k - middle))
                self.blend_mode("screen")
                motif(to_color((c,), "rgb"))

    @api("Transformation")
    def reset_matrix(self):
        """Setzt alle Transformationen zurück."""
        self._matrix = IDENTITY
        self._m4 = I4

    # ------------------------------------------------------------------ 3D
    def _scene(self) -> Scene3D:
        if self._s3d is None:
            self._s3d = Scene3D(self.width, self.height)
        return self._s3d

    def _mesh(self, name, geo, colors=None, in_order=False):
        if self._layer is not None and not self._layer.visible:
            return
        verts, faces, closed = geo
        world = [m4_apply(self._m4, v) for v in verts]
        st = self._style
        fill = st.fill.average() if isinstance(st.fill, Gradient) else st.fill
        stroke = st.stroke.average() if isinstance(st.stroke, Gradient) else st.stroke
        if fill is None and stroke is None:
            return
        # a mirrored transform (negative determinant) turns faces inside out → reverse them
        m = self._m4
        det = m[0] * (m[5] * m[10] - m[6] * m[9]) - m[1] * (m[4] * m[10] - m[6] * m[8]) + m[2] * (m[4] * m[9] - m[5] * m[8])
        if det < 0:
            faces = [list(reversed(f)) for f in faces]
        sc = self._scene()
        mid = len(self.meshes3d)
        if in_order:
            sc.ordered.add(mid)
        for k, f in enumerate(faces):
            sc.faces.append(([world[i] for i in f], colors[k] if colors else fill, stroke if st.weight > 0 else None, st.weight,
                             closed and fill is not None, mid))
        self.meshes3d.append({"name": name, "verts": world, "faces": [list(f) for f in faces], "closed": closed,
                              "color": (fill or stroke).rgba if (fill or stroke) else (255, 255, 255, 255)})

    def begin_frame3d(self):
        """Start of draw(): like p5, lights must be set again every frame; the camera persists."""
        if self._s3d is not None:
            self._flush3d()
            self._s3d.lights = []

    def _flush3d(self):
        """Project pending 3D shapes into 2D items (depth sorted)."""
        sc = self._s3d
        if sc is None or sc.empty:
            return
        sc.width, sc.height = self.width, self.height
        for pts, fill, stroke, weight, closed in sc.render():
            style = replace(self._style, fill=fill, stroke=stroke, weight=weight, blend="normal")
            segs = [("M", *pts[0])] + [("L", *p) for p in pts[1:]]
            self.items.append(Item("path", {"subpaths": [segs], "closed": [closed], "evenodd": False,
                                            "from3d": True}, style, None, self._layer))
        sc.faces.clear()
        sc.lines.clear()

    @api("3D")
    def box(self, w, h=None, d=None):
        """Quader (Würfel mit einer Angabe), Mittelpunkt im Ursprung."""
        h = w if h is None else h
        self._mesh("Quader", geo_box(w, h, w if d is None else d))

    @api("3D")
    def sphere(self, r, detail_x=24, detail_y=16):
        """Kugel mit Radius r."""
        self._mesh("Kugel", geo_ellipsoid(r, r, r, max(3, int(detail_x)), max(2, int(detail_y))))

    @api("3D")
    def ellipsoid(self, rx, ry, rz, detail_x=24, detail_y=16):
        """Ellipsoid mit drei Radien."""
        self._mesh("Ellipsoid", geo_ellipsoid(rx, ry, rz, max(3, int(detail_x)), max(2, int(detail_y))))

    @api("3D")
    def cylinder(self, r, h, detail=24, caps=True):
        """Zylinder entlang der y-Achse."""
        self._mesh("Zylinder", geo_cylinder(r, h, max(3, int(detail)), caps=caps))

    @api("3D")
    def cone(self, r, h, detail=24, cap=True):
        """Kegel entlang der y-Achse (Spitze oben)."""
        self._mesh("Kegel", geo_cylinder(r, h, max(3, int(detail)), top_r=0, caps=cap))

    @api("3D")
    def torus(self, r, tube, detail_x=32, detail_y=16):
        """Torus (Ring) mit Radius r und Rohrdicke tube."""
        self._mesh("Torus", geo_torus(r, tube, max(3, int(detail_x)), max(3, int(detail_y))))

    @api("3D")
    def plane(self, w, h=None, detail_x=1, detail_y=1):
        """Ebene in der xy-Ebene (beidseitig sichtbar)."""
        self._mesh("Ebene", geo_plane(w, w if h is None else h, max(1, int(detail_x)), max(1, int(detail_y))))

    @api("3D")
    def mesh(self, vertices, faces, closed=False, colors=None, in_order=False):
        """Eigenes Mesh: vertices = [(x, y, z), …], faces = [(i, j, k, …), …]; colors: eine Farbe je Fläche.

        in_order=True zeichnet die Flächen in der Reihenfolge der Liste (hinten zuerst), statt sie nach Tiefe zu sortieren.
        """
        faces = [list(f) for f in faces]
        if colors is not None:
            colors = [c if isinstance(c, Color) else to_color((c,), self._color_mode) for c in colors]
            if len(colors) != len(faces):
                raise SketchError(f"mesh(): {len(faces)} Flächen, aber {len(colors)} Farben")
        self._mesh("Mesh", ([tuple(map(float, v)) for v in vertices], faces, bool(closed)), colors, in_order)

    @api("3D")
    def line3d(self, x1, y1, z1, x2, y2, z2):
        """Linie im Raum."""
        self.polyline3d([(x1, y1, z1), (x2, y2, z2)])

    @api("3D")
    def polyline3d(self, points):
        """Linienzug durch 3D-Punkte (x, y, z)."""
        st = self._style
        if st.stroke is None or st.weight <= 0 or self._layer is not None and not self._layer.visible:
            return
        world = [m4_apply(self._m4, tuple(map(float, p))) for p in points]
        stroke = st.stroke.average() if isinstance(st.stroke, Gradient) else st.stroke
        self._scene().lines.append((world, stroke, st.weight))
        self.meshes3d.append({"name": "Linie", "verts": world, "faces": [], "line": True, "color": stroke.rgba})

    @api("3D")
    def rotate_x(self, angle):
        """Dreht um die x-Achse."""
        self._m4 = m4_mul(self._m4, m4_rot_x(angle))

    @api("3D")
    def rotate_y(self, angle):
        """Dreht um die y-Achse."""
        self._m4 = m4_mul(self._m4, m4_rot_y(angle))

    @api("3D")
    def rotate_z(self, angle):
        """Dreht um die z-Achse (wie rotate())."""
        self.rotate(angle)

    @api("3D")
    def camera(self, ex=None, ey=None, ez=None, tx=None, ty=None, tz=None, dx=0.0, dy=1.0, dz=0.0):
        """Kamera: Augpunkt (ex, ey, ez), Ziel (tx, ty, tz), „unten“-Richtung (dx, dy, dz). Ohne Werte: Standard."""
        sc = self._scene()
        if ex is None:
            sc.reset_camera()
            return
        sc.eye = (float(ex), float(ey), float(ez))
        sc.target = (float(self.width / 2 if tx is None else tx), float(self.height / 2 if ty is None else ty),
                     float(0 if tz is None else tz))
        sc.down = (float(dx), float(dy), float(dz))

    @api("3D")
    def perspective(self, fov=None, near=1.0):
        """Perspektivische Projektion (fov = Blickwinkel, Standard PI / 3)."""
        sc = self._scene()
        sc.ortho = None
        sc.fov = math.pi / 3 if fov is None else float(fov)
        sc.near = float(near)

    @api("3D")
    def ortho(self, zoom=1.0):
        """Orthografische Projektion (ohne Fluchtpunkt)."""
        self._scene().ortho = float(zoom)

    @api("3D")
    def scene3d(self):
        """Eigene 3D-Szene mit eigener Kamera und eigenen Lichtern: with scene3d(): lights(); box(200)."""
        return _Scene3DContext(self)

    @api("3D")
    def lights(self):
        """Standard-Beleuchtung (Umgebungslicht + Licht von vorne)."""
        sc = self._scene()
        sc.lights = [("ambient", Color(128, 128, 128), None), ("directional", Color(128, 128, 128), (0.0, 0.0, -1.0))]

    @api("3D")
    def no_lights(self):
        """Lichter aus – Flächen in reiner Füllfarbe."""
        self._scene().lights = []

    @api("3D")
    def ambient_light(self, *c):
        """Umgebungslicht (Farbe)."""
        self._scene().lights.append(("ambient", to_color(c, self._color_mode), None))

    @api("3D")
    def directional_light(self, *args):
        """Gerichtetes Licht: directional_light(farbe, dx, dy, dz) oder wie p5 (r, g, b, dx, dy, dz)."""
        col, (dx, dy, dz) = _light_args(args, self._color_mode)
        self._scene().lights.append(("directional", col, _unit((dx, dy, dz))))

    @api("3D")
    def point_light(self, *args):
        """Punktlicht: point_light(farbe, x, y, z) oder wie p5 (r, g, b, x, y, z)."""
        col, pos = _light_args(args, self._color_mode)
        self._scene().lights.append(("point", col, m4_apply(self._m4, pos)))

    @api("3D")
    def orbit_control(self, sensitivity=1.0, zoom=True):
        """Kamera mit der Maus drehen (ziehen) und zoomen (Mausrad) – im Studio im Live-Modus."""
        sc = self._scene()
        o = self._orbit
        if o is None:
            o = self._orbit = {"theta": 0.0, "phi": 0.0, "dist": (self.height / 2) / math.tan(sc.fov / 2)}
        inp = self.input
        if inp.get("mouse_is_pressed"):
            o["theta"] += (inp.get("mouse_x", 0) - inp.get("pmouse_x", 0)) * 0.01 * sensitivity
            o["phi"] = max(-1.5, min(1.5, o["phi"] + (inp.get("mouse_y", 0) - inp.get("pmouse_y", 0)) * 0.01 * sensitivity))
        if zoom and inp.get("wheel"):
            o["dist"] = max(10.0, o["dist"] * (1.0015 ** inp["wheel"]))
        tx, ty, tz = self.width / 2, self.height / 2, 0.0
        sc.target = (tx, ty, tz)
        sc.eye = (tx + o["dist"] * math.sin(o["theta"]) * math.cos(o["phi"]),
                  ty - o["dist"] * math.sin(o["phi"]),
                  tz + o["dist"] * math.cos(o["theta"]) * math.cos(o["phi"]))
        sc.down = (0.0, 1.0, 0.0)

    # ------------------------------------------------------------------ shapes
    @api("Formen")
    def rect_mode(self, mode):
        """CORNER (x, y, b, h), CENTER (Mitte, b, h) oder CORNERS (x1, y1, x2, y2)."""
        self._rect_mode = mode

    @api("Formen")
    def ellipse_mode(self, mode):
        """CENTER (Standard), CORNER oder RADIUS."""
        self._ellipse_mode = mode

    @api("Formen")
    def point(self, x, y):
        """Punkt in Linienfarbe und -stärke."""
        st = self._style
        if st.stroke is None:
            return
        r = max(st.weight, 0.01) / 2
        self._add("ellipse", {"cx": x, "cy": y, "rx": r, "ry": r}, Style(fill=st.stroke, stroke=None, blend=st.blend))

    @api("Formen")
    def line(self, x1, y1, x2, y2):
        """Linie von (x1, y1) nach (x2, y2)."""
        self._path([[("M", x1, y1), ("L", x2, y2)]], [False], fill=False)

    @api("Formen")
    def rect(self, x, y, w, h, r=0):
        """Rechteck; r = Eckenradius."""
        if self._rect_mode == "center":
            x, y = x - w / 2, y - h / 2
        elif self._rect_mode == "corners":
            x, y, w, h = min(x, w), min(y, h), abs(w - x), abs(h - y)
        if w < 0:
            x, w = x + w, -w
        if h < 0:
            y, h = y + h, -h
        self._add("rect", {"x": x, "y": y, "w": w, "h": h, "r": min(abs(r), w / 2, h / 2)})

    @api("Formen")
    def square(self, x, y, s, r=0):
        """Quadrat mit Seitenlänge s."""
        self.rect(x, y, s, s, r)

    @api("Formen")
    def ellipse(self, x, y, w, h=None):
        """Ellipse mit Breite w und Höhe h (Durchmesser)."""
        h = w if h is None else h
        if self._ellipse_mode == "corner":
            x, y = x + w / 2, y + h / 2
        elif self._ellipse_mode == "radius":
            w, h = w * 2, h * 2
        self._add("ellipse", {"cx": x, "cy": y, "rx": abs(w) / 2, "ry": abs(h) / 2})

    @api("Formen")
    def circle(self, x, y, d):
        """Kreis mit Durchmesser d (wie in p5.js)."""
        self.ellipse(x, y, d, d)

    @api("Formen")
    def arc(self, x, y, w, h, start, stop, mode="open"):
        """Ellipsenbogen von Winkel start bis stop; mode: OPEN, CHORD oder PIE."""
        rx, ry = abs(w) / 2, abs(h) / 2
        span = stop - start
        n = max(4, int(abs(span) / (2 * math.pi) * max(24, int(max(rx, ry) * 1.2))))
        seg = [("M" if i == 0 else "L", x + rx * math.cos(start + span * i / n),
                y + ry * math.sin(start + span * i / n)) for i in range(n + 1)]
        if mode == "pie":
            seg.append(("L", x, y))
            self._path([seg], [True])
        elif mode == "chord":
            self._path([seg], [True])
        else:
            # open arc: filled like a chord, but the outline stays open
            if self._style.fill is not None:
                self._add("path", {"subpaths": [seg], "closed": [True], "evenodd": False},
                          replace(self._style, stroke=None))
            if self._style.stroke is not None:
                self._path([seg], [False], fill=False)

    @api("Formen")
    def triangle(self, x1, y1, x2, y2, x3, y3):
        """Dreieck aus drei Punkten."""
        self._path([[("M", x1, y1), ("L", x2, y2), ("L", x3, y3)]], [True])

    @api("Formen")
    def quad(self, x1, y1, x2, y2, x3, y3, x4, y4):
        """Viereck aus vier Punkten."""
        self._path([[("M", x1, y1), ("L", x2, y2), ("L", x3, y3), ("L", x4, y4)]], [True])

    @api("Formen")
    def polygon(self, points, close=True):
        """Polygon aus einer Liste von (x, y)-Punkten."""
        pts = list(points)
        if len(pts) < 2:
            return
        self._path([[("M", *pts[0])] + [("L", *p) for p in pts[1:]]], [close])

    @api("Formen")
    def polyline(self, points):
        """Offene Linie durch eine Liste von (x, y)-Punkten (ohne Füllung)."""
        pts = list(points)
        if len(pts) < 2:
            return
        self._path([[("M", *pts[0])] + [("L", *p) for p in pts[1:]]], [False], fill=False)

    @api("Formen")
    def bezier(self, x1, y1, cx1, cy1, cx2, cy2, x2, y2):
        """Kubische Bézierkurve mit zwei Kontrollpunkten."""
        self._path([[("M", x1, y1), ("C", cx1, cy1, cx2, cy2, x2, y2)]], [False])

    @api("Formen")
    def curve(self, points, closed=False, tension=0.5):
        """Glatte Kurve durch alle Punkte (Catmull-Rom); tension 0 … 1."""
        pts = [tuple(p) for p in points]
        if len(pts) < 2:
            return
        self._path([_catmull_rom(pts, closed, tension)], [closed])

    # ------------------------------------------------------------------ custom shapes
    @api("Eigene Formen")
    def begin_shape(self, kind=None):
        """Beginnt eine eigene Form; kind: None (Polygon), POINTS oder LINES."""
        self._shape = {"kind": kind, "subpaths": [[]], "curve": [], "contour": False}

    def _flush_curve(self):
        sh = self._shape
        if not sh["curve"]:
            return
        sub = sh["subpaths"][-1]
        pts = sh["curve"]
        sh["curve"] = []
        if len(pts) == 1:
            sub.append(("L" if sub else "M", *pts[0]))
            return
        segs = _catmull_rom(pts, False, 0.5)
        if sub:
            segs[0] = ("L", *pts[0])
        sub.extend(segs)

    def _need_shape(self):
        if self._shape is None:
            raise SketchError("vertex() ohne begin_shape()")
        return self._shape

    @api("Eigene Formen")
    def vertex(self, x, y):
        """Eckpunkt der aktuellen Form."""
        sh = self._need_shape()
        self._flush_curve()
        sub = sh["subpaths"][-1]
        sub.append(("L" if sub else "M", x, y))

    @api("Eigene Formen")
    def curve_vertex(self, x, y):
        """Punkt einer glatten Kurve (alle curve_vertex-Punkte werden weich verbunden)."""
        self._need_shape()["curve"].append((x, y))

    @api("Eigene Formen")
    def bezier_vertex(self, cx1, cy1, cx2, cy2, x, y):
        """Bézier-Segment vom letzten Punkt nach (x, y)."""
        sh = self._need_shape()
        self._flush_curve()
        sh["subpaths"][-1].append(("C", cx1, cy1, cx2, cy2, x, y))

    @api("Eigene Formen")
    def quadratic_vertex(self, cx, cy, x, y):
        """Quadratisches Bézier-Segment vom letzten Punkt nach (x, y)."""
        sh = self._need_shape()
        self._flush_curve()
        sub = sh["subpaths"][-1]
        if not sub:
            raise SketchError("quadratic_vertex() braucht vorher einen vertex()")
        last = sub[-1][-2:]
        c1 = (last[0] + 2 / 3 * (cx - last[0]), last[1] + 2 / 3 * (cy - last[1]))
        c2 = (x + 2 / 3 * (cx - x), y + 2 / 3 * (cy - y))
        sub.append(("C", *c1, *c2, x, y))

    @api("Eigene Formen")
    def begin_contour(self):
        """Beginnt ein Loch innerhalb der Form."""
        sh = self._need_shape()
        self._flush_curve()
        sh["subpaths"].append([])
        sh["contour"] = True

    @api("Eigene Formen")
    def end_contour(self):
        """Beendet das Loch."""
        self._flush_curve()

    @api("Eigene Formen")
    def end_shape(self, close=False):
        """Beendet die Form; end_shape(CLOSE) schließt sie."""
        sh = self._need_shape()
        self._flush_curve()
        self._shape = None
        subs = [s for s in sh["subpaths"] if s]
        if not subs:
            return
        if sh["kind"] == "points":
            for s in subs:
                for seg in s:
                    self.point(*seg[-2:])
            return
        if sh["kind"] == "lines":
            pts = [seg[-2:] for s in subs for seg in s]
            for a, b in zip(pts[::2], pts[1::2]):
                self.line(*a, *b)
            return
        closed = [bool(close)] + [True] * (len(subs) - 1)
        self._path(subs, closed, evenodd=len(subs) > 1, fill=True)

    # ------------------------------------------------------------------ text & image
    @api("Text & Bild")
    def text(self, s, x, y):
        """Schreibt Text an (x, y)."""
        self._add("text", {"s": str(s), "x": x, "y": y})

    @api("Text & Bild")
    def text_size(self, size):
        """Schriftgröße."""
        self._style = replace(self._style, text_size=float(size))

    @api("Text & Bild")
    def text_font(self, font):
        """Schriftart, z. B. "Georgia" oder "monospace"."""
        self._style = replace(self._style, text_font=str(font))

    @api("Text & Bild")
    def text_align(self, h, v=None):
        """Ausrichtung: LEFT/CENTER/RIGHT und optional TOP/CENTER/BOTTOM/BASELINE."""
        self._style = replace(self._style, text_align=h, text_valign=v or self._style.text_valign)

    @api("Text & Bild")
    def text_style(self, style):
        """NORMAL, BOLD, ITALIC oder BOLDITALIC."""
        self._style = replace(self._style, text_style=style)

    @api("Text & Bild")
    def image(self, img, x, y, w=None, h=None, smooth=True):
        """Zeichnet ein Bild: numpy-Array (H×W, H×W×3/4; float 0–1 oder 0–255), PIL-Bild oder Liste."""
        data, iw, ih = to_png(img)
        if w is None and h is None:
            w, h = iw, ih
        elif h is None:
            h = w * ih / iw
        elif w is None:
            w = h * iw / ih
        self._add("image", {"png": data, "x": x, "y": y, "w": w, "h": h, "smooth": smooth})

    # ------------------------------------------------------------------ images & data
    @api("Bilder & Daten")
    def load_image(self, path):
        """Bild laden (PNG, JPG …) aus dem Skizzen- oder daten/-Ordner, oder "beispiel:kugeln"/"beispiel:portrait"."""
        from .raster import load_image
        return load_image(path)

    @api("Ton & Interaktion")
    def live_image(self, name="", fallback="beispiel:kugeln"):
        """Neuestes Bild aus einem verbundenen Programm: live_image("cables") oder live_image("touchdesigner").
        Ohne Verbindung kommt das Ersatzbild, mit fallback=None gibt es None. Ergibt ein Bild wie load_image()."""
        from ..live.stream import live_image
        return live_image(name, fallback)

    @api("Bilder & Daten")
    def load_csv(self, path, delimiter=None, numbers=True):
        """CSV als Liste von Dicts; Zahlen (auch 12,5) werden umgewandelt. Beispiel: "beispiel:temperaturen.csv"."""
        from .data import load_csv
        return load_csv(path, delimiter, numbers)

    @api("Bilder & Daten")
    def load_json(self, path):
        """JSON-Datei laden (Beispiel: "beispiel:zufall.json")."""
        from .data import load_json
        return load_json(path)

    @api("Bilder & Daten")
    def load_text(self, path):
        """Textdatei als String."""
        from .data import load_text
        return load_text(path)

    @api("Bilder & Daten")
    def load_lines(self, path):
        """Textdatei als Liste von Zeilen."""
        from .data import load_lines
        return load_lines(path)

    @api("Bilder & Daten")
    def load_svg(self, path):
        """SVG-Datei laden → Formen mit Punktlisten (.shapes, .width, .height)."""
        from .svgimport import load_svg
        return load_svg(path)

    @api("Bilder & Daten")
    def draw_svg(self, svg, x=0, y=0, w=None, h=None, keep_style=True):
        """Geladene SVG zeichnen (optional auf Breite w / Höhe h skaliert, eigene Farben mit keep_style=False)."""
        from .svgimport import SvgDrawing, load_svg
        if not isinstance(svg, SvgDrawing):
            svg = load_svg(svg)
        sx = (w / svg.width) if w else (h / svg.height if h else 1.0)
        sy = (h / svg.height) if h else sx
        with self.push():
            self.translate(x, y)
            self.scale(sx, sy)
            for shape in svg.shapes:
                if keep_style:
                    self._style = replace(self._style, fill=shape.fill, stroke=shape.stroke,
                                          weight=shape.stroke_width)
                subs = [[("M", *pts[0])] + [("L", *p) for p in pts[1:]] for pts, _ in shape.paths]
                self._path(subs, [cl for _, cl in shape.paths], evenodd=len(subs) > 1)

    @api("Bilder & Daten")
    def apply_edits(self, file):
        """Änderungen aus Inkscape, Illustrator, Affinity oder Figma auf die Zeichnung anwenden; gehört ans Ende der Skizze."""
        from .edits import apply, load_edits
        self._flush3d()
        self.items = apply(self.items, load_edits(file), self.width, self.height)

    @api("Bilder & Daten")
    def text_paths(self, s, x, y, size=None, font=None, align=None):
        """Text als Liste geschlossener Punktlisten (Buchstaben-Umrisse) – ideal für Plotter und Effekte."""
        from .fonts import text_paths
        return text_paths(s, x, y, size or self._style.text_size, self._font_name(font),
                          align or self._style.text_align)

    @api("Bilder & Daten")
    def text_points(self, s, x, y, size=None, spacing=6, font=None, align=None):
        """Gleichmäßig verteilte Punkte auf den Umrissen eines Textes → Liste (x, y, Richtung).

        font="linie" nimmt die eingebaute Linienschrift, ebenso, wenn es keine Schriftdatei gibt (im Browser).
        """
        from .algorithms.lettering import line_text, path_points
        from .fonts import _font_index, text_paths
        size, align = size or self._style.text_size, align or self._style.text_align
        is_file = bool(font) and str(font).lower().endswith((".ttf", ".ttc", ".otf"))
        if font == "linie" or not (is_file or _font_index()):
            paths, closed = line_text(s, x, y, size, align), False
        else:
            paths, closed = text_paths(s, x, y, size, self._font_name(font), align), True
        return [p for path in paths for p in path_points(path, spacing, closed=closed)]

    @api("Bilder & Daten")
    def text_shape(self, s, x, y, size=None, font=None, align=None):
        """Text als echte Form (mit fill/stroke) – erscheint so auch im Plotter-Export und in Blender."""
        polys = self.text_paths(s, x, y, size, font, align)
        if polys:
            subs = [[("M", *p[0])] + [("L", *q) for q in p[1:]] for p in polys]
            self._path(subs, [True] * len(subs), evenodd=True)

    @api("Text & Bild")
    def stroke_text(self, s, x, y, size=None, font="sans", align=None, spacing=0.0):
        """Text in einer Einstrich-Schrift: Buchstaben als einfache Linien, ideal für Stiftplotter und Laser.
        font: siehe stroke_fonts(). Gezeichnet mit stroke(); gibt die Linien zurück."""
        lines = self.stroke_text_paths(s, x, y, size, font, align, spacing)
        self._strokes(lines)
        return lines

    @api("Text & Bild")
    def stroke_text_paths(self, s, x, y, size=None, font="sans", align=None, spacing=0.0):
        """Wie stroke_text(), aber nur die Punktlisten, ohne zu zeichnen."""
        from .strokefont import stroke_paths
        return stroke_paths(s, x, y, float(size or self._style.text_size), font, align or self._style.text_align,
                            float(spacing))

    @api("Text & Bild")
    def stroke_fonts(self):
        """Namen der Einstrich-Schriften: sans, serif, schreibschrift, fraktur …"""
        from .strokefont import fonts
        return fonts()

    def _font_name(self, font):
        if font:
            return font
        first = self._style.text_font.split(",")[0].strip().strip('"')
        from .fonts import find_font
        from .data import DataError
        try:
            find_font(first)
            return first
        except DataError:
            return None

    # ------------------------------------------------------------------ pixels & filters
    @api("Pixel & Filter")
    def create_image(self, w, h, *c):
        """Neues Bild w × h Pixel (für Pixel-Algorithmen; .pixels, .set_pixels, .get, .set)."""
        from .raster import create_image
        return create_image(w, h, *c)

    @api("Pixel & Filter")
    def snapshot(self, scale=None):
        """Bisher Gezeichnetes als Bild (z. B. für Feedback-Effekte: im nächsten Bild wieder mit image() zeichnen)."""
        from .export import PillowCanvas, px_per_unit
        from .raster import Img, _pil
        _pil()                                   # friendly error if Pillow is missing
        self._flush3d()
        scale = scale or px_per_unit(self, dpi=150)
        canvas = PillowCanvas(self.width, self.height, scale)
        canvas.draw(self.arranged())
        return Img(canvas.image())

    @api("Pixel & Filter")
    def capture(self, *background, scale=1.0):
        """Fängt Gezeichnetes als Bild ein, statt es auf die Leinwand zu setzen:
        with capture() as bild: circle(…)  – danach image(bild, 0, 0) oder pixel_sort(bild). Ohne Farbe durchsichtig."""
        return _CaptureContext(self, background, scale)

    @api("Pixel & Filter")
    def to_image(self, data):
        """Macht aus einem Feld (z. B. .field() einer Simulation, colorize()) ein Bild mit .filter(), .brightness() …"""
        from .raster import to_image
        return to_image(data)

    @api("Pixel & Filter")
    def filter(self, kind, amount=None):
        """Filter auf die ganze Leinwand (in einer Ebene: nur auf diese): BLUR, GRAIN, POSTERIZE, THRESHOLD, INVERT, GRAY, PIXELATE, DITHER, …"""
        if callable(kind) or kind is None:            # Python's built-in filter(function, iterable)
            import builtins
            return builtins.filter(kind, amount)
        img = self._take_picture().filter(kind, amount, seed=self.rng.randrange(1 << 30))
        data, _, _ = to_png(img)
        self._put_picture(data)

    # ------------------------------------------------------------------ animation
    @api("Animation")
    def animation(self, frames=None, fps=None):
        """Länge und Tempo der Animation: animation(frames=240, fps=30). Gilt, wenn draw() definiert ist."""
        if frames is not None:
            self.anim_frames = max(1, int(frames))
            self._frames_explicit = True
        if fps is not None:
            self.anim_fps = max(1.0, float(fps))
        self._update_ns(frames=self.anim_frames, fps=self.anim_fps)

    def finalize_timing(self):
        """After setup: a synced sound decides the length (unless frames were set explicitly)."""
        if self._audio_sync is not None and not self._frames_explicit:
            self.anim_frames = self._audio_sync.frames(self.anim_fps)
            self._update_ns(frames=self.anim_frames)

    @api("Animation")
    def frame_rate(self, fps):
        """Bilder pro Sekunde (Standard 30)."""
        self.animation(fps=fps)

    @api("Animation")
    def duration(self, seconds):
        """Länge in Sekunden (setzt frames = Sekunden × fps)."""
        self.animation(frames=round(float(seconds) * self.anim_fps))

    # ------------------------------------------------------------------ geometry (hatching, shapely)
    @api("Geometrie")
    def circle_shape(self, x, y, d, detail=72):
        """Kreis als Punktliste – für Schraffur und shape_union() & Co."""
        r = d / 2
        return [(x + r * math.cos(math.tau * i / detail), y + r * math.sin(math.tau * i / detail))
                for i in range(int(detail))]

    @api("Geometrie")
    def rect_shape(self, x, y, w, h):
        """Rechteck als Punktliste."""
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]

    @api("Geometrie")
    def hatch(self, shape, spacing=4, angle=0.0, offset=0.0):
        """Schraffiert eine Form mit parallelen Linien (Löcher bleiben frei) – ideal für Plotter.
        shape: Punktliste, Liste von Ringen oder shapely-Geometrie. Gibt die Linien zurück."""
        from .geometry2d import hatch_lines
        lines = hatch_lines(shape, float(spacing), float(angle), float(offset))
        if lines and self._style.stroke is not None:
            self._path([[("M", *a), ("L", *b)] for a, b in lines], [False] * len(lines), fill=False)
        return lines

    @api("Geometrie")
    def fill_lines(self, shape, style="schraffur", spacing=4, angle=math.pi / 4, inset=0.0):
        """Füllt eine Form mit Strichen: style = "schraffur", "kreuz", "spirale", "konturen" oder "punkte".
        Löcher bleiben frei, inset = Abstand zum Rand. „konturen“ braucht shapely. Gibt die Linien zurück."""
        from .fills import fill_paths
        from .geometry2d import _rings_any
        lines = fill_paths(_rings_any(shape), style, float(spacing), math.degrees(float(angle)), float(inset),
                           self.rng.randrange(2 ** 31) if style == "punkte" else 1)
        self._strokes(lines)
        return lines

    def _strokes(self, lines):
        if lines and self._style.stroke is not None:
            self._path([[("M", *p[0])] + [("L", *q) for q in p[1:]] for p in lines], [False] * len(lines), fill=False)

    @api("Geometrie")
    def shape_union(self, *shapes):
        """Vereinigung mehrerer Formen (braucht shapely) → Geometrie für draw_geometry()/hatch()."""
        from .geometry2d import union
        return union(*shapes)

    @api("Geometrie")
    def shape_difference(self, a, b):
        """a ohne b (braucht shapely)."""
        from .geometry2d import difference
        return difference(a, b)

    @api("Geometrie")
    def shape_intersection(self, a, b):
        """Schnittmenge von a und b (braucht shapely)."""
        from .geometry2d import intersection
        return intersection(a, b)

    @api("Geometrie")
    def offset_shape(self, shape, d, join="round"):
        """Form um d vergrößern (d < 0: verkleinern) – für Konturlinien (braucht shapely)."""
        from .geometry2d import offset
        return offset(shape, d, join)

    @api("Geometrie")
    def draw_geometry(self, geom):
        """Zeichnet eine shapely-Geometrie (Flächen mit Löchern, Linien) oder eine Punktliste."""
        from .geometry2d import rings_of, to_geometry
        if not hasattr(geom, "geom_type"):
            geom = to_geometry(geom)
        parts = rings_of(geom)
        areas = [(pts, c) for pts, c in parts if c and len(pts) >= 3]
        lines = [(pts, c) for pts, c in parts if not c and len(pts) >= 2]
        if areas:
            self._path([[("M", *pts[0])] + [("L", *q) for q in pts[1:]] for pts, _ in areas],
                       [True] * len(areas), evenodd=True)
        if lines:
            self._path([[("M", *pts[0])] + [("L", *q) for q in pts[1:]] for pts, _ in lines],
                       [False] * len(lines), fill=False)

    # ------------------------------------------------------------------ GPU shaders
    def _shader_uniforms(self, x, y, w, h, s):
        ns = self.ns or {}
        mx, my = float(ns.get("mouse_x", 0.0)), float(ns.get("mouse_y", 0.0))
        pressed = bool(ns.get("mouse_is_pressed", False))
        fps = float(ns.get("fps", self.anim_fps)) or 30.0
        return {"iTime": float(ns.get("time", 0.0)), "iTimeDelta": 1.0 / fps,
                "iFrame": int(ns.get("frame_count", 1)) - 1,
                "iMouse": ((mx - x) * s, (y + h - my) * s, 1.0 if pressed else 0.0, 0.0)}

    @api("Shader")
    def create_shader(self, source, name="Shader"):
        """GLSL-Fragment-Shader im Shadertoy-Stil: void mainImage(out vec4 fragColor, in vec2 fragCoord).
        Fertige Uniforms: iResolution, iTime, iFrame, iMouse, iChannel0–3. Läuft auf der Grafikkarte."""
        from .shader import Shader
        return Shader(str(source), name)

    @api("Shader")
    def load_shader(self, path):
        """Shader aus einer Datei (.frag/.glsl) im Skizzen- oder daten/-Ordner laden."""
        from .data import read_text
        from .shader import Shader
        return Shader(read_text(path), str(path))

    @api("Shader")
    def shader_image(self, sh, x=0, y=0, w=None, h=None, scale=None, **uniforms):
        """Zeichnet den Shader als Bild (Standard: ganze Leinwand). Eigene Uniforms als Schlüsselwörter:
        shader_image(sh, zoom=2.0, farbe="#ff0080"). Bilder gehen als iChannel0=img hinein."""
        from .export import shader_scale
        from .shader import render, to_png
        w = self.width - x if w is None else w
        h = self.height - y if h is None else h
        s = float(scale or shader_scale(self))
        pw, ph = max(1, round(w * s)), max(1, round(h * s))
        rgba = render(sh, pw, ph, {**self._shader_uniforms(x, y, w, h, pw / w), **uniforms})
        self._add("image", {"png": to_png(rgba, pw, ph), "x": x, "y": y, "w": w, "h": h, "smooth": True})

    @api("Shader")
    def apply_shader(self, sh, scale=None, **uniforms):
        """Shader auf die ganze Leinwand anwenden: das bisher Gezeichnete ist iChannel0 (Nachbearbeitung, Feedback)."""
        from .export import shader_scale
        from .shader import render, to_png
        s = float(scale or shader_scale(self))
        canvas = self._take_picture(s)
        pw, ph = canvas.width, canvas.height
        rgba = render(sh, pw, ph, {**self._shader_uniforms(0, 0, self.width, self.height, pw / self.width),
                                   "iChannel0": canvas, **uniforms})
        self._put_picture(to_png(rgba, pw, ph))

    # ------------------------------------------------------------------ GPU particles (WebGPU)
    def _gpu_picture(self, render, x, y, w, h, scale):
        """Render pixels with render(pixel_width, pixel_height) and add them as an image."""
        from .export import px_per_unit
        from .gpu import picture_size
        from .shader import to_png
        w = self.width - x if w is None else w
        h = self.height - y if h is None else h
        pw, ph = picture_size(w, h, scale or px_per_unit(self, dpi=96))
        self._add("image", {"png": to_png(render(pw, ph), pw, ph), "x": x, "y": y, "w": w, "h": h, "smooth": True})

    @api("GPU-Partikel")
    def create_gpu_particles(self, count=500_000, start="zufall", colors=None, drag=0.96, bounds="rand", life=0,
                             wgsl=None, fallback=None):
        """Bis zu 8 Millionen Teilchen auf der Grafikkarte (WebGPU, braucht numpy; ohne WebGPU rechnet der Prozessor
        mit weniger). start: "zufall", "kreis", "ring", "mitte", Punkte oder ein Bild. bounds: "rand" (läuft drüben
        weiter), "abprallen", "offen". life: mittlere Lebensdauer in Schritten (0 = ewig). colors: feste Farben.
        Kräfte: .curl(stärke, scale) .attract(x, y, stärke, radius) .swirl(…) .gravity(x, y) .go_home(stärke),
        .clear_forces(); dann .step(). wgsl: eigene Kraft fn force(pos, vel, time, id) -> vec2f."""
        from .gpu import GPUParticles
        return GPUParticles(count, self.width, self.height, start, colors, drag, bounds, life, wgsl, fallback, self.rng)

    @api("GPU-Partikel")
    def draw_gpu_particles(self, particles, colors=None, background=None, trail=0.0, brightness=1.0, glow=0.0,
                           speed=4.0, scale=None):
        """Zeichnet die Teilchen als Bild über die ganze Leinwand. colors: Farbverlauf nach Tempo (speed = Tempo der
        letzten Farbe), ohne Angabe die eigenen Farben. trail: Nachleuchten 0–0.99, glow: dichte Stellen werden weiß."""
        self._gpu_picture(lambda pw, ph: particles.render(pw, ph, colors, background, trail, brightness, glow, speed),
                          0, 0, None, None, scale)

    @api("GPU-Partikel")
    def create_fractal_form(self, form="tetraeder", maps=5):
        """Form für draw_fractal_cloud(): "tetraeder", "oktaeder", "schwamm" (Menger), "kreuz" (Vicsek), "zufall"
        (maps Abbildungen) oder eine Liste von (Verkleinerung, (rx, ry, rz), (x, y, z))."""
        from .gpu import FractalForm
        return FractalForm.make(form, maps, self.rng)

    @api("GPU-Partikel")
    def draw_fractal_cloud(self, form, to=None, morph=0.0, count=1_000_000, rotate=(0.0, 0.0, 0.0), zoom=1.0,
                           colors=None, background=None, light=(-0.5, -0.8, 0.6), ao=1.0, shadow=1.0, ambient=0.35,
                           fog=0.25, brightness=1.0, x=0, y=0, w=None, h=None, scale=None):
        """3D-Fraktal aus Millionen beleuchteter Punkte (WebGPU, braucht numpy). to + morph (0–1): Übergang zu einer
        zweiten Form. rotate: Winkel um x (Neigung), y (Drehteller), z. light: Richtung zum Licht. ao: dunkle Winkel, shadow: Schatten."""
        from .gpu import FractalForm, GPUError, limit_count, render_cloud
        for f in (form, to):
            if not (isinstance(f, FractalForm) or (f is None and f is to)):
                raise GPUError("draw_fractal_cloud(): Formen entstehen mit create_fractal_form().")
        if self._cloud_count is None or self._cloud_count[0] != count:      # check (and tell) only once
            self._cloud_count = (count, limit_count(count, "draw_fractal_cloud()"))
        n = self._cloud_count[1]
        self._gpu_picture(lambda pw, ph: render_cloud(form, to, morph, pw, ph, n, int(self.seed) & 0xFFFFF, rotate, zoom,
                                                      colors, background, light, ao, shadow, ambient, fog, brightness),
                          x, y, w, h, scale)

    # ------------------------------------------------------------------ galaxy
    @api("GPU-Partikel")
    def create_galaxy(self, stars=1_000_000, arms=2, twist=3.2, strength=0.8, bulge=0.6, bar=0.0, thickness=1.0,
                      young=0.5, nebula=0.6, haze=0.5, dust=0.6):
        """Spiralgalaxie aus bis zu 8 Millionen Sternen (WebGPU, braucht numpy). arms: Arme, twist: Windung,
        strength: Deutlichkeit der Arme, bulge: Kern, bar: Balken 0–1, young: blaue Sterne, nebula: rosa Nebel, dust: Staub.
        .turn(0.01) lässt Zeit vergehen; .camera(abstand, tilt, angle) stellt die Kamera, .move() und .look() fliegen;
        .stars(3000, width, height) liefert Punkte (x, y, Helligkeit, Art) für den Plotter. Zeichnen: draw_galaxy()."""
        from .galaxy import Galaxy
        return Galaxy(stars, arms, twist, strength, bulge, bar, thickness, young, nebula, haze, dust,
                      seed=self.rng.getrandbits(20))

    @api("GPU-Partikel")
    def draw_galaxy(self, galaxy, exposure=1.0, auto=True, bloom=1.0, spikes=0.5, film=0.0, colors=None,
                    background=None, x=0, y=0, w=None, h=None, scale=None):
        """Zeichnet die Galaxie als Bild. auto: Belichtung passt sich an, bloom: Überstrahlen, spikes: Strahlen heller
        Sterne, film: dunkle Ecken und Korn. colors: vier Farben für Kern, Scheibe, junge Sterne und Nebel."""
        self._gpu_picture(lambda pw, ph: galaxy.render(pw, ph, exposure, auto, bloom, spikes, film, colors, background),
                          x, y, w, h, scale)

    @api("GPU-Partikel")
    def galaxy_control(self, galaxy):
        """Durch die Galaxie fliegen (im Studio im Live-Modus): ziehen = umkreisen, Mausrad = näher, W A S D = fliegen,
        Leertaste/C = hoch/runter, Q/E = rollen, Umschalttaste = schneller, Doppelklick = zu einem Stern, X = loslassen."""
        galaxy.control(self.input, self.keys_down, self.input_events, self.width, self.height)

    @api("GPU-Partikel")
    def gpu_info(self):
        """Text, worauf GPU-Partikel gerade rechnen, z. B. „WebGPU: NVIDIA …“ oder „Prozessor (numpy)“."""
        from .gpu import info
        return info()

    # ------------------------------------------------------------------ sound & interaction
    @api("Ton & Interaktion")
    def key_is_down(self, key):
        """Wird diese Taste gerade gehalten? Auch mehrere zugleich: key_is_down("w"), "shift", "arrowleft", " "."""
        return str(key).lower() in self.keys_down

    @api("Ton & Interaktion")
    def load_audio(self, path, sync=True):
        """Ton laden (WAV, mit ffmpeg auch MP3/OGG/…) → .level(), .spectrum(16), .bass(), .beat(), .waveform().
        sync=True: Animation dauert so lang wie der Ton, und der Ton kommt ins Video. Beispiel: "beispiel:beat.wav"."""
        from .audio import load_audio
        a = load_audio(str(path), self)
        if path not in self.audio_sources:
            self.audio_sources.append(str(path))
        if sync:
            self._audio_sync = a
            self.anim_frames = a.frames(self.anim_fps)
            self._update_ns(frames=self.anim_frames)
        return a

    @api("Ton & Interaktion")
    def tempo(self, bpm, beats_per_bar=4):
        """Tempo für beat, beat_phase und on_beat(): tempo(128). Live gilt der Takt aus dem Studio (Tap, Ableton Link)."""
        bpm = float(bpm)
        if not 1 <= bpm <= 999:
            raise SketchError("tempo(): bpm muss zwischen 1 und 999 liegen")
        self.bpm = bpm
        self.beats_per_bar = max(1, int(beats_per_bar))

    @api("Ton & Interaktion")
    def beat_pulse(self, sharpness=6.0):
        """Lichtblitz im Takt: 1 genau auf dem Schlag, klingt bis zum nächsten ab (größer = kürzer)."""
        return math.exp(-float(sharpness) * (self.beat % 1.0))

    @api("Ton & Interaktion")
    def osc(self, address, default=0.0):
        """Letzter Wert einer OSC-Nachricht (z. B. aus TouchDesigner): osc("/td/level", 0). Studio mit --osc-in starten."""
        v = self._osc.get(address)
        if v is None:
            return default
        return v[0] if len(v) == 1 else list(v)

    @api("Ton & Interaktion")
    def osc_send(self, address, *values):
        """OSC-Nachricht senden (z. B. an TouchDesigner): osc_send("/plotart/x", mouse_x). Studio mit --osc-out starten."""
        self._osc_out.append((str(address), [v if isinstance(v, (int, float, str)) else float(v) for v in values]))

    @api("Ton & Interaktion")
    def leds(self, colors, brightness=1.0):
        """Farben an einen LED-Streifen schicken, eine je LED: leds([hsb(i * 6) for i in range(60)]). Ziel unter Einstellungen > Verbindungen."""
        k = max(0.0, min(1.0, float(brightness)))
        out = []
        for c in colors:
            r, g, b, a = self._c(tuple(c) if isinstance(c, (tuple, list)) else (c,)).rgba
            out += [int(max(0, min(255, v * k * a / 255)) + 0.5) for v in (r, g, b)]
        self._osc_out.append(("/leds", [bytes(out).hex()]))

    @api("Ton & Interaktion")
    def midi(self, cc, default=0.0, channel=None):
        """Wert 0–1 eines MIDI-Reglers (Control Change cc) – im Studio-Live-Modus mit angeschlossenem Controller."""
        m = self.input.get("midi") or {}
        v = m.get(f"{channel}:{cc}" if channel is not None else str(cc))
        return default if v is None else float(v)

    @api("Ton & Interaktion")
    def webcam(self, mirror=True):
        """Aktuelles Kamerabild als Bild (Studio: Bereich „Eingänge“). Ohne Kamera ein Beispielbild."""
        from .live_inputs import camera_image
        return camera_image(mirror)

    @api("Ton & Interaktion")
    def webcam_on(self):
        """True, wenn gerade ein Kamerabild ankommt."""
        from .live_inputs import CAMERA
        return CAMERA["jpg"] is not None

    @api("Ton & Interaktion")
    def webcam_motion(self, mirror=True):
        """Bewegung vor der Kamera: x, y, menge = webcam_motion() – x und y auf der Leinwand, menge 0–1."""
        from .live_inputs import CAMERA
        x, y, amount = CAMERA["motion"]
        return (1 - x if mirror else x) * self.width, y * self.height, amount

    @api("Ton & Interaktion")
    def sensor(self, name=0, default=0.0, low=None, high=None):
        """Messwert eines Arduino (Name oder Nummer): sensor("licht"). Mit low und high auf 0–1 umgerechnet."""
        from .live_inputs import sensor_value
        return sensor_value(name, default, low, high)

    @api("Animation")
    def no_loop(self):
        """draw() nur einmal ausführen – die Skizze ist dann ein Standbild."""
        self.looping = False

    @api("Animation")
    def loop(self):
        """draw() wieder für jedes Bild ausführen (Standard)."""
        self.looping = True

    @api("Animation")
    def loop_noise(self, x, y, t, speed=1.0):
        """Noise, das sich bei t = 1 nahtlos wiederholt – ideal für Endlos-Loops (t = 0 … 1)."""
        t = t % 1.0
        return (1 - t) * self.noise(x, y, t * speed) + t * self.noise(x, y, (t - 1) * speed)

    # ------------------------------------------------------------------ randomness
    @api("Zufall & Noise")
    def random(self, a=None, b=None):
        """random() → 0…1, random(10) → 0…10, random(3, 7), random([liste]) → zufälliges Element."""
        if a is None:
            return self.rng.random()
        if isinstance(a, (list, tuple, str, range)):
            return self.rng.choice(a)
        if b is None:
            return self.rng.random() * a
        return a + self.rng.random() * (b - a)

    @api("Zufall & Noise")
    def random_int(self, a, b=None):
        """Ganze Zufallszahl: random_int(6) → 0…5, random_int(1, 6) → 1…6."""
        if b is None:
            return self.rng.randrange(int(a))
        return self.rng.randint(int(a), int(b))

    @api("Zufall & Noise")
    def random_gaussian(self, mean=0.0, sd=1.0):
        """Normalverteilte Zufallszahl."""
        return self.rng.gauss(mean, sd)

    @api("Zufall & Noise")
    def random_choice(self, seq, weights=None):
        """Zufälliges Element, optional gewichtet."""
        if weights is None:
            return self.rng.choice(list(seq))
        return self.rng.choices(list(seq), weights=weights)[0]

    @api("Zufall & Noise")
    def chance(self, p):
        """True mit Wahrscheinlichkeit p (0 … 1)."""
        return self.rng.random() < p

    @api("Zufall & Noise")
    def shuffle(self, seq) -> list:
        """Gibt eine gemischte Kopie der Liste zurück."""
        out = list(seq)
        self.rng.shuffle(out)
        return out

    @api("Zufall & Noise")
    def random_at(self, i, key=0, a=0.0, b=1.0):
        """Feste Zufallszahl zur Nummer i: bleibt in jedem Bild der Animation gleich. key = eigene Reihe."""
        return a + _random.Random(f"{self.seed}:{key}:{i}").random() * (b - a)

    @api("Zufall & Noise")
    def random_seed(self, n):
        """Setzt den Zufalls-Seed neu."""
        self.rng.seed(n)

    @api("Zufall & Noise")
    def noise(self, x, y=0.0, z=None):
        """Perlin-Noise im Bereich 0 … 1 (1D, 2D oder 3D) – weicher Zufall."""
        total, amp, norm, f = 0.0, 1.0, 0.0, 1.0
        p = self._perlin
        for i in range(self._noise_octaves):
            if z is None:
                v = p.noise2(x * f + i * 17.31, y * f - i * 9.73)
            else:
                v = p.noise3(x * f + i * 17.31, y * f - i * 9.73, z * f + i * 3.7)
            total += v * amp
            norm += amp
            amp *= self._noise_falloff
            f *= 2
        v = 0.5 + 0.5 * total / norm
        return 0.0 if v < 0 else 1.0 if v > 1 else v

    @api("Zufall & Noise")
    def noise_detail(self, octaves=4, falloff=0.5):
        """Detailstufen (Oktaven) und Abfall der Noise-Funktion."""
        self._noise_octaves = max(1, int(octaves))
        self._noise_falloff = float(falloff)

    @api("Zufall & Noise")
    def noise_seed(self, n):
        """Neuer Seed nur für noise()."""
        self._perlin = Perlin(int(n))

    # ------------------------------------------------------------------ parameters
    def apply_keys(self, frame: int):
        """Set slider values from their keyframes for image `frame` (1-based), eased between keys."""
        for name, keys in self._param_keys.items():
            v = keyed_value(keys, frame)
            if v is not None:
                self._param_values[name] = v

    @api("Parameter")
    def handle(self, name, x, y):
        """Punkt, der sich im Studio mit der Maus verschieben lässt: p = handle("Sonne", 400, 200), danach circle(p.x, p.y, 90)."""
        return self._handle(name, [(x, y)], False)[0]

    @api("Parameter")
    def handles(self, name, points):
        """Mehrere verschiebbare Punkte: pts = handles("Kurve", [(100, 300), (400, 80), (700, 300)]), danach curve(pts)."""
        return self._handle(name, points, True)

    def _handle(self, name, points, many):
        from .tools import Vector
        name = str(name)
        points = [[float(p[0]), float(p[1])] for p in points]
        if any(p.name == name for p in self.param_specs):
            raise SketchError(f"handle(): „{name}“ heißt schon ein Regler. Bitte einen anderen Namen wählen.")
        now = _points(self._param_values.get(name)) or points
        if not many:
            now = now[:1]
        self.handles_used[name] = {"name": name, "points": now, "default": points, "many": many,
                                   "matrix": list(self._matrix)}
        return [Vector(x, y) for x, y in now]

    @api("Parameter")
    def param(self, name, default, min=None, max=None, step=None, options=None, label=None, help=""):
        """Regler im Studio: n = param("Anzahl", 40, 1, 200). Mit options=[…] wird es eine Auswahl."""
        label = label or name
        existing = next((p for p in self.param_specs if p.name == name), None)
        if existing is None:
            if options is not None:
                opts = [o if isinstance(o, (tuple, list)) else (o, o) for o in options]
                opts = [(str(v), str(lab)) for v, lab in opts]
                spec = Param(name, label, str(default), choices=opts, help=help)
            elif isinstance(default, bool) or (isinstance(default, str) and default.startswith("#")):
                spec = Param(name, label, default, help=help)
            elif isinstance(default, (int, float)):
                is_int = isinstance(default, int) and (step is None or float(step).is_integer())
                lo = 0 if min is None else min
                hi = max if max is not None else (builtins_max(10, default * 3) if is_int else builtins_max(1.0, default * 3))
                st = step if step is not None else (1 if is_int else round((hi - lo) / 200, 6) or 0.001)
                spec = Param(name, label, int(default) if is_int else float(default),
                             lo, hi, st, help=help, kind="int" if is_int else "float")
            else:
                spec = Param(name, label, default, help=help)
            self.param_specs.append(spec)
            existing = spec
        raw = self._param_values.get(name)
        value = existing.parse(raw) if raw is not None else existing.default
        if existing.kind == "choice" and options is not None:
            # return the original (possibly non-string) option value
            for o in options:
                ov = o[0] if isinstance(o, (tuple, list)) else o
                if str(ov) == value:
                    return ov
        return value

    # ------------------------------------------------------------------ editions
    @api("Edition")
    def feature(self, name, value):
        """Merkmal dieser Variante für Editionen (wie bei Art Blocks/fxhash): feature("Palette", "nacht").
        Gibt den Wert unverändert zurück. Seltenheiten zeigt das Studio unter „Merkmale“."""
        name = str(name).strip()
        if not name:
            raise SketchError("feature(): Der Name darf nicht leer sein")
        shown = value                        # stored in a readable, JSON-friendly form
        if isinstance(value, bool) or value is None:
            shown = {True: "ja", False: "nein", None: "–"}[value]
        elif isinstance(value, float):
            shown = round(value, 4)
        elif not isinstance(value, (int, str)):
            shown = str(value)
        self.features[name] = shown
        return value


builtins_max = max


def _points(value) -> list | None:
    """[[x, y], …] from a stored handle; None if it is something else."""
    try:
        out = [[float(x), float(y)] for x, y in value]
    except (TypeError, ValueError):
        return None
    return out if out and all(math.isfinite(v) for p in out for v in p) else None


def _unit(v):
    ln = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) or 1.0
    return (v[0] / ln, v[1] / ln, v[2] / ln)


def _light_args(args, mode):
    """(colour, (x, y, z)) from either (colour, x, y, z) or p5-style (r, g, b, x, y, z)."""
    if len(args) == 6 and all(isinstance(a, (int, float)) for a in args):
        return to_color(args[:3], mode), tuple(float(a) for a in args[3:])
    if len(args) == 4:
        return to_color((args[0],), mode), tuple(float(a) for a in args[1:])
    if len(args) == 3:
        return Color(255, 255, 255), tuple(float(a) for a in args)
    raise SketchError("Licht: (farbe, x, y, z) oder (r, g, b, x, y, z) angeben")


def keyed_value(keys, frame):
    """Value of a keyframed slider at `frame`: smooth (ease in/out) between numeric keys, else stepped."""
    pts = sorted((float(f), v) for f, v in keys if v is not None)
    if not pts:
        return None
    if frame <= pts[0][0]:
        return pts[0][1]
    for (f0, v0), (f1, v1) in zip(pts, pts[1:]):
        if f0 <= frame <= f1:
            if not isinstance(v0, (int, float)) or isinstance(v0, bool) or not isinstance(v1, (int, float)):
                return v0 if frame < f1 else v1
            t = (frame - f0) / (f1 - f0) if f1 > f0 else 1.0
            t = t * t * (3 - 2 * t)
            v = v0 + (v1 - v0) * t
            return round(v) if isinstance(v0, int) and isinstance(v1, int) else v
    return pts[-1][1]


def _num(v: float):
    return int(v) if float(v).is_integer() else v


def _catmull_rom(pts, closed, tension):
    """Catmull-Rom spline through all points → path segments (M + C…).
    tension 0 = straight lines, 0.5 = classic Catmull-Rom, 1 = very round."""
    k = tension / 3
    n = len(pts)
    if closed:
        ext = [pts[-1]] + pts + [pts[0], pts[1 % n]]
    else:
        ext = [pts[0]] + pts + [pts[-1]]
    segs = [("M", *pts[0])]
    count = n if closed else n - 1
    for i in range(count):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        c1 = (p1[0] + (p2[0] - p0[0]) * k, p1[1] + (p2[1] - p0[1]) * k)
        c2 = (p2[0] - (p3[0] - p1[0]) * k, p2[1] - (p3[1] - p1[1]) * k)
        segs.append(("C", *c1, *c2, *p2))
    return segs
