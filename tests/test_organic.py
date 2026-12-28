import importlib.util
import math
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

from plotart.sketch import run_sketch
from plotart.sketch.algorithms.organic import (GOLDEN_ANGLE, PROFILES, SurfaceGrowth, isosurface, lathe, metaballs,
                                               phyllotaxis, phyllotaxis3d)

NUMPY = importlib.util.find_spec("numpy") is not None
ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "plotart" / "sketch" / "examples"


def volume(mesh):
    """Enclosed volume; negative if the faces point inwards."""
    v, faces = mesh
    total = 0.0
    for f in faces:
        ax, ay, az = v[f[0]]
        for i, j in zip(f[1:], f[2:]):
            bx, by, bz = v[i]
            cx, cy, cz = v[j]
            total += ax * (by * cz - bz * cy) + ay * (bz * cx - bx * cz) + az * (bx * cy - by * cx)
    return total / 6


def open_edges(faces):
    """Directed edges without a partner: 0 for a closed, evenly oriented surface."""
    seen = {}
    for f in faces:
        for e in zip(f, [*f[1:], f[0]]):
            seen[e] = seen.get(e, 0) + 1
    return sum(1 for (a, b), n in seen.items() if seen.get((b, a), 0) != n)


@unittest.skipUnless(NUMPY, "numpy fehlt")
class SurfaceTests(unittest.TestCase):
    def test_metaball_alone_is_a_ball(self):
        m = metaballs([(20, -10, 5, 50)], cell=5)
        self.assertAlmostEqual(volume(m) / (4 / 3 * math.pi * 50 ** 3), 1, delta=0.03)
        self.assertEqual(open_edges(m[1]), 0)
        for x, y, z in m[0]:
            self.assertAlmostEqual(math.dist((x, y, z), (20, -10, 5)), 50, delta=2)

    def test_metaballs_melt(self):
        def parts(m):
            root = list(range(len(m[0])))

            def find(i):
                while root[i] != i:
                    i = root[i]
                return i
            for f in m[1]:
                for i in f:
                    root[find(i)] = find(f[0])
            return len({find(i) for i in range(len(root))})
        self.assertEqual(parts(metaballs([(0, 0, 0, 40), (200, 0, 0, 40)], 8)), 2)
        self.assertEqual(parts(metaballs([(0, 0, 0, 40), (85, 0, 0, 40)], 8, blend=2.5)), 1)
        self.assertEqual(metaballs([]), ([], []))

    def test_metaballs_errors(self):
        for args in (([(0, 0, 0, 0)],), ([(0, 0, 0)],), ([(0, 0, 0, 5)], 0), ([(0, 0, 0, 5)], 1, 1)):
            with self.assertRaises(ValueError):
                metaballs(*args)

    def test_isosurface(self):
        ball = isosurface(lambda x, y, z: 100 ** 2 - x * x - y * y - z * z, 300, 30)
        self.assertAlmostEqual(volume(ball) / (4 / 3 * math.pi * 1e6), 1, delta=0.03)
        same = isosurface(lambda x, y, z: 100 - math.sqrt(x * x + y * y + z * z), 300, 12)   # math instead of numpy
        self.assertGreater(volume(same), 3e6)

    def test_isosurface_closed_at_the_walls(self):
        full = isosurface(lambda x, y, z: 1, 100, 10)
        self.assertEqual(open_edges(full[1]), 0)
        self.assertAlmostEqual(volume(full), 1e6, delta=6e4)
        self.assertEqual(isosurface(lambda x, y, z: -1, 100, 10), ([], []))

    def test_growth_stays_a_closed_skin(self):
        for style in ("falten", "knospen"):
            k = SurfaceGrowth(40, 12, style).grow(700)
            self.assertEqual(len(k), 700)
            self.assertEqual(len(k.faces), 2 * 700 - 4)      # Euler: still one closed skin without holes
            self.assertEqual(open_edges(k.faces), 0)
            self.assertGreater(volume(k.mesh), 0)
            self.assertEqual(len(k.height), 700)
            degree = [0] * 700
            for f in k.faces:
                for i in f:
                    degree[i] += 1
            self.assertEqual(degree, k._degree)

    def test_growth_repeatable(self):
        a, b = (SurfaceGrowth(40, 12, rng=random.Random(5)).grow(400).mesh for _ in range(2))
        self.assertEqual(a, b)
        with self.assertRaises(ValueError):
            SurfaceGrowth(style="wolke")


