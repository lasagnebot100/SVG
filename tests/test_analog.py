"""Analog & Fläche (XIV): photogram, ink, wave lines, motion curves, tilings, worms, surface points."""
import importlib.util
import math
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

from plotart.sketch import run_sketch
from plotart.sketch.algorithms.analog import InkPaper, Photogram, motion_curve, surface_lines, wave_lines
from plotart.sketch.algorithms.layout import grid_worms, rect_tiling, surface_points
from plotart.sketch.algorithms.mathart import colorize

NUMPY = importlib.util.find_spec("numpy") is not None
PILLOW = importlib.util.find_spec("PIL") is not None
ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "plotart" / "sketch" / "examples"
LINE = [[(-1, 0, 0), (1, 0, 0)]]


@unittest.skipUnless(NUMPY, "numpy fehlt")
class PaperTests(unittest.TestCase):
    def test_depth_of_field(self):
        def peak(lift):
            f = Photogram(200, 120, aperture=0.05)
            f.expose(LINE, 100, 60, 70, lift=lift, perspective=0)
            t = f._plate.total()
            self.assertAlmostEqual(t.sum(), 140, delta=6)     # out of focus: the same light, spread out
            return t.max()
        self.assertGreater(peak(0), 3 * peak(120))
        self.assertAlmostEqual(peak(120), peak(-120), delta=0.05 * peak(120))

    def test_photogram_image(self):
        f = Photogram(120, 80).expose(LINE, 60, 40, 40)
        a = f.image("#000000", "#ffffff")
        self.assertEqual(a.shape, (80, 120, 3))
        self.assertTrue((a == f.image("#000000", "#ffffff")).all())
        self.assertGreater(a[40, 60, 0], a[10, 10, 0] + 0.3)

    def test_ink(self):
        p = InkPaper(200, 200, dry=0.8, pool=1).line([(100, 20), (100, 180)], 4, passes=3)
        d = p._plate.total()
        across = d.sum(axis=1)
        self.assertGreater(across[18:26].mean(), 1.3 * across[80:120].mean())    # ink pools at the ends
        self.assertGreater(d[:, 90:110].sum(), 0.97 * d.sum())
        self.assertEqual(p.image().shape, (200, 200, 3))
        self.assertTrue(0 <= p.image().min() and p.image().max() <= 1)
        with self.assertRaises(ValueError):
            InkPaper(2, 2)

    def test_surface_points(self):
        p = surface_points(lambda x, y, z: 100 - (x * x + y * y + z * z) ** 0.5, 300, 260)
        self.assertEqual(len(p), 300)
        for x, y, z, nx, ny, nz in p:
            self.assertAlmostEqual(math.hypot(x, y, z), 100, delta=0.1)
            self.assertAlmostEqual((x * nx + y * ny + z * nz) / 100, 1, delta=0.01)
        near = [min(math.dist(a[:3], b[:3]) for b in p if b is not a) for a in p]
        ideal = math.sqrt(4 * math.pi * 100 ** 2 / 300 * 2 / math.sqrt(3))
        self.assertGreater(min(near), 0.6 * ideal)            # random points would come as close as 0.05
        with self.assertRaisesRegex(ValueError, "keine Oberfläche"):
            surface_points(lambda x, y, z: x * 0 - 1, 10)


