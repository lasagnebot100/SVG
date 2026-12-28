"""Wachstum & Physik (XI): lightning, fluid, soft bodies."""
import importlib.util
import math
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

from plotart.sketch import run_sketch
from plotart.sketch.algorithms.physics import Fluid, Lightning, SoftBodies

HAS_NUMPY = importlib.util.find_spec("numpy") is not None
ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "plotart" / "sketch" / "examples"


@unittest.skipUnless(HAS_NUMPY, "numpy fehlt")
class LightningTests(unittest.TestCase):
    def test_potential_is_the_sum_over_all_cells(self):
        b = Lightning(200, 200, rng=random.Random(1)).grow(120)
        for c, k in b._open.items():
            want = sum(1 - 0.5 / math.dist(c, q) for q in b._index)
            self.assertAlmostEqual(b._phi[k], want, places=6)
            self.assertNotIn(c, b._index)
            self.assertEqual(b._cells[k], c)

    def test_tree(self):
        a, b = (Lightning(300, 200, eta=2, rng=random.Random(4)).grow(500) for _ in range(2))
        self.assertEqual(a.points, b.points)
        self.assertEqual(len(a.points), 501)
        self.assertTrue(all(p < i for i, (_x, _y, p) in enumerate(a.points)))
        self.assertTrue(all(0 <= x <= 300 and 0 <= y <= 200 for x, y, _ in a.points))
        children = {p for *_xy, p in a.points}
        tips = sum(i not in children for i in range(len(a.points)))
        from_root = sum(w for (*_rest, w), (_x, _y, p) in zip(a.branches, a.points[1:]) if p == 0)
        self.assertEqual(from_root, tips)

    def test_large_eta_branches_less(self):
        def reach(eta):
            b = Lightning(600, 600, eta=eta, rng=random.Random(2)).grow(300)
            return max(math.dist(p[:2], (300, 300)) for p in b.points)
        self.assertGreater(reach(6), reach(0.5) * 1.5)

    def test_goal_shape_and_end(self):
        b = Lightning(200, 200, (100, 0), eta=3, pull=(0, 2), rng=random.Random(1))
        b.grow(5000, until=lambda x, y: y > 190)
        self.assertGreater(b.main[-1][1], 190)
        self.assertEqual(b.main[0], (100, 0))
        self.assertLess(len(b.points), 5000)
        b = Lightning(100, 100, inside=lambda x, y: math.dist((x, y), (50, 50)) < 30, rng=random.Random(1)).grow(9999)
        self.assertTrue(all(math.dist(p[:2], (50, 50)) < 33 for p in b.points))      # full: stops by itself
        self.assertGreater(len(Lightning(90, 90, [(0, 0), (89, 89)]).grow(20).branches), 19)
        self.assertEqual(Lightning(9, 9, (3, 3)).main, [(3, 3)])
        with self.assertRaises(ValueError):
            Lightning(0, 9)


@unittest.skipUnless(HAS_NUMPY, "numpy fehlt")
class FluidTests(unittest.TestCase):
    def test_projection_removes_divergence(self):
        import numpy as np
        for walls in (True, False):
            f = Fluid(48, 40, walls=walls, swirl=0)
            f.push(20, 20, 2, 1, 6).push(30, 12, -1, 2, 5)

            def divergence():
                return np.abs(np.gradient(f.u, axis=1) + np.gradient(f.v, axis=0))[3:-3, 3:-3].max()
            before = divergence()
            f._project()
            self.assertLess(divergence(), before * 0.1)
            u, v = f.u.copy(), f.v.copy()
            f._project()                                                # a second time changes nothing
            self.assertTrue(np.allclose(u, f.u) and np.allclose(v, f.v))

    def test_jet_carries_ink(self):
        for walls in (True, False):
            f = Fluid(64, 64, walls=walls)
            f.paint(32, 50, 0, -1.5, "#ff0000", 5)
            y0 = (f.ink[..., 3] * f._y).sum() / f.ink[..., 3].sum()
            f.step(12)
            y1 = (f.ink[..., 3] * f._y).sum() / f.ink[..., 3].sum()
            self.assertLess(y1, y0 - 3)
            self.assertTrue(0 <= f.ink.min() and f.ink.max() <= 1 + 1e-9)

    def test_image_fade_and_buoyancy(self):
        import numpy as np
        f = Fluid(32, 24, fade=0.5)
        self.assertTrue(np.allclose(f.image("#ff8000"), [1, 128 / 255, 0]))
        f.drop(16, 12, "#0000ff", 4)
        self.assertEqual(f.image().shape, (24, 32, 3))
        self.assertGreater(f.image()[12, 16, 2], 0.95)
        self.assertLess(f.image()[12, 16, 0], 0.1)
        before = f.ink.sum()
        f.step()
        self.assertAlmostEqual(f.ink.sum() / before, 0.5, delta=0.01)
        f = Fluid(32, 32, buoyancy=0.1).drop(16, 16, "red", 4).step(5)
        self.assertLess(f.v[16, 16], 0)
        with self.assertRaises(ValueError):
            Fluid(4, 40)

    def test_long_run_stays_calm(self):
        import numpy as np
        f = Fluid(40, 40, swirl=0.5)
        for _ in range(200):
            f.push(20, 30, 0.3, -0.6, 4).step()
        self.assertTrue(np.isfinite(f.u).all())
        self.assertLess(f.speed().max(), 60)


