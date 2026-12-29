"""Galaxien, Städte, Gelände, Planeten und Zellautomaten (Beispiele 270–284)."""
import math
import os
import random
import sys
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest import mock

from plotart.sketch import gpu, run_sketch
from plotart.sketch.algorithms import automata, worlds
from plotart.sketch.algorithms.city import BUILDINGS, HARBOUR, City, _area
from plotart.sketch.animation import Animation

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "plotart/sketch/examples"
NUMPY, PILLOW = find_spec("numpy"), find_spec("PIL")
CPU = mock.patch.dict(os.environ, {"PLOTART_GPU": "cpu"})
HAS_GPU = bool(NUMPY) and gpu.backend() is not None
if NUMPY:
    import numpy as np

    from plotart.sketch.galaxy import Galaxy


def rng(seed=1):
    return random.Random(seed)


class CityTests(unittest.TestCase):
    def test_parts_are_faces_and_lines_inside_the_picture(self):
        for style in ("raster", "gewachsen", "stern"):
            parts = City(26, style, rng=rng(2)).view(800, 600)
            kinds = {p.kind for p in parts}
            self.assertTrue({"wasser", "welle", "boden", "wand", "dach", "fenster", "schatten"} <= kinds, kinds)
            for p in parts:
                if p.closed and p.kind != "baum":
                    self.assertGreater(_area(p.points), 0)            # everything faces the viewer
                self.assertTrue(0 <= p.tone <= 1)
                self.assertTrue(all(-1 < x < 801 for x, _ in p.points))

    def test_far_to_near(self):
        """The ground of every block comes before its houses, and near houses come after far ones."""
        city = City(24, harbour=0, neon=0, rng=rng(5))
        for angle in (0.3, 2.0, 4.0, 5.5):
            order = []

            def walk(node, sx=math.sin(angle), sy=math.cos(angle)):
                if node is None:
                    return
                if node[0] == "schnitt":
                    _, (nx, ny), front, back, *street = node
                    first = nx * sx + ny * sy < 0
                    walk(front if first else back)
                    order.extend(i for _, _, i in (street[0][5] if street else ()))
                    walk(back if first else front)
                elif node[0] == "haus":
                    order.append(node[1])
                else:
                    walk(node[2])
            walk(city.tree)
            self.assertEqual(sorted(order), sorted(set(order)))
            self.assertEqual(len(order), len(city.solids))

    def test_types_and_errors(self):
        none = {k: 0 for k in (*BUILDINGS, *HARBOUR)}
        self.assertEqual({k for k, _ in City(20, buildings={**none, "turm": 1}, traffic=0, rng=rng(3)).solids} - {"park"}, {"turm"})
        ships = City(30, harbour=0.45, buildings={**none, "schiff": 2}, rng=rng(3)).solids
        self.assertIn("schiff", {k for k, _ in ships})
        self.assertNotIn("welle", {p.kind for p in City(20, harbour=0, rng=rng(1)).view(100, 100)})
        for kw in ({"style": "kreis"}, {"size": 2}, {"harbour": 0.9}, {"buildings": {"burg": 1}}):
            with self.assertRaises(ValueError):
                City(**{"size": 20, **kw})

    def test_traffic_and_closer_look(self):
        city = City(30, traffic=1, rng=rng(2))
        self.assertTrue({"auto", "laterne", "strassenbaum"} <= {k for k, _ in city.solids})
        whole, near = city.view(400, 300), city.view(400, 300, zoom=2.4)
        self.assertIn("auto", {p.kind for p in near})
        self.assertLess(len(near), len(whole))                        # parts outside the picture are left out
        for p in near:
            self.assertTrue(min(x for x, _ in p.points) <= 400 and max(x for x, _ in p.points) >= 0)
        with self.assertRaises(ValueError):
            city.view(100, 100, zoom=0)

    def test_paper_patches_only_cover(self):
        """The clean margin of example 272 must not become a pen of its own."""
        from plotart.sketch.export import to_plotter
        from plotart.sketch.runner import execute
        sk = execute("""size(100, 100)
background("#fbf8f0")
stroke("#112233")
line(0, 50, 100, 50)
no_stroke()
fill("#fbf8f0")
rect(0, 0, 40, 100)
fill("#ff0000")
rect(70, 10, 10, 10)
""")[0]
        self.assertEqual(set(to_plotter(sk, hidden_lines=True).colors.values()), {"#112233", "#ff0000"})

    def test_same_seed_same_city(self):
        a, b, c = (City(20, rng=rng(s)).view(300, 300) for s in (4, 4, 5))
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)

    def test_plan_from_above(self):
        kinds = {p.kind for p in City(20, neon=0, rng=rng(1)).view(300, 300, angle=0, pitch=math.pi / 2)}
        self.assertIn("dach", kinds)
        self.assertNotIn("fenster", kinds)