class LineTests(unittest.TestCase):
    def test_surface_lines(self):
        g = surface_lines(lambda u, v: (u, v, 0), (0, 1), (0, 2), (5, 3), 10)
        self.assertEqual((len(g), len(g[0])), (8, 11))
        self.assertEqual((g[0][0], g[0][-1], g[-1][-1]), ((0, 0, 0), (0, 2, 0), (1, 2, 0)))

    def test_wave_phase_is_the_integral(self):
        # frequency rises linearly from 0 to 40 waves: 20 full waves in total, 40 zero crossings
        row = wave_lines(1, lambda x, y: x, 1000, 100, 1, (0, 40), step=0.5)[0]
        ys = [y - 50 for _x, y in row]
        crossings = sum(a * b < 0 for a, b in zip(ys, ys[1:]))
        self.assertAlmostEqual(crossings, 40, delta=1)
        self.assertAlmostEqual(max(ys), 50, delta=0.5)

    def test_wave_sources(self):
        field = [[0, 1], [0, 1]]
        row = wave_lines(field, 0.5, 100, 10, 2)[0]
        self.assertLess(abs(row[3][1] - 2.5), 0.3)
        self.assertEqual(len(wave_lines(0, 0, 100, 100, 7)), 7)
        with self.assertRaisesRegex(ValueError, "amplitude"):
            wave_lines("bild", 1)

    def test_motion_curve(self):
        p = [(0, 0), (10, 0), (10, 10)]
        for i, q in enumerate(p):
            self.assertEqual(motion_curve(p, i / 3), q)
        a, b = motion_curve(p, 1 - 1e-6), motion_curve(p, 0)
        self.assertLess(math.dist(a, b), 1e-3)
        self.assertEqual(motion_curve([1, 5, 9], 1, closed=False), 9)
        self.assertAlmostEqual(motion_curve([1, 5, 9], 0.5, closed=False), 5)
        with self.assertRaises(ValueError):
            motion_curve([], 0)

    def test_colorize_shift(self):
        field, colors = [[0.0, 0.3, 0.8]], ["#000000", "#ffffff"]
        self.assertEqual(colorize(field, colors, 3, shift=0), colorize(field, colors, 3, shift=1))
        self.assertEqual(colorize(field, colors, shift=0.5)[0][0], (1, 1, 1))


class GridTests(unittest.TestCase):
    def test_tiling_has_no_gaps(self):
        for seed in range(12):
            t = rect_tiling(13, 9, 8, 2, random.Random(seed))
            cells = [(a, b) for x, y, w, h in t for a in range(x, x + w) for b in range(y, y + h)]
            self.assertEqual(sorted(cells), [(a, b) for a in range(13) for b in range(9)])
            self.assertTrue(all(w * h <= 8 and max(w, h) <= 2 * min(w, h) for _x, _y, w, h in t))
        with self.assertRaises(ValueError):
            rect_tiling(0, 3)

    def test_worms_fill_the_grid(self):
        for style in ("zufall", "gerade", "schnecke"):
            w = grid_worms(15, 11, 12, style, random.Random(4))
            self.assertEqual(sorted(c for way in w for c in way), [(a, b) for a in range(15) for b in range(11)])
            self.assertLessEqual(max(map(len, w)), 12)
            for way in w:
                self.assertTrue(all(abs(a - c) + abs(b - d) == 1 for (a, b), (c, d) in zip(way, way[1:])))
        with self.assertRaises(ValueError):
            grid_worms(5, 5, 5, "blume")


class ExampleTests(unittest.TestCase):
    def test_examples_89_to_99(self):
        variants = {89: ("Form", ("schnecke", "ring", "sattel")), 90: ("Motiv", ("mond", "huegel", "ringe")),
                    91: ("Motiv", ("strahlen", "portrait")), 92: ("Fahrt", ("wirbel", "blitze", "rand")),
                    93: ("Welle", ("kreis", "schraeg", "keine")), 94: ("Art", ("schnecke", "zufall", "gerade")),
                    95: ("Wölbung", (0.0, 1.5)), 96: ("Art", ("spirale", "innen")), 97: ("Art", ("saeulen", "echo")),
                    98: ("Form", ("arme", "knoten")), 99: ("Würfel je Kante", (2, 7))}
        for n, (name, values) in variants.items():
            if not (NUMPY and PILLOW) and n in (89, 90, 91, 92, 98):
                continue
            code = next(EXAMPLES.glob(f"{n}_*.py")).read_text(encoding="utf-8")
            for value in values:
                with self.subTest(n=n, value=value):
                    r = run_sketch(code, {name: value}, seed=3)
                    self.assertIsNone(r["error"], r["error"])
                    self.assertGreater(r["items"], 0)

    def test_without_numpy_and_browser(self):
        with mock.patch.dict(sys.modules, {"numpy": None}):
            for make in (lambda: Photogram(9, 9), lambda: InkPaper(9, 9), lambda: surface_points(abs)):
                with self.assertRaisesRegex(ValueError, "pip install numpy"):
                    make()
        for file in ("tools/build_web.py", "plotart/viewer.py"):
            text = (ROOT / file).read_text(encoding="utf-8")
            self.assertTrue(all(name in text for name in ("Photogram", "InkPaper", "surface_points")))


if __name__ == "__main__":
    unittest.main()
