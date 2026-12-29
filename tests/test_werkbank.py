"""Schneller und angenehmer arbeiten: Ebenen, Griffe, Sicherungen, Projektdatei, Bearbeiten im Bild, Warteschlange."""
import io
import re
import unittest

from plotart.sketch import execute, run_sketch
from plotart.sketch.animation import Animation
from plotart.sketch.layers import arrange, clean, ordered

try:
    import PIL  # noqa: F401
    PILLOW = True
except ImportError:
    PILLOW = False

LAYERS = '''
size(100, 100)
background(255)
with layer("A", opacity=0.5):
    circle(10, 10, 5)
rect(0, 0, 9, 9)
layer("B", blend="multiply")
circle(20, 20, 5)
layer("A", opacity=0.5)
circle(30, 30, 5)
layer()
line(0, 0, 9, 9)
'''


class LayerTest(unittest.TestCase):
    def names(self, params=None):
        sk, _, err, _ = execute(LAYERS, params)
        self.assertIsNone(err)
        return [it.layer and str(it.layer) for it in sk.items]

    def test_collected(self):
        self.assertEqual(self.names(), [None, "A", "A", None, "B", None])

    def test_studio_settings(self):
        self.assertEqual(self.names({"__layers__": {"set": {"A": {"hidden": True}}}}), [None, None, "B", None])
        self.assertEqual(self.names({"__layers__": {"order": ["B", "A"]}}), [None, "B", None, "A", "A", None])
        r = run_sketch(LAYERS, {"__layers__": {"set": {"A": {"opacity": 0.2, "blend": "screen"}}}})
        a = next(x for x in r["layers"] if x["name"] == "A")
        self.assertEqual((a["opacity"], a["blend"], a["own"]["opacity"]), (0.2, "screen", 0.5))

    def test_svg_groups(self):
        svg = run_sketch(LAYERS)["svg"]
        self.assertEqual(re.findall(r'inkscape:label="(\w)"', svg), ["A", "B"])
        self.assertIn("opacity:0.5", svg)
        self.assertEqual(svg.count("<g "), svg.count("</g>"))
        self.assertNotIn("inkscape", run_sketch("circle(1, 1, 1)")["svg"])

    def test_same_random_when_hidden(self):
        src = 'with layer("A"):\n    circle(random(9), 1, 1)\nprint(random())'
        self.assertEqual(run_sketch(src)["log"], run_sketch(src, {"__layers__": {"set": {"A": {"hidden": True}}}})["log"])

    def test_hidden_background_leaves_no_trails(self):
        a = Animation('def draw():\n    layer("Grund")\n    background(255)\n    layer("Form")\n    circle(5, 5, 5)\n',
                      {"__layers__": {"set": {"Grund": {"hidden": True}}}})
        a.next_frame()
        fr = a.next_frame()
        self.assertTrue(fr.clears)
        self.assertEqual(len(fr.items), 1)

    def test_errors_and_settings_from_outside(self):
        self.assertIn("Meinst du „multiply“", run_sketch('layer("A", blend="multiplay")')["error"]["message"])
        self.assertEqual(clean({"order": 3, "set": {"A": {"opacity": 7, "blend": "x"}, "B": 1}}),
                         {"order": [], "set": {"A": {"opacity": 1.0}}})
        self.assertEqual(ordered(["a", "b", "c"], ["c", "a", "weg"]), ["c", "b", "a"])
        self.assertEqual(arrange([], {}), [])

    @unittest.skipUnless(PILLOW, "Pillow fehlt")
    def test_png_mixes_layer_as_a_whole(self):
        from plotart.sketch.export import PillowCanvas
        src = ('size(40, 40)\nbackground(255)\nno_stroke()\nfill(0)\n'
               'with layer("A", opacity=0.5):\n    rect(0, 0, 30, 40)\n    rect(10, 0, 30, 40)\n')
        sk, _, err, _ = execute(src)
        self.assertIsNone(err)
        c = PillowCanvas(40, 40, 1)
        c.draw(sk.items)
        img = c.image()
        self.assertEqual(img.getpixel((5, 5)), img.getpixel((20, 5)))       # keine doppelte Deckkraft
        self.assertAlmostEqual(img.getpixel((5, 5))[0], 128, delta=2)

    @unittest.skipUnless(PILLOW, "Pillow fehlt")
    def test_filter_inside_layer(self):
        src = ('background(255)\ncircle(9, 9, 9)\nwith layer("A"):\n    circle(5, 5, 5)\n    filter(BLUR, 2)\n')
        sk, _, err, _ = execute(src)
        self.assertIsNone(err)
        self.assertEqual([it.kind for it in sk.items], ["background", "ellipse", "image"])


