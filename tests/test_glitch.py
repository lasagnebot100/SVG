"""Glitch & Bild (X): pixel sorting, channel shift, slices, slit scan, stippling."""
import importlib.util
import math
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

from plotart.sketch import run_sketch
from plotart.sketch.algorithms import glitch

READY = all(importlib.util.find_spec(m) for m in ("numpy", "PIL"))
ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "plotart" / "sketch" / "examples"


def noise(w=40, h=30, seed=1):
    import numpy as np
    from plotart.sketch.raster import create_image
    px = np.random.default_rng(seed).integers(0, 256, (h, w, 3), dtype=np.uint8)
    return create_image(w, h).set_pixels(px)


def raw(img):
    import numpy as np
    return np.asarray(img.to_pil())[..., :3].astype(int)


@unittest.skipUnless(READY, "numpy oder Pillow fehlt")
class SortTests(unittest.TestCase):
    def test_all_sorts_whole_rows(self):
        import numpy as np
        img = noise()
        for angle, axis, sign in ((0, 1, 1), (180, 1, -1), (90, 0, 1), (270, 0, -1)):
            out = raw(glitch.pixel_sort(img, intervals="all", angle=angle))
            light = out @ np.array([299, 587, 114])
            self.assertTrue((np.diff(light, axis=axis) * sign >= 0).all(), angle)

    def test_right_angles_keep_every_pixel(self):
        import numpy as np
        img = noise()
        for how in glitch.SORT_INTERVALS:
            for key in glitch.SORT_KEYS:
                for angle in (0, 90):
                    out = raw(glitch.pixel_sort(img, key, how, angle=angle, length=9, rng=random.Random(3)))
                    a, b = (np.sort(v.reshape(-1, 3) @ np.array([65536, 256, 1])) for v in (raw(img), out))
                    self.assertTrue((a == b).all(), (how, key, angle))
                    self.assertFalse((out == raw(img)).all(), (how, key, angle))

    def test_threshold_leaves_the_rest_alone(self):
        import numpy as np
        img = noise()
        before, after = raw(img), raw(glitch.pixel_sort(img, low=0.4, high=0.7))
        light = before @ np.array([0.299, 0.587, 0.114]) / 255
        rest = (light < 0.39) | (light > 0.71)
        self.assertTrue((before[rest] == after[rest]).all())

    def test_slanted_and_errors(self):
        img = noise()
        out = glitch.pixel_sort(img, angle=30, intervals="all")
        self.assertEqual(out.size, img.size)
        colours = {tuple(c) for c in raw(img).reshape(-1, 3)}
        self.assertTrue({tuple(c) for c in raw(out).reshape(-1, 3)} <= colours)
        for kw in ({"key": "x"}, {"intervals": "x"}, {"img": 5}):
            with self.assertRaises(ValueError):
                glitch.pixel_sort(**{"img": img, **kw})


@unittest.skipUnless(READY, "numpy oder Pillow fehlt")
class ShiftTests(unittest.TestCase):
    def test_channels(self):
        img = noise()
        a, b = raw(img), raw(glitch.channel_shift(img, 5, wrap=True))
        self.assertTrue((b[..., 1] == a[..., 1]).all())
        self.assertTrue((b[:, 5:, 0] == a[:, :-5, 0]).all())
        self.assertTrue((b[:, :-5, 2] == a[:, 5:, 2]).all())
        self.assertTrue((raw(glitch.channel_shift(img, 0, 0)) == a).all())
        self.assertEqual(glitch.channel_shift(img, 500, -500).size, img.size)

    def test_slices(self):
        img = noise()
        a, b = (raw(glitch.slice_shift(img, 10, 8, 0.6, blocks=3, rng=random.Random(2))) for _ in range(2))
        self.assertTrue((a == b).all())
        self.assertFalse((a == raw(img)).all())
        self.assertTrue((raw(glitch.slice_shift(img, chance=0)) == raw(img)).all())

    def test_slit_scan(self):
        import numpy as np
        from plotart.sketch.raster import create_image
        for axis in ("x", "y"):
            scan = glitch.SlitScan(5, axis)
            with self.assertRaises(ValueError):
                scan.image()
            for k in range(8):                                          # frame k is filled with the grey 10·k
                scan.push(create_image(5, 5, 10 * k))
            out = raw(scan.image())[..., 0]
            self.assertEqual((out[0] if axis == "x" else out[:, 0]).tolist(), [70, 60, 50, 40, 30])
        for order, want in (("center", [30, 50, 70, 50, 30]), (lambda t: 0, [70] * 5)):
            scan.order, scan.axis = order, "x"
            self.assertEqual(raw(scan.image())[0, :, 0].tolist(), want)
        scan = glitch.SlitScan(2, "x", smooth=True)
        scan.push(create_image(5, 5, 100)).push(create_image(5, 5, 0))
        self.assertTrue(np.allclose(raw(scan.image())[0, :, 0], [0, 25, 50, 75, 100], atol=1))
        with self.assertRaises(ValueError):
            scan.push(create_image(4, 5))
        for args in ((0,), (5, "z"), (5, "x", "zufall")):
            with self.assertRaises(ValueError):
                glitch.SlitScan(*args)