class CaveTests(unittest.TestCase):
    def test_caves_are_connected(self):
        for seed in range(6):
            grid = worlds.caves(50, 40, rng=rng(seed))
            self.assertEqual((len(grid), len(grid[0])), (40, 50))
            self.assertEqual(len(worlds._regions(grid)), 1)
            self.assertFalse(any(grid[0]) or any(grid[-1]) or any(r[0] or r[-1] for r in grid))

    def test_dungeon(self):
        for seed in range(6):
            d = worlds.dungeon(50, 40, rng=rng(seed))
            self.assertGreater(len(d["rooms"]), 3)
            self.assertEqual(len(worlds._regions(d["grid"])), 1)      # every room can be reached
            self.assertTrue(d["doors"])
        with self.assertRaises(ValueError):
            worlds.dungeon(8, 8)

    def test_outline(self):
        self.assertEqual(len(worlds.cell_outline([[1]], 10)[0]), 5)
        two = worlds.cell_outline([[1, 0], [0, 1]], 1)                # touching corners stay separate squares
        self.assertEqual([len(p) for p in two], [5, 5])
        ring = worlds.cell_outline([[1, 1, 1], [1, 0, 1], [1, 1, 1]], 1)
        self.assertEqual(len(ring), 2)
        grid = worlds.caves(30, 30, rng=rng(1))
        edges = sum(grid[y][x] != grid[y][x + 1] for y in range(30) for x in range(29)) + \
            sum(grid[y][x] != grid[y + 1][x] for y in range(29) for x in range(30))
        length = sum(math.dist(a, b) for p in worlds.cell_outline(grid, 1) for a, b in zip(p, p[1:]))
        self.assertAlmostEqual(length, edges)                         # each wall exactly once


