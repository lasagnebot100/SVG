"""Bewegung & Struktur (XIII): turmites, chains, phase separation."""
import importlib.util
import math
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

from plotart.sketch import run_sketch
from plotart.sketch.algorithms.motion import Chain, PhaseSeparation, Turmite

NUMPY = importlib.util.find_spec("numpy") is not None
ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "plotart" / "sketch" / "examples"


class TurmiteTests(unittest.TestCase):
    def test_langton(self):
        a = Turmite(200, 200)
        a.step(4)                                            # the first four steps draw a 2 × 2 block
        self.assertEqual(sum(a.cells), 4)
        a.step(11000 - 4)
        # after about 10,000 steps the "highway" repeats every 104 steps, shifted by (±2, ±2)
        x, y, *_ = a.ants[0]
        a.step(104)
        self.assertEqual((abs(a.ants[0][0] - x), abs(a.ants[0][1] - y)), (2, 2))

    def test_table_equals_text(self):
        text = Turmite(60, 60, "RLL").step(3000)
        table = Turmite(60, 60, [[(1, "R", 0), (2, "L", 0), (0, "L", 0)]]).step(3000)
        self.assertEqual(text.cells, table.cells)

    def test_field_and_ants(self):
        a = Turmite(30, 20, "RLR", ants=4, rng=random.Random(2)).step(500)
        f = a.field()
        self.assertEqual((len(f), len(f[0]), len(a.ants), a.steps), (20, 30, 4, 500))
        self.assertTrue(all(v in (0, 0.5, 1) for row in f for v in row))
        self.assertEqual(a.cells, Turmite(30, 20, "RLR", ants=4, rng=random.Random(2)).step(500).cells)

    def test_errors(self):
        for rule in ("", "R", "RX", [], [[(5, "R", 0), (0, "L", 0)]], [[(1, "R", 3), (0, "L", 0)]], 7):
            with self.assertRaisesRegex(ValueError, "Turmite"):
                Turmite(10, 10, rule)


class ChainTests(unittest.TestCase):
    def check_lengths(self, k):
        for a, b, d in zip(k.points, k.points[1:], k.lengths):
            self.assertAlmostEqual(math.dist(a, b), d, places=6)

    def test_reach(self):
        k = Chain(0, 0, 10, 10)
        for x, y in ((40, 30), (-20, 60), (5, -3), (0, -50)):
            k.reach(x, y, iterations=200)
            self.check_lengths(k)
            self.assertEqual(k.points[0], (0, 0))
            self.assertLess(math.dist(k.tip, (x, y)), 0.5)
        k.reach(1000, 0, iterations=200)                     # out of reach: stretched towards it
        self.assertLess(math.dist(k.tip, (100, 0)), 0.5)

    def test_bend_limit(self):
        k = Chain(0, 0, 12, 10, bend=20)
        for x, y in ((30, 10), (-40, 20), (0, 60)):
            k.reach(x, y)
            self.check_lengths(k)
            w = [math.atan2(b[1] - a[1], b[0] - a[0]) for a, b in zip(k.points, k.points[1:])]
            for a, b in zip(w, w[1:]):
                self.assertLess(abs((b - a + math.pi) % math.tau - math.pi), math.radians(20) + 1e-6)

    def test_follow_outline_errors(self):
        k = Chain(0, 0, length=[5, 10, 15]).follow(50, 50)
        self.assertEqual(k.points[0], (50, 50))
        self.check_lengths(k)
        o = k.outline(10, 2)
        self.assertEqual(len(o), 8)
        self.assertAlmostEqual(math.dist(o[0], o[-1]), 10)
        self.assertAlmostEqual(math.dist(o[3], o[4]), 2)
        for bad in (lambda: Chain(0, 0, 0), lambda: Chain(0, 0, 3, -1), lambda: Chain(0, 0, 3, 5, bend=0)):
            with self.assertRaises(ValueError):
                bad()


@unittest.skipUnless(NUMPY, "numpy fehlt")
class PhaseTests(unittest.TestCase):
    def test_separates_and_keeps_the_amount(self):
        e = PhaseSeparation(96, 64, mix=0.4)
        before = e.u.mean()
        e.step(400)
        self.assertAlmostEqual(e.u.mean(), before, places=9)
        self.assertEqual(e.field().shape, (64, 96))
        self.assertGreater((abs(e.u) > 0.5).mean(), 0.7)     # nearly everything is one liquid or the other
        self.assertLess(abs(e.u).max(), 1.2)

    def test_stop_keeps_it_fine(self):
        def border(e):
            s = e.u > 0
            return (s[1:] != s[:-1]).sum() + (s[:, 1:] != s[:, :-1]).sum()
        self.assertGreater(border(PhaseSeparation(96, 96, stop=0.05).step(1500)),
                           1.5 * border(PhaseSeparation(96, 96).step(1500)))

    def test_paint_repeatable_errors(self):
        a, b = (PhaseSeparation(32, 32, rng=random.Random(3)).step(5) for _ in range(2))
        self.assertTrue((a.u == b.u).all())
        a.paint(0, 0, 3)                                     # wraps around the corner
        self.assertEqual((a.u[0, 0], a.u[31, 31]), (1, 1))
        for bad in ({"mix": 0}, {"width": 0}, {"dt": 0}, {"stop": -1}):
            with self.assertRaises(ValueError):
                PhaseSeparation(32, 32, **bad)


class ExampleTests(unittest.TestCase):
    def test_examples_86_to_88(self):
        variants = {86: ("Regel", ("teppich", "klassisch", "spirale")), 87: ("Arme", (1, 16)),
                    88: ("Stil", ("linien", "flaeche"))}
        for n, (name, values) in variants.items():
            code = next(EXAMPLES.glob(f"{n}_*.py")).read_text(encoding="utf-8")
            if n != 87 and not NUMPY:
                continue
            for value in values:
                with self.subTest(n=n, value=value):
                    r = run_sketch(code, {name: value}, seed=3)
                    self.assertIsNone(r["error"], r["error"])
                    self.assertGreater(r["items"], 0)

    def test_without_numpy_and_browser(self):
        with mock.patch.dict(sys.modules, {"numpy": None}):
            with self.assertRaisesRegex(ValueError, "pip install numpy"):
                PhaseSeparation(9, 9)
        for file in ("tools/build_web.py", "plotart/viewer.py"):
            self.assertIn("PhaseSeparation", (ROOT / file).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
