"""SmoothLife, Eden-Wachstum, Perkolation, Skelett, Daten-Glitches (Beispiele 150–156)."""
import math
import random
import sys
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest import mock

from plotart.sketch import run_sketch
from plotart.sketch.algorithms.databend import Datamosh, data_glitch, jpeg_glitch, noise_smear
from plotart.sketch.algorithms.emergence import EdenGrowth, SmoothLife, percolation, skeleton

ROOT = Path(__file__).resolve().parents[1]
NUMPY, PILLOW = find_spec("numpy"), find_spec("PIL")


class EmergenceTests(unittest.TestCase):
    @unittest.skipUnless(NUMPY, "numpy fehlt")
    def test_smoothlife(self):
        for style, low, high in (("gleiter", 0.005, 0.3), ("waben", 0.25, 0.5), ("labyrinth", 0.2, 0.5)):
            with self.subTest(style):
                w = SmoothLife(128, 128, style, 9, 0.5, rng=random.Random(3)).step(120)
                self.assertTrue(0 <= w.cells.min() and w.cells.max() <= 1)
                self.assertTrue(low < w.cells.mean() < high, w.cells.mean())
        a, b = (SmoothLife(64, 64, rng=random.Random(5)).step(5).field() for _ in range(2))
        self.assertTrue((a == b).all())
        for wrong in (dict(style="x"), dict(radius=1), dict(radius=60), dict(dt=0)):
            with self.assertRaises(ValueError):
                SmoothLife(64, 64, **wrong)

    def test_eden(self):
        e = EdenGrowth(40, 30, 3, rng=random.Random(2)).step(300)
        self.assertEqual(e.count, 303)
        cells = {(x, y) for y in range(30) for x in range(40) if e.traits(-1)[y][x] >= 0}
        self.assertEqual(len(cells), 303)
        self.assertEqual({e.colony(x, y) for x, y in cells}, {0, 1, 2})
        todo, seen = [next(c for c in cells if e.colony(*c) == 0)], set()           # one colony hangs together
        while todo:
            x, y = c = todo.pop()
            if c not in seen and e.colony(x, y) == 0 and 0 <= x < 40 and 0 <= y < 30:
                seen.add(c)
                todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        self.assertEqual(len(seen), sum(e.colony(*c) == 0 for c in cells))
        self.assertTrue(e.step(5000).done)
        self.assertEqual(e.count, 1200)
        self.assertEqual(max(map(max, e.ages())), 1)
        half = EdenGrowth(20, 20, mask=lambda x, y: x < 10).step(999)
        self.assertEqual(half.count, 200)
        ragged, round_ = (EdenGrowth(80, 80, compact=c, rng=random.Random(1)).step(1500) for c in (0, 1))
        self.assertLess(len(round_._edge), len(ragged._edge))
        with self.assertRaises(ValueError):
            EdenGrowth(9, 9, [(20, 3)])
        with self.assertRaises(ValueError):
            EdenGrowth(9, 9, mask=lambda x, y: False)

    def test_percolation(self):
        field = [[0, 1, 0, 0],
                 [0, 1, 1, 0],
                 [0, 0, 1, 1],
                 [1, 0, 1, 0]]
        islands, bridge = percolation(field, p=0.5)
        self.assertEqual(islands, [[1, 0, 2, 2], [1, 0, 0, 2], [1, 1, 0, 0], [0, 1, 0, 3]])
        self.assertEqual(bridge, 1)
        self.assertEqual(percolation(5, 4, 0)[1], None)
        self.assertEqual(percolation(5, 4, 1)[0], [[1] * 5] * 4)
        rng = random.Random(4)
        self.assertEqual(sum(percolation(60, p=0.5, rng=rng)[1] is not None for _ in range(10)), 0)
        self.assertEqual(sum(percolation(60, p=0.7, rng=rng)[1] is not None for _ in range(10)), 10)

    def test_skeleton(self):
        bar = skeleton([(0, 0), (200, 0), (200, 40), (0, 40)], 5)
        self.assertTrue(all(abs(p[1] - 20) < 1.5 and abs(p[2] - 20) < 1 for s in bar for p in s))
        self.assertGreater(max(p[0] for s in bar for p in s), 160)
        self.assertGreater(len(skeleton([(0, 0), (200, 0), (200, 40), (0, 40)], 5, 1)), len(bar))      # with branches
        circle = [(100 * math.cos(a / 50 * math.pi), 100 * math.sin(a / 50 * math.pi)) for a in range(100)]
        ring = skeleton([circle, [(x / 2, y / 2) for x, y in circle]], 6)
        self.assertTrue(all(abs(math.hypot(p[0], p[1]) - 75) < 2 for s in ring for p in s))
        self.assertAlmostEqual(sum(math.dist(a[:2], b[:2]) for a, b in ring), math.tau * 75, delta=15)
        self.assertEqual(skeleton([]), [])
        with self.assertRaises(ValueError):
            skeleton(circle, 0)
        with self.assertRaisesRegex(ValueError, "spacing"):
            skeleton(circle, 0.01)


