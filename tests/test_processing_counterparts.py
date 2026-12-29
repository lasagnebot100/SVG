"""Rigid bodies, 3D cloth, lettering, colour harmonies, arrangements and keyframes (block XXI)."""
import math
import random
import unittest
from pathlib import Path
from unittest import mock

from plotart.sketch import run_sketch
from plotart.sketch.algorithms.compose import (_lch, arrange, harmony, keyframes, oscillate, sort_colors, stagger,
                                               vary_color)
from plotart.sketch.algorithms.lettering import (_FONT, line_text, path_at, path_length, path_part, path_points,
                                                 tendrils)
from plotart.sketch.algorithms.rigid import Physics3D, RigidWorld, _contacts, convex_hull
from plotart.sketch.color import Color, to_color

ROOT = Path(__file__).resolve().parent.parent


class RigidTests(unittest.TestCase):
    def test_tower_stands(self):
        w = RigidWorld(bounds=(0, 0, 800, 800))
        tower = [w.box(400, 780 - 40 * i, 60, 40) for i in range(10)]
        w.step(300)
        for i, b in enumerate(tower):
            self.assertAlmostEqual(b.x, 400, delta=2)
            self.assertAlmostEqual(b.y, 780 - 40 * i, delta=2)
            self.assertAlmostEqual(b.angle, 0, delta=0.02)
        self.assertIn(tower[1], tower[0].touching)

    def test_heap_comes_to_rest_without_overlap(self):
        w, r = RigidWorld(bounds=(0, 0, 500, 500)), random.Random(2)
        for i in range(30):
            x, y, s = r.uniform(60, 440), 400 - i * 40, r.uniform(14, 30)
            if i % 3 == 0:
                w.circle(x, y, s)
            elif i % 3 == 1:
                w.box(x, y, 2 * s, s * 1.5, r.uniform(0, 3))
            else:
                w.polygon([(x + s * math.cos(k * math.tau / 5), y + s * math.sin(k * math.tau / 5)) for k in range(5)])
        w.step(500)
        self.assertLess(max(math.hypot(b.vx, b.vy) for b in w.bodies), 0.3)
        for i, a in enumerate(w.bodies):
            self.assertTrue(all(-2 < x < 502 and y < 502 for x, y in a.points))
            for b in w.bodies[i + 1:]:
                hit = _contacts(a, b)
                self.assertLess(max((p[2] for p in hit[2]), default=0) if hit else 0, 2.5)

    def test_bounce_pin_and_push(self):
        w = RigidWorld((0, 0))
        a, b = w.circle(100, 100, 20, bounce=1), w.circle(200, 100, 20, bounce=1)
        a.push(4, 0)
        w.step(60)
        self.assertAlmostEqual(a.vx, 0, delta=0.05)                    # equal balls swap their speed
        self.assertAlmostEqual(b.vx, 4, delta=0.4)
        w = RigidWorld()
        b = w.box(500, 100, 200, 20)
        w.pin(b, None, 400, 100)
        for _ in range(200):
            w.step()
            self.assertAlmostEqual(math.dist((b.x, b.y), (400, 100)), 100, delta=1)
        w.remove(b)
        self.assertEqual(w.pins, [])

    def test_friction_on_a_ramp(self):
        moved = []
        for friction in (0.0, 1.0):
            w = RigidWorld()
            w.wall(0, 300, 600, 420, friction=friction)
            b = w.box(200, 318, 40, 30, math.atan2(120, 600), friction=friction)
            w.step(80)
            moved.append(b.x - 200)
        self.assertGreater(moved[0], 100)
        self.assertLess(abs(moved[1]), 6)

    def test_errors_and_hull(self):
        w = RigidWorld()
        for f in (lambda: w.box(0, 0, 0, 5), lambda: w.circle(0, 0, -1), lambda: w.polygon([(0, 0), (1, 1), (2, 2)]),
                  lambda: w.circle(0, 0, 5, density=0)):
            with self.assertRaises(ValueError):
                f()
        hull = convex_hull([(0, 0), (4, 0), (4, 4), (0, 4), (2, 2), (2, 0)])
        self.assertEqual(sorted(hull), [(0, 0), (0, 4), (4, 0), (4, 4)])
        self.assertIsNone(w.at(3, 3))
        self.assertIs(w.at(3, 3), None if not w.bodies else w.bodies[-1])

    def test_cloth(self):
        w = Physics3D()
        ids = w.cloth(300, 300, 12, 12, y=-200, pin="corners")
        w.sphere(0, 0, 0, 90)
        corner = tuple(w.points[ids[0][0]])
        w.step(80)
        self.assertEqual(tuple(w.points[ids[0][0]]), corner)
        self.assertTrue(all(math.hypot(*p) > 89.9 for p in w.points))
        pts, faces = w.mesh()
        self.assertEqual((len(pts), len(faces)), (144, 121))
        w = Physics3D()
        w.cloth(100, 100, 6, 6)
        w.floor = 50
        w.wind(lambda x, y, z: (0.1, 0, 0)).step(100)
        self.assertLessEqual(max(p[1] for p in w.points), 50 + 1e-9)
        with self.assertRaises(ValueError):
            w.cloth(10, 10, pin="oben")