@unittest.skipUnless(READY, "numpy oder Pillow fehlt")
class StippleTests(unittest.TestCase):
    def test_density_follows_the_picture(self):
        import numpy as np
        ramp = np.tile(np.linspace(0, 1, 100), (100, 1))                # dark on the left
        pts = glitch.stipple(ramp, 1500, 400, 400, contrast=1, rng=random.Random(1))
        self.assertEqual(len(pts), 1500)
        self.assertTrue(all(0 <= x <= 400 and 0 <= y <= 400 and 0.8 <= r <= 2.6 for x, y, r in pts))
        left = sum(x < 200 for x, _, _ in pts) / 1500
        self.assertAlmostEqual(left, 0.75, delta=0.06)                  # integral of 1 − x over the left half
        flipped = glitch.stipple(ramp, 1500, 400, 400, contrast=1, invert=True, rng=random.Random(1))
        self.assertAlmostEqual(sum(x < 200 for x, _, _ in flipped) / 1500, 0.25, delta=0.06)

    def test_points_keep_their_distance(self):
        import numpy as np
        pts = glitch.stipple(np.zeros((50, 50)), 400, 200, 200, rng=random.Random(1))
        near = [min(math.dist(a[:2], b[:2]) for b in pts if b is not a) for a in pts]
        self.assertGreater(min(near), 5)                                # a perfect hexagonal packing has 10.7
        self.assertGreater(sum(near) / len(near), 8)

    def test_nearest_is_almost_always_exact(self):
        import numpy as np
        gen = np.random.default_rng(1)
        sx, sy = gen.random(150) * 90, gen.random(150) * 60
        yy, xx = np.mgrid[0:60, 0:90] + 0.5
        label = np.full((60, 90), -1, dtype=np.intp)
        label[sy.astype(int), sx.astype(int)] = np.arange(150)
        got = glitch._nearest(np, label, sx, sy, xx, yy, [64, 32, 16, 8, 4, 2, 1, 1])
        want = ((sx[:, None, None] - xx) ** 2 + (sy[:, None, None] - yy) ** 2).argmin(axis=0)
        self.assertGreater((got == want).mean(), 0.99)

    def test_empty_and_errors(self):
        import numpy as np
        self.assertEqual(glitch.stipple(np.ones((9, 9)), 50), [])
        self.assertEqual(len(glitch.stipple(np.zeros((9, 9)), 1)), 1)
        with self.assertRaises(ValueError):
            glitch.stipple(np.zeros((9, 9)), 0)


class ExampleTests(unittest.TestCase):
    @unittest.skipUnless(READY, "numpy oder Pillow fehlt")
    def test_examples_76_to_78(self):
        paths = [p for n in (76, 77, 78) for p in EXAMPLES.glob(f"{n}_*.py")]
        self.assertEqual(len(paths), 3)
        for path in paths:
            with self.subTest(path.name):
                r = run_sketch(path.read_text(encoding="utf-8"), seed=3)
                self.assertIsNone(r["error"], r["error"])
                self.assertGreater(r["items"], 0)

    def test_message_without_numpy(self):
        with mock.patch.dict(sys.modules, {"numpy": None}):
            for call in (lambda: glitch.pixel_sort(None), lambda: glitch.channel_shift(None),
                         lambda: glitch.slice_shift(None), lambda: glitch.SlitScan(), lambda: glitch.stipple(None)):
                with self.assertRaisesRegex(ValueError, "pip install numpy"):
                    call()

    def test_browser_packages(self):
        for file in ("tools/build_web.py", "plotart/viewer.py"):
            text = (ROOT / file).read_text(encoding="utf-8")
            for name in ("ParticleLife", "PrimordialParticles", "Lenia", "pixel_sort", "channel_shift", "slice_shift",
                         "SlitScan", "stipple"):
                self.assertIn(name, text)


if __name__ == "__main__":
    unittest.main()