class PhyllotaxisTests(unittest.TestCase):
    def test_golden_angle(self):
        self.assertAlmostEqual(GOLDEN_ANGLE, 137.50776, places=4)

    def test_even_spacing(self):
        p = phyllotaxis(400, 10)
        self.assertEqual(len(p), 400)
        near = [min(math.dist(a, b) for b in p if b is not a) for a in p]
        self.assertGreater(min(near), 9)
        spokes = phyllotaxis(400, 10, 120)                   # a "simple" angle leaves only three arms
        self.assertLess(min(min(math.dist(a, b) for b in spokes if b is not a) for a in spokes), 3)

    def test_on_solids(self):
        for name in PROFILES:
            p = phyllotaxis3d(200, 100, name)
            self.assertEqual(len(p), 200)
            near = [min(math.dist(a[:3], b[:3]) for b in p if b is not a) for a in p]
            self.assertGreater(min(near), 3, name)
        for x, y, z, _turn, tilt in phyllotaxis3d(100, 50, "kugel"):
            self.assertAlmostEqual(math.sqrt(x * x + y * y + z * z), 50, delta=0.1)
            self.assertAlmostEqual(math.sin(tilt), y / 50, delta=0.02)   # x axis points away from the centre
        self.assertEqual(phyllotaxis3d(0), [])
        with self.assertRaises(ValueError):
            phyllotaxis3d(5, profile="wolke")

    def test_lathe(self):
        for name in PROFILES:
            m = lathe(name, 1, 48, 48)
            self.assertGreater(volume(m), 0, name)
            self.assertEqual(open_edges(m[1]), 0, name)
        self.assertAlmostEqual(volume(lathe("zylinder", 10, 96, 1)), math.pi * 25 * 20, delta=5)
        self.assertGreater(volume(lathe(lambda t: (0.5 + 0.2 * math.sin(6 * t), 2 * t - 1))), 0)


class SketchTests(unittest.TestCase):
    def test_mesh_colors(self):
        code = ("size(200, 200)\nno_stroke()\ntranslate(100, 100)\n"
                "mesh([(0, 0, 0), (50, 0, 0), (0, 50, 0), (0, 0, 50)], [(0, 1, 2), (0, 1, 3)], colors=%s)")
        r = run_sketch(code % "['#ff0000', '#00ff00']")
        self.assertIsNone(r["error"], r["error"])
        r = run_sketch(code % "['#ff0000']")
        self.assertIn("2 Flächen, aber 1 Farben", str(r["error"]))

    def test_examples_82_to_85(self):
        variants = {82: ("Form", ("kugeln", "gyroid")), 83: ("Art", ("falten", "knospen")),
                    84: ("Form", ("blatt", "kern", "spirale")), 85: ("Körper", ("zapfen", "zylinder"))}
        for n, (name, values) in variants.items():
            if n in (82, 83) and not NUMPY:
                continue
            code = next(EXAMPLES.glob(f"{n}_*.py")).read_text(encoding="utf-8")
            for value in values:
                with self.subTest(n=n, value=value):
                    r = run_sketch(code, {name: value}, seed=3)
                    self.assertIsNone(r["error"], r["error"])
                    self.assertGreater(r["items"], 0)

    def test_without_numpy_and_browser(self):
        with mock.patch.dict(sys.modules, {"numpy": None}):
            for make in (lambda: metaballs([(0, 0, 0, 5)]), lambda: isosurface(lambda x, y, z: x), SurfaceGrowth):
                with self.assertRaisesRegex(ValueError, "pip install numpy"):
                    make()
        for file in ("tools/build_web.py", "plotart/viewer.py"):
            self.assertRegex((ROOT / file).read_text(encoding="utf-8"),
                             r"metaballs\\+\(\|isosurface\\+\(\|SurfaceGrowth")


if __name__ == "__main__":
    unittest.main()