class LetteringTests(unittest.TestCase):
    def test_line_font(self):
        for ch in _FONT:
            strokes = line_text(ch, 0, 0, 100)
            self.assertEqual(bool(strokes), bool(ch.strip()), ch)
            self.assertTrue(all(len(s) >= 2 and -100 < y < 45 for s in strokes for _, y in s), ch)
        self.assertGreater(len(line_text("Ä", 0, 0)), len(line_text("A", 0, 0)))
        self.assertTrue(line_text("漢", 0, 0))                           # unknown: a box, no error
        xs = [p[0] for s in line_text("HH", 100, 0, 50, "center") for p in s]
        self.assertAlmostEqual(min(xs) + max(xs), 200)
        self.assertEqual(line_text("", 0, 0), [])

    def test_paths(self):
        square = [(0, 0), (10, 0), (10, 10), (0, 10)]
        self.assertEqual(path_length(square), 30)
        self.assertEqual(path_length(square, True), 40)
        x, y, a = path_at(square, 0.5)
        self.assertEqual((x, y), (10, 5))
        self.assertAlmostEqual(a, math.pi / 2)
        self.assertEqual(path_part(square, 0, 0.5), [(0, 0), (10, 0), (10, 5)])
        pts = path_points(square, 5, closed=True)
        self.assertEqual([p[:2] for p in pts], [(0, 0), (5, 0), (10, 0), (10, 5), (10, 10), (5, 10), (0, 10), (0, 5)])
        self.assertEqual(len(path_points(square, count=4)), 4)
        with self.assertRaises(ValueError):
            path_points(square)

    def test_text_points_without_fonts(self):
        code = 'size(400, 200)\np = text_points("Hallo", 20, 120, 90, 5)\nprint(len(p), len(p[0]))'
        with mock.patch("plotart.sketch.fonts._font_index", return_value={}):
            r = run_sketch(code)
        self.assertIsNone(r["error"], r["error"])
        same = run_sketch(code.replace("90, 5", '90, 5, font="linie"'))
        self.assertEqual(str(r["log"]), str(same["log"]))

    def test_tendrils(self):
        a = tendrils([(0, 0, 0), (50, 0, 0)], 60, rng=random.Random(4))
        self.assertEqual(a, tendrils([(0, 0, 0), (50, 0, 0)], 60, rng=random.Random(4)))
        self.assertEqual(sum(level == 0 for _, level in a), 2)
        self.assertLessEqual(max(level for _, level in a), 2)


