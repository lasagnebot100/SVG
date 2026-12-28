"""Textil & Fläche, Gravur & Op-Art, Leiterplatte, Isometrie und Farbversatz (Beispiele 100–117)."""
import math
import random
import unittest
from pathlib import Path

from plotart.sketch import run_sketch
from plotart.sketch.algorithms.engrave import ascii_art, bulge, engrave, guilloche, halftone, morph_shapes
from plotart.sketch.algorithms.technical import circuit_board, iso_box, iso_point
from plotart.sketch.algorithms.textile import brick_layout, clip_line, dashes, sashiko, thread_colors, weave

EXAMPLES = Path(__file__).resolve().parents[1] / "plotart/sketch/examples"


class TextileTests(unittest.TestCase):
    def test_weaves(self):
        for name in ("leinwand", "koeper", "fischgrat", "korb"):
            p = weave(16, 16, name)
            self.assertEqual(sum(map(sum, p)), 128, name)      # balanced: half warp, half weft
        self.assertEqual(sum(map(sum, weave(10, 10, "atlas"))), 80)
        self.assertEqual(weave(4, 2, ["X.", ".X"]), [[True, False] * 2, [False, True] * 2])
        for bad in ("filz", [], [""]):
            with self.assertRaises(ValueError):
                weave(4, 4, bad)

    def test_tartan_mirrors_at_the_pivots(self):
        self.assertEqual("".join(thread_colors([("a", 2), ("b", 1), ("c", 3)], 14)), "aabcccbaabcccb")
        self.assertEqual("".join(thread_colors([("a", 2), ("b", 1)], 6, mirror=False)), "aabaab")
        with self.assertRaises(ValueError):
            thread_colors([], 5)

    def test_sashiko_stays_inside(self):
        for name in ("hanfblatt", "muenzen", "wellen", "zufall"):
            lines = sashiko(name, 300, 200, 40, random.Random(1))
            self.assertGreater(len(lines), 30)
            for x, y in (p for line in lines for p in line):
                self.assertTrue(-1e-6 <= x <= 300 + 1e-6 and -1e-6 <= y <= 200 + 1e-6)
        with self.assertRaises(ValueError):
            sashiko("karo")
        self.assertEqual(clip_line([(-5, 5), (15, 5)], 10, 10), [[(0, 5), (10, 5)]])

    def test_dashes(self):
        d = dashes([(0, 0), (50, 0), (50, 50)], 10, 6)
        self.assertAlmostEqual(sum(math.dist(a, b) for s in d for a, b in zip(s, s[1:])), 64)
        self.assertEqual(len(dashes([(0, 0), (30, 0)], 10, 0)), 1)
        with self.assertRaises(ValueError):
            dashes([(0, 0), (1, 0)], 0)

    def test_bricks_have_no_gaps(self):
        for name in ("laeufer", "fischgrat", "korb"):
            for k in (1, 2, 3, 5):
                seen = {}
                for x, y, w, h in brick_layout(20, 20, k, 1, name):
                    for a in range(round(2 * x), round(2 * (x + w))):
                        for b in range(round(y), round(y + h)):
                            seen[a, b] = seen.get((a, b), 0) + 1
                self.assertTrue(all(seen.get((a, b)) == 1 for a in range(40) for b in range(20)), (name, k))
        with self.assertRaises(ValueError):
            brick_layout(10, 10, pattern="wild")


class EngraveTests(unittest.TestCase):
    def test_guilloche_stays_in_its_ring(self):
        for line in guilloche(50, 90, 7, 5, 0.4):
            self.assertAlmostEqual(math.dist(line[0], line[-1]), 0, 6)
            self.assertTrue(all(50 - 1e-6 <= math.hypot(*p) <= 90 + 1e-6 for p in line))
        with self.assertRaises(ValueError):
            guilloche(1, 2, ripple=3)

    def test_engraving_and_screen_follow_the_tone(self):
        def area(poly):
            return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))) / 2
        self.assertEqual(engrave(0.0, 100, 100), [])
        got = sum(map(area, engrave(0.5, 400, 400, 5, 0.3, width=1.0, step=1))) / 160000
        self.assertAlmostEqual(got, 0.5, delta=0.02)
        for tone in (0.2, 0.6):
            dots = sum(math.pi * d * d / 4 for _x, _y, d in halftone(tone, 400, 400, 8, 0.5)) / 160000
            self.assertAlmostEqual(dots, tone, delta=0.03)

    def test_bulge(self):
        self.assertEqual(bulge(100, 0, 0, 0, 50), (100, 0))
        self.assertEqual(bulge(0, 0, 0, 0, 50), (0, 0))
        self.assertGreater(bulge(10, 0, 0, 0, 50)[0], 10)
        x, y = bulge(*bulge(10, 5, 0, 0, 50, 1), 0, 0, 50, -1)
        self.assertAlmostEqual(x, 10)
        self.assertAlmostEqual(y, 5)

    def test_morph(self):
        a = [(0, 0), (10, 0), (10, 10), (0, 10)]
        b = [(20, 10), (20, 0), (30, 0), (30, 10)]              # the same square, other start and direction
        half = morph_shapes(a, b, 0.5, 40)
        self.assertEqual(len(half), 40)
        self.assertAlmostEqual(min(p[0] for p in half), 10, 5)
        self.assertAlmostEqual(max(p[0] for p in half), 20, 5)
        with self.assertRaises(ValueError):
            morph_shapes(a, [(0, 0), (1, 1)], 0.5)

    def test_ascii(self):
        self.assertEqual(ascii_art(lambda x, y: x, 3, 2, " +#"), [" +#", " +#"])
        with self.assertRaises(ValueError):
            ascii_art(0, 0, 1)


