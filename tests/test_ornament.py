"""Ornament & Muster (IX): tilings, star patterns, wallpaper groups, Chladni figures. Pure Python."""
import math
import random
import unittest
from pathlib import Path

from plotart.sketch import execute, run_sketch
from plotart.sketch.algorithms.ornament import (TILINGS, WALLPAPER_GROUPS, ChladniSand, _GROUPS, _mul, _operation,
                                                chladni, star_pattern, tiling, wallpaper_matrices)

EXAMPLES = Path(__file__).resolve().parent.parent / "plotart" / "sketch" / "examples"


def inside(poly, x, y):
    hit = False
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            hit = not hit
    return hit


class TilingTests(unittest.TestCase):
    def test_every_point_lies_in_exactly_one_tile(self):
        rng = random.Random(1)
        points = [(rng.uniform(0, 300), rng.uniform(0, 200)) for _ in range(250)]
        for name, size, symmetry in [(n, 21, 5) for n in TILINGS] + [("spectre", 7, 5), ("penrose", 40, 8),
                                                                     ("penrose", 15, 7), ("penrose", 300, 5)]:
            with self.subTest(name=name, size=size, symmetry=symmetry):
                tiles = tiling(name, 300, 200, size, symmetry, rng=random.Random(2))
                for x, y in points:
                    self.assertEqual(sum(inside(t, x, y) for t in tiles), 1)

    def test_edges_have_the_given_length(self):
        for name in TILINGS:
            for t in tiling(name, 200, 200, 25):
                for p, q in zip(t, t[1:] + t[:1]):
                    self.assertAlmostEqual(math.dist(p, q), 25, places=6)

    def test_spectre_is_one_tile_without_mirror_image(self):
        def turns(t):
            return tuple(round((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]), 6)
                         for a, b, c in zip(t, t[1:] + t[:1], t[2:] + t[:2]))
        self.assertEqual(len({turns(t) for t in tiling("spectre", 800, 800, 20)}), 1)

    def test_errors(self):
        for args in (("x", 9, 9), ("quadrate", 0, 9), ("penrose", 9, 9, 5, 3)):
            with self.assertRaises(ValueError):
                tiling(*args)


class StarTests(unittest.TestCase):
    def test_star_in_a_square(self):
        square = [(0, 0), (2, 0), (2, 2), (0, 2)]
        for poly in (square, square[::-1]):                             # both orientations
            star = star_pattern([poly], 60)[0]
            self.assertEqual(len(star), 8)
            for x, y in star:
                self.assertTrue(0 <= x <= 2 and 0 <= y <= 2)
            # the lines leave the edge midpoints at 60 degrees
            tip, valley = star[0], star[1]
            edge = [abs(valley[0] - tip[0]), abs(valley[1] - tip[1])]
            self.assertAlmostEqual(math.degrees(math.atan2(max(edge), min(edge))), 60)

    def test_neighbours_meet_in_straight_lines(self):
        stars = star_pattern(tiling("4.8.8", 300, 300, 50), 65)
        ends = {}
        for s in stars:
            for i in range(0, len(s), 2):
                for q in (s[i - 1], s[i + 1]):
                    key = (round(s[i][0], 3), round(s[i][1], 3))
                    ends.setdefault(key, []).append(math.atan2(q[1] - s[i][1], q[0] - s[i][0]))
        full = [v for v in ends.values() if len(v) == 4]
        self.assertGreater(len(full), 10)
        for v in full:
            for a in v:                                                 # every line goes on on the other side
                self.assertLess(min(abs(math.remainder(a + math.pi - b, math.tau)) for b in v), 1e-6)

    def test_any_convex_polygon_and_errors(self):
        self.assertEqual(len(star_pattern([[(0, 0), (90, 5), (40, 7)]], 80)[0]), 6)
        with self.assertRaises(ValueError):
            star_pattern([], 90)