@unittest.skipUnless(NUMPY, "numpy fehlt")
class AutomatonTests(unittest.TestCase):
    def test_life_glider_and_shift(self):
        start = np.zeros((12, 12), int)
        start[1:4, 1:4] = [[0, 1, 0], [0, 0, 1], [1, 1, 1]]
        for wrap in (True, False):
            a = automata.Automaton(12, 12, "B3/S23", cells=start, wrap=wrap).step(4)
            self.assertTrue((a.cells == np.roll(start, (1, 1), (0, 1))).all())

    def test_generations_and_ranges(self):
        a = automata.Automaton(9, 9, "B2/S/C3", cells=np.pad([[1, 1]], ((4, 4), (3, 4)))).step()
        self.assertEqual(sorted(np.unique(a.cells)), [0, 1, 2])       # born, dying
        a = automata.Automaton(20, 20, "R5/B34-45/S34-58", density=0.5, rng=rng(1))
        mask = a.cells == 1
        slow = sum(np.roll(mask.astype(int), (y, x), (0, 1)) for y in range(-5, 6) for x in range(-5, 6) if x or y)
        self.assertTrue((a._count(mask) == slow).all())

    def test_all_rules_run(self):
        for name in automata.automaton_rules():
            a = automata.Automaton(60, 50, name, rng=rng(2)).step(20).paint(10, 10)
            f = a.field()
            self.assertEqual(f.shape, (50, 60))
            self.assertTrue(0 <= f.min() and f.max() <= 1, name)
            self.assertGreater(len(np.unique(a.cells)), 1, name)

    def test_bad_rules(self):
        for bad in ("", "hallo", "S23", "R99/B3", "B3/C900", "B3/Sx", "T/C3"):
            with self.assertRaisesRegex(ValueError, "nicht verstanden", msg=bad):
                automata.Automaton(10, 10, bad)

    def test_sand(self):
        s = automata.FallingSand(40, 30, rng=rng(1)).rect(0, 28, 40, 2, "stein").paint(20, 6, 5, "sand")
        n = s.count("sand")
        s.step(80)
        self.assertEqual(s.count("sand"), n)                          # nothing gets lost
        self.assertEqual(s.cells[:15].max(), 0)
        w = automata.FallingSand(40, 30, rng=rng(1)).rect(0, 28, 40, 2, "stein").paint(20, 6, 5, "wasser").step(150)
        self.assertLessEqual(int((w.cells == 2).any(1).sum()), 4)     # water becomes flat, sand stays a heap
        self.assertGreater(int((s.cells == 1).any(1).sum()), 4)
        b = automata.FallingSand(30, 30, rng=rng(1)).rect(5, 15, 20, 3, "holz").paint(6, 16, 2, "feuer").step(400)
        self.assertLess(b.count("holz"), 30)
        self.assertEqual(b.image().shape, (30, 30, 3))
        with self.assertRaisesRegex(ValueError, "Stoff"):
            b.paint(1, 1, 1, "gold")

    def test_sandpile(self):
        p = automata.sandpile(41, 1500)
        self.assertTrue(p.max() == 3 and p.sum() == 1500)
        self.assertTrue((p == p.T).all() and (p == p[::-1]).all())
        self.assertLess(automata.sandpile(5, 500).sum(), 500)         # falls over the edge

    def test_snowflake_is_symmetric(self):
        f = automata.Snowflake(61, 0.45, 0.0005).step(150)
        pts = {(round(x, 3), round(y, 3)) for x, y, _ in f.crystals(100)}
        self.assertGreater(len(pts), 50)
        turned = {(round(x / 2 - y * math.sqrt(3) / 2, 3) + 0.0, round(x * math.sqrt(3) / 2 + y / 2, 3) + 0.0) for x, y in pts}
        self.assertGreater(len({(round(a, 1), round(b, 1)) for a, b in turned} & {(round(a, 1), round(b, 1)) for a, b in pts}), 0.9 * len(pts))
        self.assertEqual(f.field(80).shape, (80, 80))
        self.assertTrue(automata.Snowflake(21, 0.8, 0.01).step(500).done)

    def test_3d(self):
        v, faces, closed, colors = automata.voxel_mesh(np.ones((2, 1, 1)), 10, ["#000000", "#ffffff"])
        self.assertEqual((len(v), len(faces), len(colors)), (12, 10, 10))     # no wall between the two cubes
        for f in faces:                                               # all faces look outwards
            a, b, c = (np.array(v[i]) for i in f[:3])
            mid = np.mean([v[i] for i in f], 0)
            self.assertGreater(np.dot(np.cross(b - a, c - a), mid * [1, 1, 0.01] + [0, 0, np.sign(mid[2]) * 0.1]), 0)
        for rule in automata.RULES3D:
            a = automata.Automaton3D(33, rule, rng=rng(1)).step(3)
            self.assertGreater(len(a), 0, rule)
            self.assertEqual(len(a.voxels()), len(a))
        with self.assertRaises(ValueError):
            automata.Automaton3D(20, "B3")
        self.assertEqual(automata.voxel_mesh(np.zeros((3, 3, 3)))[0], [])