class ComposeTests(unittest.TestCase):
    def test_harmony(self):
        base = to_color(("#c04a5a",))
        L, _, h = _lch(base)
        for kind, turn in (("komplementaer", 180), ("triade", 120), ("quadrat", 90)):
            c = harmony(base, kind, 2)
            self.assertEqual(c[0], base)
            L2, _, h2 = _lch(c[1])
            self.assertAlmostEqual(math.degrees(h2 - h) % 360, turn, delta=2)
            self.assertAlmostEqual(L2, L, delta=0.02)
        self.assertEqual(len({c.hex for c in harmony("#336699", "triade", 9)}), 9)
        self.assertEqual(len(harmony("#336699", "monochrom", 6)), 6)
        with self.assertRaises(ValueError):
            harmony("red", "bunt")

    def test_sort_and_vary(self):
        cols = ["white", "black", "#808080", "red"]
        self.assertEqual([c.hex for c in sort_colors(cols)][0], "#000000")
        self.assertEqual(sort_colors(cols, reverse=True)[0].hex, "#ffffff")
        for by in ("farbton", "saettigung", "weg"):
            self.assertEqual(sorted(c.hex for c in sort_colors(cols, by)), sorted(to_color((c,)).hex for c in cols))
        self.assertEqual(vary_color("#336699", 0, 0, 0, rng=random.Random(1)).hex, "#336699")
        self.assertIsInstance(vary_color("#336699", rng=random.Random(1)), Color)

    def test_arrange(self):
        for kind in ("raster", "waben", "kreis", "ringe", "spirale", "sonnenblume", "welle", "herz"):
            for n in (1, 2, 7, 60):
                with self.subTest(kind=kind, n=n):
                    p = arrange(n, kind, 100, 100, 50)
                    self.assertEqual(len(p), n)
                    self.assertTrue(all(45 <= x <= 155 and 40 <= y <= 160 for x, y, _ in p))
        self.assertEqual(len(arrange(8, "form", shape=[(0, 0), (4, 0), (4, 4)])), 8)
        with self.assertRaises(ValueError):
            arrange(3, "form")

    def test_time(self):
        keys = [(0, 10), (10, 20), (20, 0)]
        self.assertEqual([keyframes(t, keys, "linear") for t in (-5, 0, 5, 10, 15, 99)], [10, 10, 15, 20, 10, 0])
        self.assertEqual(keyframes(25, keys, "linear", loop=True), 15)
        self.assertEqual(keyframes(5, [(0, (0, 0)), (10, (4, 8))]), (2, 4))
        self.assertIsInstance(keyframes(5, [(0, "red"), (10, "blue")]), Color)
        for ease in ("linear", "sanft", "ein", "aus", "sprung", "elastisch", "zurueck"):
            self.assertAlmostEqual(stagger(0, 3, 5, ease=ease), 0)
            self.assertAlmostEqual(stagger(1, 4, 5, ease=ease), 1)
        self.assertEqual(stagger(0.5, 0, 2, 0, "linear"), 1)
        self.assertEqual(stagger(0.5, 1, 2, 0, "linear"), 0)
        self.assertAlmostEqual(oscillate(0.5, 2, 6), 6)
        with self.assertRaises(ValueError):
            keyframes(1, keys, "huepf")


class ExampleTests(unittest.TestCase):
    def test_examples_157_to_162(self):
        variants = {157: ("Szene", ("abriss", "haufen", "mobile")), 158: ("Szene", ("kugeln", "fahne", "zelt")),
                    159: ("Schrift", ("sans-bold", "linie")), 160: ("Text", ("FORM & FARBE", "Größe")),
                    161: ("Harmonie", ("analog", "monochrom")), 162: ("Folge", ("ruhig", "herz"))}
        for n, (name, values) in variants.items():
            code = next((ROOT / "plotart/sketch/examples").glob(f"{n}_*.py")).read_text(encoding="utf-8")
            for value in values:
                with self.subTest(n=n, value=value):
                    r = run_sketch(code, {name: value}, seed=3)
                    self.assertIsNone(r["error"], r["error"])


if __name__ == "__main__":
    unittest.main()