class WallpaperTests(unittest.TestCase):
    ORDER = dict(p1=1, p2=2, pm=2, pg=2, cm=4, pmm=4, pmg=4, pgg=4, cmm=8, p4=4, p4m=8, p4g=8, p3=3, p3m1=6, p31m=6,
                 p6=6, p6m=12)

    def test_all_17_are_groups(self):
        self.assertEqual(set(WALLPAPER_GROUPS), set(self.ORDER))

        def cell(m):                                                    # the same up to lattice translations
            return tuple(round(v, 6) % 1 if i in (2, 5) else round(v, 6) for i, v in enumerate(m))
        for name, (_lattice, text, centred) in _GROUPS.items():
            ops = [_operation(t) for t in text.split()]
            if centred:
                ops += [(a, b, c + .5, d, e, f + .5) for a, b, c, d, e, f in ops]
            known = {cell(m) for m in ops}
            self.assertEqual(len(known), self.ORDER[name], name)
            self.assertEqual({cell(_mul(a, b)) for a in ops for b in ops}, known, name)

    def test_matrices_keep_lengths(self):
        for name in WALLPAPER_GROUPS:
            ms = wallpaper_matrices(name, 300, 200, 90)
            mirrored = 0
            for a, b, c, d, _e, _f in ms:
                self.assertAlmostEqual(math.hypot(a, b), 1)
                self.assertAlmostEqual(math.hypot(c, d), 1)
                self.assertAlmostEqual(a * c + b * d, 0)
                mirrored += a * d - b * c < 0
            self.assertEqual(mirrored * 2, 0 if name in ("p1", "p2", "p3", "p4", "p6") else len(ms), name)

    def test_sketch_function(self):
        sk, _log, err, _ms = execute("size(300, 200)\nwallpaper(lambda: circle(20, 10, 5), 'p4g', 80)")
        self.assertIsNone(err)
        self.assertEqual(len(sk.items), len(wallpaper_matrices("p4g", 300, 200, 80)))
        for bad in ("wallpaper(circle(1, 1, 1), 'p4')", "wallpaper(lambda: 0, 'p5')"):
            self.assertIsNotNone(run_sketch("size(99, 99)\n" + bad)["error"])

    def test_apply_matrix(self):
        src = "size(9, 9)\n{}\ncircle(0, 0, 2)"
        a = execute(src.format("apply_matrix(0, 1, -1, 0, 3, 4)"))[0]
        b = execute(src.format("translate(3, 4); rotate(HALF_PI)"))[0]
        self.assertEqual(len(a._matrix), 6)
        for u, v in zip(a._matrix, b._matrix):
            self.assertAlmostEqual(u, v)


class ChladniTests(unittest.TestCase):
    def test_field(self):
        f = chladni(41, 41, (3, 5))
        self.assertAlmostEqual(max(abs(v) for r in f for v in r), 1)
        for i in range(41):
            self.assertAlmostEqual(f[i][i], 0)                          # the diagonal always rests
            self.assertAlmostEqual(f[i][7], -f[7][i])
        with self.assertRaises(ValueError):
            chladni(9, 9, (2, 2))
        self.assertEqual(len(chladni(9, 5, [(1, 2), (2, 3, 0.5)])), 5)

    def test_sand_settles_on_the_lines(self):
        def unrest(s):
            return sum(abs(s.field[int(y / 100 * 160)][int(x / 100 * 160)]) for x, y in s.grains) / len(s.grains)
        s = ChladniSand(800, 100, 100, (3, 5), rng=random.Random(1))
        start = unrest(s)
        s.step(150)
        self.assertLess(unrest(s), start * 0.3)
        self.assertTrue(all(0 <= x <= 100 and 0 <= y <= 100 for x, y in s.grains))
        self.assertGreater(unrest(s.play((4, 7))), start * 0.4)


class ExampleTests(unittest.TestCase):
    def test_examples_72_to_75(self):
        paths = [p for n in range(72, 76) for p in EXAMPLES.glob(f"{n}_*.py")]
        self.assertEqual(len(paths), 4)
        for path in paths:
            with self.subTest(path.name):
                r = run_sketch(path.read_text(encoding="utf-8"), seed=3)
                self.assertIsNone(r["error"], r["error"])
                self.assertGreater(r["items"], 0)


if __name__ == "__main__":
    unittest.main()
