"""Lebende Systeme (VIII): particle life, primordial particles, Lenia."""
import importlib.util
import math
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

from plotart.sketch import run_sketch
from plotart.sketch.algorithms.life import Lenia, ParticleLife, PrimordialParticles, _pairs

HAS_NUMPY = importlib.util.find_spec("numpy") is not None
EXAMPLES = Path(__file__).resolve().parent.parent / "plotart" / "sketch" / "examples"


@unittest.skipUnless(HAS_NUMPY, "numpy fehlt")
class ParticleTests(unittest.TestCase):
    def test_pairs_match_brute_force(self):
        import numpy as np
        rng = np.random.default_rng(3)
        for w, h, r in ((100.0, 70.0, 11.0), (30.0, 100.0, 14.0)):      # the second one has no cell grid
            x, y = rng.random(120) * w, rng.random(120) * h
            for wrap in (True, False):
                i, j, dx, dy, d = _pairs(np, x, y, w, h, r, wrap)
                want = set()
                for a in range(120):
                    for b in range(120):
                        ex, ey = x[b] - x[a], y[b] - y[a]
                        if wrap:
                            ex, ey = ex - w * round(ex / w), ey - h * round(ey / h)
                        if a != b and math.hypot(ex, ey) < r:
                            want.add((a, b))
                self.assertEqual(want, set(zip(i.tolist(), j.tolist())))
                self.assertEqual(len(want), len(i))
                self.assertTrue(np.allclose(np.hypot(dx, dy), d))

    def test_attraction_and_repulsion(self):
        def gap(strength):
            p = ParticleLife(2, 400, 400, matrix=[[strength]], radius=100, rng=random.Random(1))
            p.x[:], p.y[:] = (180, 240), (200, 200)
            p.step(20)
            return p.x[1] - p.x[0]
        self.assertLess(gap(1), 59)
        self.assertGreater(gap(-1), 61)
        p = ParticleLife(2, 400, 400, matrix=[[1]], radius=100, rng=random.Random(1))
        p.x[:], p.y[:] = (195, 205), (200, 200)                         # too close: always repelled
        p.step(5)
        self.assertGreater(p.x[1] - p.x[0], 10)

    def test_stays_inside_and_repeats(self):
        for wrap in (True, False):
            a, b = (ParticleLife(300, 200, 120, wrap=wrap, radius=30, rng=random.Random(5)).step(30) for _ in range(2))
            self.assertEqual(list(a), list(b))
            self.assertTrue(all(0 <= x <= 200 and 0 <= y <= 120 and 0 <= k < 5 for x, y, k in a))

    def test_primordial_particles_cluster(self):
        p = PrimordialParticles(300, 300, radius=15, rng=random.Random(2))
        self.assertEqual(len(p), 1000)
        p.step(1)
        before = p.neighbors.max()
        p.step(400)
        self.assertGreater(p.neighbors.max(), before + 5)               # cells are much denser than the start
        self.assertTrue(all(0 <= x < 300 and 0 <= y < 300 for x, y, _ in p))

    def test_errors(self):
        for make in (lambda: ParticleLife(0, 10, 10), lambda: ParticleLife(5, 10, 10, matrix=[[1, 2]]),
                     lambda: PrimordialParticles(0, 10), lambda: PrimordialParticles(5, 5, density=0)):
            with self.assertRaises(ValueError):
                make()


@unittest.skipUnless(HAS_NUMPY, "numpy fehlt")
class LeniaTests(unittest.TestCase):
    def test_creature_glides_and_survives(self):
        import numpy as np
        for angle in (0, 90):
            w = Lenia(128, 128, seeds=0, rng=random.Random(1))
            self.assertEqual(w.field().sum(), 0)
            w.creature(64, 64, angle)
            mass = w.field().sum()
            y, x = np.mgrid[:128, :128]

            def centre():
                f = w.field()
                return (f * x).sum() / f.sum(), (f * y).sum() / f.sum()
            x0, y0 = centre()
            w.step(60)
            x1, y1 = centre()
            self.assertAlmostEqual(w.field().sum() / mass, 1, delta=0.15)
            along = (x1 - x0) if angle == 0 else (y1 - y0)
            across = (y1 - y0) if angle == 0 else (x1 - x0)
            self.assertGreater(along, 5)
            self.assertLess(abs(across), along * 0.3)

    def test_styles(self):
        for style in ("wesen", "zellen", "labyrinth", "koralle"):
            a, b = (Lenia(96, 96, style, radius=9, rng=random.Random(4)).step(80).field() for _ in range(2))
            self.assertTrue((a == b).all())
            self.assertGreater(a.mean(), 0.005, style)
            self.assertLess(a.mean(), 0.9, style)
            self.assertTrue(0 <= a.min() and a.max() <= 1)

    def test_paint_and_errors(self):
        w = Lenia(64, 64, "zellen", seeds=0, rng=random.Random(1))
        w.paint(0, 0, 8)                                                # reaches around the corner
        self.assertGreater(w.field()[-3:, -3:].sum(), 0)
        for args, kw in (((64, 64, "x"), {}), ((10, 10), {}), ((64, 64), {"sigma": 0}), ((64, 64), {"rings": []})):
            with self.assertRaises(ValueError):
                Lenia(*args, **kw)


class ExampleTests(unittest.TestCase):
    @unittest.skipUnless(HAS_NUMPY, "numpy fehlt")
    def test_examples_69_to_71(self):
        paths = [p for n in (69, 70, 71) for p in EXAMPLES.glob(f"{n}_*.py")]
        self.assertEqual(len(paths), 3)
        for path in paths:
            with self.subTest(path.name):
                r = run_sketch(path.read_text(encoding="utf-8"), seed=3)
                self.assertIsNone(r["error"], r["error"])
                self.assertGreater(r["items"], 0)

    def test_message_without_numpy(self):
        with mock.patch.dict(sys.modules, {"numpy": None}):
            for make in (lambda: ParticleLife(5, 9, 9), lambda: PrimordialParticles(9, 9), lambda: Lenia(64, 64)):
                with self.assertRaisesRegex(ValueError, "pip install numpy"):
                    make()


if __name__ == "__main__":
    unittest.main()