@unittest.skipUnless(NUMPY, "numpy fehlt")
class WorldTests(unittest.TestCase):
    def test_water_runs_downhill_to_the_edge_or_the_sea(self):
        for kind in ("gebirge", "insel", "schlucht"):
            w = worlds.Terrain(70, 60, kind, rng=rng(3))
            self.assertEqual(w.height.shape, (60, 70))
            self.assertAlmostEqual(w.height.min(), 0, 2)
            parent = np.arange(70 * 60)
            parent[w._order] = w._parent
            end = parent.copy()
            for _ in range(12):
                end = end[end]
            y, x = end // 70, end % 70
            edge = (x == 0) | (y == 0) | (x == 69) | (y == 59)
            self.assertTrue((edge | (w.height.ravel()[end] <= w.sea)).all(), kind)
            self.assertGreater(w.flow.max(), 100)
            self.assertTrue(w.rivers(700, 600, amount=1))
            img = w.image()
            self.assertTrue(img.shape == (60, 70, 3) and 0 <= img.min() and img.max() <= 1)
            self.assertLessEqual(set(np.unique(w.biomes())), set(range(7)))

    def test_errors_and_seed(self):
        a, b = (worlds.Terrain(40, 40, rng=rng(7)).height for _ in range(2))
        self.assertTrue((a == b).all())
        for args in ((40, 40, "mond"), (4, 4), (5000, 5000)):
            with self.assertRaises(ValueError):
                worlds.Terrain(*args)

    def test_planets(self):
        for kind in worlds._PLANETS:
            p = worlds.planet_image(90, kind, seed=5, rings=0.8 if kind == "gas" else 0)
            self.assertEqual(p.shape, (90, 90, 4))
            self.assertTrue(0 <= p.min() and p.max() <= 1)
            self.assertGreater(p[45, 45, 3], 0.99)
            self.assertLess(p[0, 0, 3], 0.05)
        a, b = (worlds.planet_image(60, seed=5, turn=t) for t in (0, 1))
        self.assertLess(np.abs(a - b).max(), 0.02)                    # a full turn is seamless
        with self.assertRaises(ValueError):
            worlds.planet_image(50, "mond")

    def test_without_numpy_and_browser(self):
        with mock.patch.dict(sys.modules, {"numpy": None}):
            for make in (lambda: worlds.Terrain(), lambda: worlds.planet_image(), lambda: automata.Automaton(9, 9),
                         lambda: automata.sandpile(), lambda: automata.FallingSand(9, 9), lambda: automata.Snowflake()):
                with self.assertRaisesRegex(ValueError, "pip install numpy"):
                    make()
        for file in ("tools/build_web.py", "plotart/viewer.py"):
            text = (ROOT / file).read_text(encoding="utf-8")
            for name in ("Terrain", "planet_image", "Automaton", "FallingSand", "Snowflake", "sandpile", "_galaxy/i"):
                self.assertIn(name, text)


@unittest.skipUnless(NUMPY, "numpy fehlt")
class GalaxyTests(unittest.TestCase):
    def shot(self, g, w=160, h=120, **kw):
        return np.frombuffer(g.render(w, h, **kw), np.uint8).reshape(h, w, 4).astype(float)

    @unittest.skipUnless(HAS_GPU, "keine Grafikkarte über WebGPU")
    def test_gpu_and_numpy_draw_the_same(self):
        views = [dict(distance=2.2, tilt=0.4), dict(distance=1.8, tilt=1.5, angle=1), dict(distance=0.4, tilt=1.2, center=(0.3, 0, 0))]
        for k, view in enumerate(views):
            g = Galaxy(40_000, arms=2 + k, bar=0.4 * k, seed=k + 3).camera(**view)
            a = self.shot(g, film=0.5 * k)
            with CPU:
                b = self.shot(g, film=0.5 * k)
            self.assertGreater(b[..., :3].max(), 100)
            self.assertLess(np.abs(a - b).mean(), 1.0)
            self.assertGreater(np.corrcoef(a[..., :3].ravel(), b[..., :3].ravel())[0, 1], 0.98)

    def test_arms_stay_while_stars_turn(self):
        def arms(g):                                                  # contrast of the density along a circle, in the pattern's frame
            p, kind, _ = __import__("plotart.sketch.galaxy", fromlist=["x"])._stars(
                np, np.arange(9000, 60_000, dtype=np.uint32), g._params(100, 100))
            a = np.hypot(p[:, 0], p[:, 1])
            ok = (kind == 2) & (a > 0.4) & (a < 0.5)
            w = np.arctan2(p[ok, 1], p[ok, 0]) - g.time * 1.1
            return abs(np.exp(1j * g.arms * w).mean()), np.angle(np.exp(1j * g.arms * w).mean())
        g = Galaxy(60_000, arms=2, seed=2)
        strength, at = arms(g)
        g.turn(50)
        later, there = arms(g)
        self.assertGreater(min(strength, later), 0.45)
        self.assertLess(abs(math.remainder(at - there, math.tau)), 0.3)

    def test_camera_and_control(self):
        g = Galaxy(30_000, seed=4).camera(2.0, 0.6, 0.3)
        for v in (g.right, g.up, g.forward):
            self.assertAlmostEqual(sum(p * p for p in v), 1)
        self.assertAlmostEqual(sum(a * b for a, b in zip(g.eye, g.forward)), -2.0)            # looks at the middle
        cross = np.cross(g.right, g.up)
        self.assertTrue(np.allclose(cross, -np.array(g.forward)))
        eye = g.eye
        for _ in range(30):
            g.control({}, {"w"}, [], 100, 100)
        self.assertLess(math.dist(g.eye, (0, 0, 0)), math.dist(eye, (0, 0, 0)) - 0.05)
        g.control({"mouse_is_pressed": True, "mouse_x": 60, "pmouse_x": 40, "mouse_y": 50, "pmouse_y": 50}, set(), [], 100, 100)
        self.assertTrue(np.allclose(np.cross(g.right, g.up), -np.array(g.forward), atol=1e-6))
        click = [{"type": "mouse_pressed", "x": 50, "y": 50}]
        for _ in range(2):
            g.control({}, set(), click, 100, 100)
        self.assertIsNotNone(g.target)
        star = g.position(g.target)
        for _ in range(200):
            g.control({}, set(), [], 100, 100)
        self.assertLess(math.dist(g.eye, star), 0.05)
        ahead = (np.array(star) - g.eye) / math.dist(star, g.eye)
        self.assertGreater(float(ahead @ np.array(g.forward)), 0.99)
        g.control({}, set(), [{"type": "key_pressed", "key": "x"}], 100, 100)
        self.assertIsNone(g.target)

    def test_stars_for_the_plotter(self):
        g = Galaxy(50_000, seed=4).camera(1.6, 0.7)
        pts = g.stars(800, 200, 100)
        self.assertEqual(len(pts), 800)
        self.assertTrue(all(0 <= x < 200 and 0 <= y < 100 and 0 <= b <= 1 and k in (0, 1, 2) for x, y, b, k in pts))
        self.assertEqual(pts, g.stars(800, 200, 100))
        self.assertEqual(g.camera(3, 0).look(math.pi).stars(50, 100, 100), [])               # nothing behind the camera
        with self.assertRaises(gpu.GPUError):
            Galaxy(1000, arms=0)

    def test_keys_in_sketches(self):
        code = "size(50, 50)\nanimation(frames=9)\ndef draw():\n    print(key_is_down('w'), key_is_down('Shift'))\n"
        a = Animation(code, endless=True)
        a.set_input({}, [{"type": "key_pressed", "key": "Shift"}, {"type": "key_pressed", "key": "W"}])
        self.assertEqual(a.next_frame().log.strip(), "True True")
        a.set_input({}, [{"type": "key_released", "key": "Shift"}])
        self.assertEqual(a.next_frame().log.strip(), "True False")