class HandleTest(unittest.TestCase):
    SRC = 'translate(5, 0)\np = handle("P", 10, 20)\nq = handles("K", [(1, 2), (3, 4)])\nprint(p.x, len(q))'

    def test_default_and_moved(self):
        r = run_sketch(self.SRC)
        self.assertEqual(r["log"], "10.0 2\n")
        self.assertEqual(r["handles"][0]["matrix"][4], 5.0)
        r = run_sketch(self.SRC, {"P": [[7, 8]], "K": [[0, 0], [1, 1], [2, 2]]})
        self.assertEqual(r["log"], "7.0 3\n")

    def test_bad_values_and_name_clash(self):
        self.assertEqual(run_sketch(self.SRC, {"P": "x", "K": [[1]]})["log"], "10.0 2\n")
        self.assertIn("heißt schon ein Regler", run_sketch('param("P", 1)\nhandle("P", 1, 1)')["error"]["message"])


@unittest.skipUnless(PILLOW, "Pillow fehlt")
class LayersInPrint(unittest.TestCase):
    """The art print has its own renderer: layers must look the same there as in the PNG."""

    SOURCE = """size(200, 200)
background("#ddc8a0")
no_stroke()
with layer("A", opacity=0.5, blend="{blend}"):
    fill("#4060c0")
    rect(20, 20, 100, 100)
    fill("#c04030")
    rect(60, 60, 100, 100)
    fill(255, 255, 0, 128)
    rect(90, 10, 40, 180)
fill("#208040")
rect(140, 140, 40, 40)
"""

    def test_same_colours_as_the_png(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("numpy fehlt")
        from PIL import Image

        from plotart.sketch.export import render_png
        from plotart.prints.raster import FloatRenderer, print_items
        for blend in ("normal", "multiply", "screen", "overlay", "difference", "plus-lighter"):
            with self.subTest(blend):
                sk, _out, err, _ms = execute(self.SOURCE.format(blend=blend))
                self.assertIsNone(err)
                png = np.asarray(Image.open(io.BytesIO(render_png(sk, 1, engine="pillow"))).convert("RGB"), float)
                out = np.concatenate([b for _y, b in FloatRenderer(print_items(sk), (200, 200), (0, 0, 200, 200), (200, 200)).bands(64)]) * 255
                for x, y in ((5, 5), (30, 30), (70, 70), (100, 30), (100, 100), (100, 180), (150, 80), (160, 160)):
                    self.assertLessEqual(abs(png[y, x] - out[y, x]).max(), 3, (x, y, png[y, x], out[y, x]))

    def test_blending_layers_go_into_the_pdf_as_pixels(self):
        try:
            from plotart.prints.compose import Sheet
        except ImportError:
            self.skipTest("numpy fehlt")
        why = lambda source: Sheet.why_not_vector(type("S", (), {"edge": "zoom", "items": execute(source)[0].items}))   # noqa: E731
        self.assertIsNone(why('with layer("A"):\n    circle(50, 50, 20)'))
        self.assertIn("Ebenen", why('with layer("A", opacity=0.5):\n    circle(50, 50, 20)'))


class LayersForOtherPrograms(unittest.TestCase):
    """layer() and the numbered shapes for Inkscape & co. (layered.py) work together."""

    def groups(self, source):
        from plotart.sketch.layered import layered_svg
        svg = layered_svg(execute(source)[0])
        return re.findall(r'<g id="([^"]+)"[^>]*inkscape:label="([^"]+)"([^>]*)>', svg), re.findall(r' id="(form\d+)"', svg)

    def test_a_layer_stays_one_group_with_opacity_and_blending(self):
        groups, ids = self.groups('size(400, 400)\nwith layer("A", opacity=0.5, blend="multiply"):\n    circle(100, 100, 80)\n'
                                  '    fill("red")\n    rect(90, 90, 80, 80)\ntext("x", 300, 300)\n')
        self.assertEqual([(g[1], g[2]) for g in groups], [("A", ' style="mix-blend-mode:multiply;opacity:0.5"'), ("Text", "")])
        self.assertEqual(ids, ["form0", "form1", "form2"])

    def test_loose_shapes_never_slip_into_a_layer_of_the_same_name(self):
        groups, _ = self.groups('size(400, 400)\nwith layer("Text", opacity=0.5):\n    circle(50, 50, 20)\ntext("x", 300, 300)\n')
        self.assertEqual([g[1] for g in groups], ["Text", "Text (2)"])

    def test_too_many_groups_keep_the_layers(self):
        groups, ids = self.groups('size(400, 400)\nwith layer("A", opacity=0.5):\n    circle(200, 200, 90)\n'
                                  'for i in range(60):\n    fill(i)\n    circle(200, 200, 90)\n')
        self.assertEqual([(g[1], g[2]) for g in groups], [("A", ' style="opacity:0.5"'), ("Zeichnung", "")])
        self.assertEqual(len(ids), 61)


if __name__ == "__main__":
    unittest.main()
