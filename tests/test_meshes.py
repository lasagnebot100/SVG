"""Polyeder, Conway-Umformungen, Kuppeln, Unterteilung, Gitter, Minimalflächen (Beispiele 146–149)."""
import math
import sys
import unittest
from collections import Counter
from importlib.util import find_spec
from pathlib import Path
from unittest import mock

from plotart.sketch import run_sketch
from plotart.sketch.algorithms.meshes import (OPERATORS, PERIODIC, SURFACES, conway, extrude_faces, geodesic, lattice,
                                              mesh_edges, minimal_surface, polyhedron, smooth_mesh, subdivide_mesh)

ROOT = Path(__file__).resolve().parents[1]
NUMPY = find_spec("numpy")


def volume(m):
    """Enclosed volume; negative if the faces point inwards."""
    v, total = m[0], 0.0
    for f in m[1]:
        (ax, ay, az) = v[f[0]]
        for i, j in zip(f[1:], f[2:]):
            (bx, by, bz), (cx, cy, cz) = v[i], v[j]
            total += ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx)
    return total / 6


def closed(m):
    sides = Counter((a, b) for f in m[1] for a, b in zip(f, f[1:] + f[:1]))
    return all(n == 1 and sides[b, a] == 1 for (a, b), n in sides.items())


def counts(m):
    return len(m[0]), len(mesh_edges(m)), len(m[1])