@unittest.skipUnless(NUMPY and PILLOW, "numpy oder Pillow fehlt")
class ExampleTests(unittest.TestCase):
    VARIANTS = {271: ("Papier", ("nacht", "tag")), 272: ("Ausschnitt", (1.0, 2.4)),
                273: ("Tageszeit", ("tag", "abend", "nacht")), 274: ("Hafen", (0.0, 0.5)),
                275: ("Landschaft", ("gebirge", "insel", "inseln", "huegel", "schlucht")), 276: ("Landschaft", ("gebirge", "inseln")),
                277: ("Großer Planet", ("erde", "gas")), 278: ("Feinheit", (40, 80)), 279: ("Raumgröße", (3, 9)),
                282: ("Reihen", (1, 3)), 284: ("Stellen", (1, 4))}

    def source(self, n):
        return next(EXAMPLES.glob(f"{n}_*.py")).read_text(encoding="utf-8")

    def test_still_examples(self):
        for n, (name, values) in self.VARIANTS.items():
            for value in values:
                with self.subTest(n=n, value=value):
                    r = run_sketch(self.source(n), {name: value}, seed=3)
                    self.assertIsNone(r["error"], r["error"])
                    self.assertGreater(r["items"], 0)

    def test_animated_examples(self):
        for n, params in ((270, {"Sterne": 50_000}), (280, {}), (280, {"Eigene Regel": "B2/S/C3"}), (281, {}), (283, {"Regel": "koralle"})):
            with self.subTest(n=n, params=params):
                a = Animation(self.source(n), params, seed=2)
                self.assertIsNone(a.error)
                a.set_input({"mouse_x": 100, "mouse_y": 100, "mouse_is_pressed": True})
                for _ in range(3):
                    f = a.next_frame()
                    self.assertIsNone(f.error, f.error)
                    self.assertTrue(f.items)


if __name__ == "__main__":
    unittest.main()
