"""Farbe & Material (VII): watercolour, marbling, domain warping, colour mixing."""
import importlib.util
import math
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

from plotart.sketch import run_sketch
from plotart.sketch.algorithms.material import Marbling, domain_warp, watercolor
from plotart.sketch.color import color_ramp, lerp_color, mix_paint, to_color

HAS_NUMPY = importlib.util.find_spec("numpy") is not None
ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "plotart" / "sketch" / "examples"


def area(pts):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))) / 2


def simple(field):
    return [[float(v) for v in row] for row in field]


class ColorMixTests(unittest.TestCase):
    def test_ends_are_exact(self):
        for mode in ("rgb", "oklab", "pigment"):
            for a, b in (("#1f5fbf", "#f5b700"), ("#000000", "#ffffff"), ("#0000ff", "#ffff00")):
                self.assertEqual(lerp_color(a, b, 0, mode).hex, a)
                self.assertEqual(lerp_color(a, b, 1, mode).hex, b)
                self.assertEqual(lerp_color(a, a, 0.4, mode).hex, a)

    def test_rgb_stays_the_default(self):
        self.assertEqual(lerp_color("#000000", "#ff8040", 0.5), lerp_color("#000000", "#ff8040", 0.5, "rgb"))
        self.assertEqual(lerp_color("#000000", "#ffffff", 0.5).r, 127.5)

    def test_blue_and_yellow_make_green(self):
        c = lerp_color("#1f5fbf", "#f5b700", 0.5, "pigment")
        self.assertGreater(c.g, c.r + 30)
        self.assertGreater(c.g, c.b + 30)
        rgb = lerp_color("#1f5fbf", "#f5b700", 0.5)
        self.assertLess(rgb.g, rgb.r + 5)

    def test_oklab_grey_keeps_neutral(self):
        c = lerp_color("#000000", "#ffffff", 0.5, "oklab")
        self.assertLess(max(c.r, c.g, c.b) - min(c.r, c.g, c.b), 0.1)
        self.assertAlmostEqual(c.r, 99, delta=1)                     # L = 0.5 is #636363

    def test_mix_paint(self):
        self.assertEqual(mix_paint(["#ff0000", "#00ff00"], [1, 0]).hex, "#ff0000")
        a, b = "#e63a2e", "#1d4e9e"
        self.assertEqual(mix_paint([a, b]).hex, mix_paint([b, a]).hex)
        self.assertEqual(mix_paint([a, b], [2, 2]).hex, mix_paint([a, b]).hex)
        self.assertAlmostEqual(mix_paint([to_color((a,)).alpha(0), b]).a, 0.5)
        for args in (([],), ([a, b], [1]), ([a, b], [0, 0]), ([a, b], [2, -1])):
            with self.assertRaises(ValueError):
                mix_paint(*args)

    def test_ramp_and_unknown_mode(self):
        self.assertEqual(color_ramp(["#1f5fbf", "#f5b700"], 0.5, "pigment").hex,
                         lerp_color("#1f5fbf", "#f5b700", 0.5, "pigment").hex)
        with self.assertRaises(ValueError):
            lerp_color("red", "blue", 0.5, "cmyk")


class WatercolorTests(unittest.TestCase):
    def test_layers_and_seed(self):
        a = watercolor((100, 100, 50), layers=12, rng=random.Random(4))
        self.assertEqual(len(a), 12)
        self.assertEqual(a, watercolor((100, 100, 50), layers=12, rng=random.Random(4)))
        self.assertNotEqual(a[0], a[1])
        self.assertNotEqual(a, watercolor((100, 100, 50), layers=12, rng=random.Random(5)))
        self.assertEqual(len(watercolor((0, 0, 1), layers=1, rng=random.Random(1))), 1)

    def test_spread_zero_keeps_the_shape(self):
        square = [(0, 0), (100, 0), (100, 100), (0, 100)]
        for layer in watercolor(square, layers=4, spread=0, rng=random.Random(1)):
            self.assertAlmostEqual(area(layer), 10000, 6)
        self.assertEqual(watercolor(square + [(0, 0)], 2, rng=random.Random(1)),
                         watercolor(square, 2, rng=random.Random(1)))

    def test_bad_input(self):
        for shape in ([(0, 0), (1, 1)], (10, 10, 0), []):
            with self.assertRaises(ValueError):
                watercolor(shape, rng=random.Random(1))