class MeshTests(unittest.TestCase):
    def solid(self, m, vef=None):
        self.assertTrue(closed(m))
        self.assertGreater(volume(m), 0)
        if vef:
            self.assertEqual(counts(m), vef)

    def test_platonic(self):
        for name, vef in (("tetraeder", (4, 6, 4)), ("wuerfel", (8, 12, 6)), ("oktaeder", (6, 12, 8)),
                          ("dodekaeder", (20, 30, 12)), ("ikosaeder", (12, 30, 20))):
            with self.subTest(name):
                m = polyhedron(name, 50)
                self.solid(m, vef)
                self.assertTrue(all(abs(math.hypot(*p) - 50) < 1e-9 for p in m[0]))
                length = [math.dist(a, b) for a, b in mesh_edges(m)]
                self.assertAlmostEqual(min(length), max(length), 9)
        with self.assertRaises(ValueError):
            polyhedron("kugel")

    def test_conway(self):
        known = {"tI": (60, 90, 32), "aC": (12, 24, 14), "eC": (24, 48, 26), "bC": (48, 72, 26), "sC": (24, 60, 38),
                 "tO": (24, 36, 14), "jC": (14, 24, 12), "oC": (26, 48, 24), "gC": (38, 60, 24), "wC": (56, 84, 30),
                 "cC": (32, 48, 18), "dD": (12, 30, 20), "P6": (12, 18, 8), "A5": (10, 20, 12), "Y4": (5, 8, 5)}
        for text, vef in known.items():
            with self.subTest(text):
                self.solid(conway(text, 100), vef)
        football = conway("tI", 100)
        self.assertEqual(Counter(map(len, football[1])), {5: 12, 6: 20})
        length = [math.dist(a, b) for a, b in mesh_edges(football)]
        self.assertLess(max(length) / min(length), 1.02)
        self.assertEqual(Counter(map(len, conway("k5tI")[1])), {3: 60, 6: 20})      # only the pentagons get a tip
        for op in OPERATORS:                                                        # long chains stay in shape
            with self.subTest(op):
                self.solid(conway(op + "gD", 100))
        self.solid(conway("t", start=polyhedron("wuerfel", 3)), (24, 36, 14))
        for wrong in ("tX", "", "qC", "P", "P2", "t-C"):
            with self.subTest(wrong), self.assertRaises(ValueError):
                conway(wrong)
        with self.assertRaisesRegex(ValueError, "Loch"):
            conway("d", start=geodesic(2, 1, True))
        with self.assertRaisesRegex(ValueError, "weniger"):
            conway("wwwwwwD")

    def test_geodesic(self):
        self.solid(geodesic(3, 10), (92, 270, 180))
        dome = geodesic(4, 10, True)
        self.assertEqual(len(dome[1]), 160)
        self.assertAlmostEqual(max(p[1] for p in dome[0]), 0, 6)                    # a level rim, the top is up (−y)
        self.assertAlmostEqual(min(p[1] for p in dome[0]), -10, 6)

    def test_reshaping(self):
        cube = polyhedron("wuerfel", 1)
        flat, soft = subdivide_mesh(cube, 2, False), subdivide_mesh(cube, 2)
        self.solid(flat, (98, 192, 96))
        self.solid(soft, (98, 192, 96))
        self.assertAlmostEqual(volume(flat), volume(cube), 9)
        self.assertLess(volume(soft), volume(cube))
        rough = [tuple(c * (1.1 if i % 2 else 0.9) for c in p) for i, p in enumerate(geodesic(4, 10)[0])]
        ball = smooth_mesh((rough, geodesic(4, 10)[1]), 10)
        spread = [math.hypot(*p) for p in ball[0]]
        self.assertLess(max(spread) - min(spread), 1.0)
        self.assertAlmostEqual(volume(ball) / volume(geodesic(4, 10)), 1, delta=0.1)
        arms = extrude_faces(cube, [1, 0, 0, None, 0, -0.2], 0.5, 0.3)
        self.solid(arms, (16, 28, 14))
        self.assertEqual(counts(extrude_faces(cube, lambda i, c: 1)), (32, 60, 30))
        with self.assertRaises(ValueError):
            extrude_faces(cube, [1, 2])
        for skin in (geodesic(2, 10), geodesic(2, 10, True)):                       # the open one gets a rim
            self.solid(lattice(skin, 0.3, 1))
        with self.assertRaises(ValueError):
            lattice(cube, 1.5)
        with self.assertRaisesRegex(ValueError, "Erwartet"):
            subdivide_mesh([1, 2, 3])
        with self.assertRaisesRegex(ValueError, "Punktnummern"):
            smooth_mesh(([(0, 0, 0)], [[0, 1, 2]]))

    def test_minimal_surfaces(self):
        for name in SURFACES:
            if name in PERIODIC and not NUMPY:
                continue
            with self.subTest(name):
                m = minimal_surface(name, 100, 20)
                self.assertLess(max(abs(c) for p in m[0] for c in p), 51)
                if name in PERIODIC:
                    self.assertGreater(volume(m), 0)
        # bending the catenoid does not stretch it: edges keep their length at every stage
        first, half = (mesh_edges(minimal_surface("katenoid", 100, 60, t)) for t in (0, 0.5))
        for (a, b), (c, d) in zip(first[::50], half[::50]):
            self.assertAlmostEqual(math.dist(a, b), math.dist(c, d), delta=0.02)
        with self.assertRaises(ValueError):
            minimal_surface("seife")

    def test_without_numpy_and_browser(self):
        with mock.patch.dict(sys.modules, {"numpy": None}):
            with self.assertRaisesRegex(ValueError, "pip install numpy"):
                minimal_surface("gyroid")
            self.assertTrue(minimal_surface("enneper", 10, 8)[1])
        for file in ("tools/build_web.py", "plotart/viewer.py"):
            self.assertIn("minimal_surface", (ROOT / file).read_text(encoding="utf-8"))

    def test_examples_146_to_149(self):
        variants = {146: ("Ausgangskörper", "TCODI"), 147: ("Teilung", (2, 6)),
                    148: ("Fläche", SURFACES), 149: ("Haut", ("gitter", "glatt", "kantig"))}
        for n, (name, values) in variants.items():
            code = next((ROOT / "plotart/sketch/examples").glob(f"{n}_*.py")).read_text(encoding="utf-8")
            for value in values:
                if value in PERIODIC and not NUMPY:
                    continue
                with self.subTest(n=n, value=value):
                    r = run_sketch(code, {name: value}, seed=3)
                    self.assertIsNone(r["error"], r["error"])


if __name__ == "__main__":
    unittest.main()
