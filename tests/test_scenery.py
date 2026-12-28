"""Pixelgrafik, Karten, Glaslichter und Plakate (Beispiele 140–145)."""
import sys
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest import mock

from plotart.sketch import run_sketch
from plotart.sketch.algorithms.scenery import dither_colors, glass_lights, hillshade

ROOT = Path(__file__).resolve().parents[1]
NUMPY, PILLOW = find_spec("numpy"), find_spec("PIL")


class SceneryTests(unittest.TestCase):
    def test_dither(self):
        half = dither_colors([[0.5] * 8] * 8, ["#000000", "#ffffff"])
        self.assertEqual(sum(c[0] for row in half for c in row), 32)      # exactly half of the pixels are white
        steps = dither_colors([[0.0, 0.4, 0.6, 1.0]], ["#000000", "#ffffff"], 0)
        self.assertEqual([c[0] for c in steps[0]], [0, 0, 1, 1])
        with self.assertRaises(ValueError):
            dither_colors([[0]], [])

    def test_hillshade(self):
        flat = hillshade([[0.3] * 5] * 5)
        self.assertAlmostEqual(flat[2][2], 0.7071, 3)
        up = [[x / 5 for x in range(6)]] * 6                              # rises to the right, light from the left
        self.assertGreater(hillshade(up, 5, 270)[3][3], flat[2][2])
        self.assertLess(hillshade(up, 5, 90)[3][3], flat[2][2])

    @unittest.skipUnless(NUMPY, "numpy fehlt")
    def test_glass(self):
        for form in ("kugel", "stern", "herz", "tropfen"):
            img = glass_lights(120, 90, [(60, 45, 30), (500, 500, 10), (5, 5, 0)], form)
            self.assertEqual(img.shape, (90, 120, 3))
            self.assertTrue((img >= 0).all() and (img <= 1).all())
            self.assertGreater(img.max(), 0.4)
        ball = glass_lights(120, 90, [(60, 45, 30)])
        self.assertLess(ball[45, 60].max(), 0.05)                         # dark in the middle
        with self.assertRaises(ValueError):
            glass_lights(9, 9, [], "wolke")

    def test_without_numpy_and_browser(self):
        with mock.patch.dict(sys.modules, {"numpy": None}):
            with self.assertRaisesRegex(ValueError, "pip install numpy"):
                glass_lights(9, 9, [])
        for file in ("tools/build_web.py", "plotart/viewer.py"):
            self.assertIn("glass_lights", (ROOT / file).read_text(encoding="utf-8"))

    def test_examples_140_to_145(self):
        variants = {140: ("Landschaft", ("see", "wueste", "stadt")), 141: ("Karte", ("wandern", "see", "mond", "wetter")),
                    142: ("Form", ("kugel", "herz")), 143: ("Raster", (3, 6, 10)),
                    144: ("Figur", ("band", "rosette", "ringe", "faecher", "knoten")), 145: ("Karten je Zeile", (1, 3, 4))}
        for n, (name, values) in variants.items():
            if not (NUMPY and PILLOW) and n in (140, 141, 142):
                continue
            code = next((ROOT / "plotart/sketch/examples").glob(f"{n}_*.py")).read_text(encoding="utf-8")
            for value in values:
                with self.subTest(n=n, value=value):
                    r = run_sketch(code, {name: value}, seed=3)
                    self.assertIsNone(r["error"], r["error"])
                    self.assertGreater(r["items"], 0)


if __name__ == "__main__":
    unittest.main()