class MarblingTests(unittest.TestCase):
    def test_drops_push_without_overlap(self):
        m = Marbling(detail=1)
        m.drop(0, 0, 50, "red").drop(80, 0, 50, "blue")
        (_, first), (_, second) = m.shapes
        self.assertAlmostEqual(area(first) / (math.pi * 2500), 1, delta=0.01)       # area is preserved
        self.assertTrue(all(math.dist(p, (80, 0)) >= 50 for p in first))
        self.assertAlmostEqual(area(second) / (math.pi * 2500), 1, delta=0.01)

    def test_rings(self):
        m = Marbling(detail=1).rings(0, 0, 10, 4, ["a", "b"])
        self.assertEqual([c for c, _ in m.shapes], ["a", "b", "a", "b"])
        for k, (_, pts) in enumerate(m.shapes):                                      # radius grows with the root
            self.assertAlmostEqual(math.hypot(*pts[0]), 10 * math.sqrt(4 - k), 6)

    def test_tools_keep_area_and_detail(self):
        for move in (lambda m: m.line(0, 0, 30, 60, 15), lambda m: m.comb(90, 20, 40),
                     lambda m: m.comb(0, 20, 40, alternate=True), lambda m: m.swirl(20, 0, 30, 1.0)):
            m = Marbling(detail=1)
            m.drop(0, 0, 50, "red")
            move(m)
            pts = m.shapes[0][1]
            self.assertAlmostEqual(area(pts) / (math.pi * 2500), 1, delta=0.01)
            self.assertLessEqual(max(math.dist(a, b) for a, b in zip(pts, pts[1:] + pts[:1])), 1 + 1e-9)

    def test_comb_moves_by_strength_at_the_tines(self):
        for alternate, sign in ((False, 1), (True, -1)):
            m = Marbling()
            m._shapes = [["x", [(0.0, 0.0), (0.0, 100.0)]]]
            m.detail = 1e9
            m.comb(0, 100, 30, width=2, alternate=alternate)
            (a, b) = m.shapes[0][1]
            self.assertAlmostEqual(a[0], 30, 6)
            self.assertAlmostEqual(b[0], sign * 30, 6)

    def test_seed_and_errors(self):
        a = Marbling(rng=random.Random(2)).drops(10, 100, 100, 10, ["a", "b"]).shapes
        self.assertEqual(a, Marbling(rng=random.Random(2)).drops(10, 100, 100, 10, ["a", "b"]).shapes)
        m = Marbling().drop(5, 5, 10, "a").drop(15, 5, 10, "b")                       # centre exactly on an outline
        self.assertTrue(all(math.isfinite(v) for _, pts in m.shapes for p in pts for v in p))
        for bad in (lambda: Marbling(detail=0), lambda: m.drop(0, 0, 0, "a"), lambda: m.comb(0, 0, 10)):
            with self.assertRaises(ValueError):
                bad()


class DomainWarpTests(unittest.TestCase):
    def test_range_seed_and_loop(self):
        a = simple(domain_warp(24, 16, seed=3))
        self.assertEqual((len(a), len(a[0])), (16, 24))
        self.assertTrue(all(0 <= v <= 1 for row in a for v in row))
        self.assertGreater(max(map(max, a)) - min(map(min, a)), 0.3)
        self.assertEqual(a, simple(domain_warp(24, 16, seed=3)))
        self.assertNotEqual(a, simple(domain_warp(24, 16, seed=4)))
        self.assertNotEqual(a, simple(domain_warp(24, 16, seed=3, t=0.5)))
        end = simple(domain_warp(24, 16, seed=3, t=1.0))
        self.assertLess(max(abs(u - v) for r, s in zip(a, end) for u, v in zip(r, s)), 1e-9)

    @unittest.skipUnless(HAS_NUMPY, "numpy fehlt")
    def test_same_result_without_numpy(self):
        for levels in range(4):
            fast = domain_warp(14, 9, levels=levels, seed=5, t=0.2, parts=True)
            with mock.patch.dict(sys.modules, {"numpy": None}):
                slow = domain_warp(14, 9, levels=levels, seed=5, t=0.2, parts=True)
            self.assertIsInstance(slow[0], list)
            for f, s in zip(fast, slow):
                self.assertLess(max(abs(u - v) for r, q in zip(simple(f), s) for u, v in zip(r, q)), 1e-9)

    def test_errors(self):
        for kw in ({"levels": 4}, {"levels": -1}, {"w": 0}):
            with self.assertRaises(ValueError):
                domain_warp(**{"w": 4, "h": 4, **kw})


class ExampleTests(unittest.TestCase):
    def test_examples_65_to_68(self):
        paths = sorted(EXAMPLES.glob("6[5-8]_*.py"))
        self.assertEqual(len(paths), 4)
        for path in paths:
            with self.subTest(path.name):
                r = run_sketch(path.read_text(encoding="utf-8"), seed=3)
                if path.name.startswith("65") and r["error"] and "Pillow" in str(r["error"]):
                    self.skipTest("Pillow fehlt")
                self.assertIsNone(r["error"], r["error"])
                self.assertGreater(r["items"], 0)

    def test_help_and_browser_packages(self):
        from plotart.sketch.runner import api_reference
        ref = {g["category"]: {e["name"] for e in g["entries"]} for g in api_reference()}
        self.assertEqual({"watercolor", "Marbling", "domain_warp", "Photogram", "InkPaper", "glass_lights"}, ref["Farbe & Material"])
        for file in ("tools/build_web.py", "plotart/viewer.py"):
            self.assertIn("domain_warp", (ROOT / file).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