class TechnicalTests(unittest.TestCase):
    def test_traces_never_touch(self):
        for seed in range(4):
            b = circuit_board(50, 50, 4, 60, random.Random(seed))
            self.assertGreater(len(b["traces"]), 20)
            nodes = [p for w in b["traces"] for p in w]
            self.assertEqual(len(nodes), len(set(nodes)))
            blocked = {(i, j) for x, y, w, h in b["chips"] for i in range(x, x + w + 1) for j in range(y, y + h + 1)}
            self.assertFalse(blocked & set(nodes))
            steps = [s for w in b["traces"] for s in zip(w, w[1:])]
            self.assertTrue(all(max(abs(p[0] - q[0]), abs(p[1] - q[1])) == 1 for p, q in steps))
            middles = [((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in steps]
            self.assertEqual(len(middles), len(set(middles)))   # no two diagonals cross
        self.assertEqual(circuit_board(30, 30, 2, 9, random.Random(5)), circuit_board(30, 30, 2, 9, random.Random(5)))

    def test_iso(self):
        self.assertEqual(iso_point(1, 1, 1), (0, 0))
        top, left, right = iso_box(0, 0, 0, 1, 1, 1, 10)
        self.assertEqual((len(top), len(left), len(right)), (4, 4, 4))
        self.assertEqual(set(left) & set(right), {iso_point(1, 1, 0, 10), iso_point(1, 1, 1, 10)})


class SketchTests(unittest.TestCase):
    def test_rgb_split(self):
        code = "size(100,100)\nbackground(0)\ndef m(c):\n    no_stroke(); fill(c); circle(50, 50, 40)\nrgb_split(m, 4)"
        r = run_sketch(code)
        self.assertIsNone(r["error"], r["error"])
        self.assertEqual(r["svg"].count("mix-blend-mode:screen"), 3)
        self.assertIn("motif", run_sketch("size(9,9)\nrgb_split(5)")["error"]["message"])

    def test_examples_100_to_117(self):
        variants = {100: ("Muster", ("schach", "wuerfel", "streifen")), 101: ("Bindung", ("leinwand", "fischgrat", "atlas")),
                    102: ("Bindung", ("koeper", "leinwand")), 103: ("Muster", ("alle", "zufall")),
                    104: ("Verband", ("laeufer", "fischgrat", "korb")), 105: ("Teile je Viertel", (1, 4)),
                    106: ("Ringe", (1, 7)), 107: ("Motiv", ("kugeln", "bild")), 108: ("Chips", (0, 6)),
                    109: ("Fenster", (True, False)), 110: ("Form", ("kugel", "tuch", "tropfen")),
                    111: ("Ziel", ("kreis", "block", "stern")), 112: ("Gefüllt", (False, True)),
                    113: ("Farben", ("cmyk", "rgb")), 114: ("Schar", ("ringe", "strahlen", "wellen")),
                    115: ("Ring", (True, False)), 116: ("Balken", (4, 22)), 117: ("Blüten", (0.0, 1.0))}
        for n, (name, values) in variants.items():
            code = next(EXAMPLES.glob(f"{n}_*.py")).read_text(encoding="utf-8")
            for value in values:
                with self.subTest(n=n, value=value):
                    r = run_sketch(code, {name: value}, seed=3)
                    self.assertIsNone(r["error"], r["error"])
                    self.assertGreater(r["items"], 0)


if __name__ == "__main__":
    unittest.main()