@unittest.skipUnless(NUMPY and PILLOW, "numpy und Pillow nötig")
class DatabendTests(unittest.TestCase):
    def setUp(self):
        import numpy as np
        self.np = np
        y, x = np.mgrid[:96, :128]
        self.img = np.dstack([x / 128, y / 96, 0.5 + 0.5 * np.sin(x / 5) * np.cos(y / 7)])

    def test_glitches(self):
        from PIL import ImageFile
        before = ImageFile.LOAD_TRUNCATED_IMAGES
        for f in (jpeg_glitch, data_glitch, noise_smear):
            with self.subTest(f.__name__):
                a, b, c = (f(self.img, rng=random.Random(s)).pixels for s in (1, 1, 2))
                self.assertEqual(a.shape[:2], (96, 128))
                self.assertTrue((a == b).all())
                self.assertFalse((a == c).all())
        self.assertEqual(ImageFile.LOAD_TRUNCATED_IMAGES, before)
        clean = jpeg_glitch(self.img, 0, 95).pixels
        self.assertLess(self.np.abs(clean[..., :3] - self.img).mean(), 0.05)
        crushed = data_glitch(self.img, 0, 7).pixels[..., :3]
        self.assertEqual(set(self.np.unique(crushed).tolist()), {0.0, 1.0})
        self.assertEqual(noise_smear(self.img, 20, 30, pixel=5).pixels.shape[:2], (96, 128))
        with self.assertRaises(ValueError):
            noise_smear(self.img, scale=0)

    def test_datamosh(self):
        np = self.np
        grain = np.random.default_rng(1).random((120, 160))
        for _ in range(2):
            grain = (grain + np.roll(grain, 1, 0) + np.roll(grain, 1, 1)) / 3
        old, new = grain[20:100, 20:132], grain[17:97, 15:127]                       # moved by (+5, +3)
        m = Datamosh(16, 6, 0)
        a = np.dstack([old] * 4)
        dx, dy = m.motion(a, np.dstack([new] * 4))
        self.assertTrue((dx == 5).all() and (dy == 3).all())
        other = np.dstack([np.linspace(0, 1, 112)[None].repeat(80, 0)] * 3)
        m.push(np.dstack([old] * 3))
        m._held[..., :3] = other                                                    # an old picture is still standing
        moved = m.push(np.dstack([new] * 3)).pixels
        self.assertTrue(np.abs(moved[10:60, 20:90, 0] - other[7:57, 15:85, 0]).max() < 0.02)
        self.assertLess(np.abs(m.key().push(np.dstack([old] * 3)).pixels[..., 0] - old).max(), 0.01)
        with self.assertRaises(ValueError):
            Datamosh(2)

    def test_examples_150_to_156(self):
        variants = {150: ("Regel", ("gleiter", "waben", "labyrinth")), 151: ("Keime", (1, 12)),
                    152: ("Form", ("kreis", "quadrat")), 153: ("Form", ("wesen", "wurzel", "ring")),
                    154: ("Fehler", ("jpeg", "bytes", "beide")), 155: ("Blockgröße", (8, 30)),
                    156: ("Motiv", ("farben", "beispiel:kugeln"))}
        for n, (name, values) in variants.items():
            code = next((ROOT / "plotart/sketch/examples").glob(f"{n}_*.py")).read_text(encoding="utf-8")
            for value in values:
                with self.subTest(n=n, value=value):
                    r = run_sketch(code, {name: value}, seed=3)
                    self.assertIsNone(r["error"], r["error"])


class OptionalTests(unittest.TestCase):
    def test_without_numpy_and_browser(self):
        with mock.patch.dict(sys.modules, {"numpy": None}):
            for f in (lambda: SmoothLife(64, 64), lambda: jpeg_glitch([]), lambda: Datamosh()):
                with self.assertRaisesRegex(ValueError, "pip install numpy"):
                    f()
        for file in ("tools/build_web.py", "plotart/viewer.py"):
            text = (ROOT / file).read_text(encoding="utf-8")
            for name in ("SmoothLife", "jpeg_glitch", "data_glitch", "Datamosh", "noise_smear"):
                self.assertIn(name, text)

    def test_small_paper(self):
        r = run_sketch('size("Visitenkarte", landscape=True)\nprint(width, height)')
        self.assertIn("85 55", str(r["log"]))


if __name__ == "__main__":
    unittest.main()