class SoftBodyTests(unittest.TestCase):
    def test_free_fall(self):
        w = SoftBodies(500, 5000, gravity=(0, 1), drag=0)
        b = w.blob(250, 100, 30)
        w.step(10)
        self.assertAlmostEqual(b.center[0], 250, places=6)
        self.assertAlmostEqual(b.center[1], 155, places=6)              # 1 + 2 + … + 10
        self.assertAlmostEqual(b.area, b.rest_area, delta=b.rest_area * 0.001)

    def test_pile_keeps_area_and_stays_inside(self):
        w = SoftBodies(300, 300)
        rng = random.Random(1)
        for i in range(8):
            w.blob(50 + (i % 4) * 66, 60 + (i // 4) * 80, rng.uniform(20, 32), kind=i)
        w.step(150)
        for b in w.bodies:
            self.assertAlmostEqual(b.area / b.rest_area, 1, delta=0.15)
            self.assertTrue(all(-1e-9 <= x <= 300 + 1e-9 and -1e-9 <= y <= 300 + 1e-9 for x, y in b.points))
        for i, a in enumerate(w.bodies):                                # nobody ends up inside another one
            for b in w.bodies[i + 1:]:
                self.assertGreater(math.dist(a.center, b.center), 25)

    def test_shape_grow_pull_errors(self):
        w = SoftBodies(200, 200, gravity=(0, 0))
        square = [(50, 50), (50, 90), (90, 90), (90, 50)]
        for pts in (square, square[::-1]):
            self.assertAlmostEqual(w.shape(pts).area, 1600)
        w.bodies.pop()
        b = w.bodies[0].grow(1.5)
        w.step(80)
        self.assertAlmostEqual(b.area, 3600, delta=150)
        x = b.center[0]
        w.pull(180, 70, 2, 300)
        w.step(3)
        self.assertGreater(b.center[0], x)
        for bad in (lambda: SoftBodies(0, 5), lambda: w.shape([(0, 0), (1, 1)]), lambda: b.grow(0)):
            with self.assertRaises(ValueError):
                bad()


class ExampleTests(unittest.TestCase):
    @unittest.skipUnless(HAS_NUMPY, "numpy fehlt")
    def test_examples_79_to_81(self):
        paths = [p for n in (79, 80, 81) for p in EXAMPLES.glob(f"{n}_*.py")]
        self.assertEqual(len(paths), 3)
        for path in paths:
            with self.subTest(path.name):
                r = run_sketch(path.read_text(encoding="utf-8"), seed=3)
                self.assertIsNone(r["error"], r["error"])
                self.assertGreater(r["items"], 0)

    def test_without_numpy_and_browser(self):
        with mock.patch.dict(sys.modules, {"numpy": None}):
            for make in (lambda: Lightning(9, 9), lambda: Fluid(9, 9)):
                with self.assertRaisesRegex(ValueError, "pip install numpy"):
                    make()
        for file in ("tools/build_web.py", "plotart/viewer.py"):
            self.assertRegex((ROOT / file).read_text(encoding="utf-8"), r"Lightning\\+\(\|Fluid")


if __name__ == "__main__":
    unittest.main()
