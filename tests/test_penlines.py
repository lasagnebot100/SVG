"""Line styles for pens, sets of pens and the plotter options that belong to them."""
import json
import math
import random
import unittest

from plotart import bridge
from plotart.core import Drawing
from plotart.machines import MachineError
from plotart.machines.job import build_job, light
from plotart.machines.profiles import profile
from plotart.machines.runner import PlotRunner
from plotart.machines.setup import drawing_from_json, drawing_to_json, sketch_job
from plotart.sketch import execute, list_examples, to_plotter
from plotart.sketch.algorithms.penlines import (bow_hatch, clip_lines, cloth_lines, line_band, loop_path, multi_truchet,
                                                nest_polygon)
from plotart.sketch.fills import fill_paths
from plotart.sketch.pens import PEN_SETS, pen_colors, pen_sets

SQUARE = [(0, 0), (100, 0), (100, 100), (0, 100)]


def near(p, line):
    """Distance from a point to a polyline."""
    best = math.inf
    for a, b in zip(line, line[1:]):
        d = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
        t = 0 if d == 0 else max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / d))
        best = min(best, math.dist(p, (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)))
    return best


def sketch(source):
    sk, _log, err, _ms = execute(source, None, 1)
    assert err is None, err
    return sk


class Lines(unittest.TestCase):
    def test_band_keeps_its_distance(self):
        for way in ([(0, 0), (100, 0), (100, 80)], [(0, 0), (100, 0), (100, 20), (0, 20)], [(0, 0), (60, 0), (100, 50)]):
            band = line_band(way, 20, 5, detail=1)
            self.assertEqual(len(band), 5)
            for a, b in zip(band, band[1:]):
                for p in b:
                    self.assertAlmostEqual(near(p, a), 5, delta=0.05)

    def test_band_with_tight_radius_and_closed(self):
        self.assertEqual(line_band([(0, 0), (50, 0), (50, 50)], 20, 3, radius=0)[1], [(0, 0), (50, 0), (50, 50)])
        ring = line_band(SQUARE, 20, 3, closed=True)
        self.assertTrue(all(p[0] == p[-1] for p in ring))
        self.assertAlmostEqual(min(x for p in ring for x, _y in p), -10)
        with self.assertRaisesRegex(ValueError, "kehrt"):
            line_band([(0, 0), (50, 0), (0, 0)], 10)

    def test_loop_visits_every_field(self):
        for seed in range(8):
            corners = loop_path(6, 4, random.Random(seed))
            fields = []
            for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
                n = abs(bx - ax) + abs(by - ay)
                self.assertTrue(ax == bx or ay == by)
                fields += [(ax + (bx - ax) * k // n, ay + (by - ay) * k // n) for k in range(n)]
            self.assertEqual(sorted(fields), [(x, y) for x in range(6) for y in range(4)])
        with self.assertRaises(ValueError):
            loop_path(3, 4)

    def test_cloth(self):
        a, b = cloth_lines(200, 100, 40, seed=5), cloth_lines(200, 100, 40, seed=5)
        self.assertEqual(a, b)
        self.assertNotEqual(a, cloth_lines(200, 100, 40, seed=5, drift=0.1))
        self.assertTrue(all(-1e-6 <= y <= 100 + 1e-6 and 0 <= x <= 200 for p in a for x, y in p))
        self.assertEqual(len(cloth_lines(200, 100, 40, seed=5, cut=False)), 40)
        flat = cloth_lines(200, 100, 40, depth=0)
        self.assertEqual(len(flat), 40)
        self.assertAlmostEqual(flat[0][0][1], 1.25)

    def test_bow_hatch_is_one_stroke_and_stays_inside(self):
        for join in ("zickzack", "kante"):
            lines = bow_hatch(SQUARE, 5, 0.3, 0.4, join=join)
            self.assertLessEqual(len(lines), 3)
            self.assertTrue(all(-0.6 <= c <= 100.6 for p in lines for q in p for c in q))
        self.assertGreater(len(bow_hatch(SQUARE, 5, 0.3, join="")), 18)
        # the hole stays empty
        hole = [(40, 40), (60, 40), (60, 60), (40, 60)]
        for p in bow_hatch([SQUARE, hole], 5, 0, join="kante"):
            for a, b in zip(p, p[1:]):
                x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                self.assertFalse(40.01 < x < 59.99 and 40.01 < y < 59.99)

    def test_bow_hatch_with_function_and_gradient(self):
        lines = bow_hatch(lambda x, y: math.hypot(x - 50, y - 50) < 40, (2, 8), 0.2, box=(0, 0, 100, 100), join="")
        self.assertTrue(all(math.hypot(x - 50, y - 50) <= 40.01 for p in lines for x, y in p))
        self.assertAlmostEqual(math.hypot(lines[5][0][0] - 50, lines[5][0][1] - 50), 40, delta=0.05)
        with self.assertRaisesRegex(ValueError, "box"):
            bow_hatch(lambda x, y: True)

    def test_truchet_lines_go_on_across_sizes(self):
        lines = multi_truchet(3, 2, 80, 3, 4, 0.5, caps=True, rng=random.Random(4))
        ends = [q for p in lines for q in (p[0], p[-1]) if math.dist(p[0], p[-1]) > 1e-6]
        gap = 80 / 4 / 4
        for x, y in ends:                                    # a line ends only below another disc, never at an edge
            on_edge = min(abs(x / 20 - round(x / 20)), abs(y / 20 - round(y / 20))) < 1e-6
            self.assertFalse(on_edge and (x % gap < 1e-6 or y % gap < 1e-6) and not (0 < x < 240 and 0 < y < 160), (x, y))
        self.assertLess(min(y for p in lines for _x, y in p), -5)                      # the caps
        plain = multi_truchet(3, 2, 80, 3, 4, 0.5, rng=random.Random(4))
        self.assertTrue(all(-1e-6 <= x <= 240 + 1e-6 and -1e-6 <= y <= 160 + 1e-6 for p in plain for x, y in p))
        with self.assertRaises(ValueError):
            multi_truchet(2, 2, lines=3)

    def test_nested_polygon(self):
        rings = nest_polygon(SQUARE, 10, 5)
        self.assertEqual(len(rings), 5)
        self.assertEqual(sorted(set(rings[0])), [(5, 5), (5, 95), (95, 5), (95, 95)])
        self.assertEqual(rings, nest_polygon(SQUARE, 10, 5, spiral=False))
        self.assertEqual(len(nest_polygon(SQUARE[::-1], 10, 5, spiral=True)), 1)
        with self.assertRaisesRegex(ValueError, "einspringende"):
            nest_polygon([(0, 0), (10, 0), (5, 3), (10, 10), (0, 10)], 1)

    def test_clip(self):
        line = [[(-50, 50), (150, 50)]]
        self.assertEqual(clip_lines(line, SQUARE), [[(0, 50), (100, 50)]])
        self.assertEqual(clip_lines(line, SQUARE, "aussen"), [[(-50, 50), (0, 50)], [(100, 50), (150, 50)]])

    def test_hatching_around_a_hole_needs_few_strokes(self):
        hole = [(30, 30), (70, 30), (70, 70), (30, 70)]
        strokes = fill_paths([SQUARE, hole], "schraffur", 2, 0)
        self.assertLessEqual(len(strokes), 4)
        self.assertAlmostEqual(sum(math.dist(a, b) for p in strokes for a, b in zip(p, p[1:]) if abs(a[1] - b[1]) < 1e-9),
                               (100 * 100 - 40 * 40) / 2, delta=1)

    def test_examples(self):
        names = [e for e in list_examples() if e["name"][:4] in {f"{n}_" for n in range(250, 261)}]
        self.assertEqual(len(names), 11)
        for e in names:
            sk, _log, err, _ms = execute(e["source"], None, 3)
            self.assertIsNone(err, e["name"])
            d = to_plotter(sk, optimize=False)
            self.assertGreater(d.stats()["paths"], 3, e["name"])
            self.assertLessEqual(len(d.layers), 6)


class Pens(unittest.TestCase):
    def test_sets(self):
        self.assertEqual(pen_sets(), list(PEN_SETS))
        self.assertEqual(len(pen_colors("stabilo-88", 3)), 3)
        with self.assertRaisesRegex(ValueError, "stabilo-88"):
            pen_colors("füller")
        for p in PEN_SETS.values():
            json.dumps(p.to_json())
            self.assertTrue(0.05 < p.width < 3 and all(len(c) == 7 for _n, c in p.colors))

    SOURCE = 'size(100, 100, "mm")\nbackground("#eeeeee")\nstroke("#101010")\nline(10, 10, 90, 10)\nstroke("#ffee00")\nline(10, 50, 90, 50)\nline(10, 60, 90, 60)'

    def job(self, **options):
        return sketch_job(sketch(self.SOURCE), {"device": "axidraw-a4", **options})

    def test_width_and_colours_of_a_set(self):
        job = self.job(pens={"pen_set": "micron-01", "set_colors": True})
        self.assertEqual(job.pen_width, 0.25)
        self.assertTrue({la.color for la in job.layers} <= set(pen_colors("micron-01")))
        self.assertEqual(self.job(pens={"pen_set": "micron-01", "pen_width": 0.3}).pen_width, 0.3)
        self.assertEqual(self.job(pens={"pen_set": "stabilo-88"}).layers[1].color, "#ffee00")

    def test_light_pen_first_keeps_its_number(self):
        self.assertGreater(light("#ffee00"), light("#101010"))
        job = self.job(light_first=True)
        self.assertEqual([(la.name, la.number) for la in job.layers], [("Stift 2", 2), ("Stift 1", 1)])
        self.assertEqual([la.number for la in self.job().layers], [1, 2])

    def test_marks_repeat_first_line(self):
        plain, marked = self.job(), self.job(marks=True)
        self.assertEqual([len(la.paths) - len(p.paths) for la, p in zip(marked.layers, plain.layers)], [8, 8])
        self.assertEqual(marked.layers[0].paths[:8], marked.layers[1].paths[:8])
        self.assertEqual(self.job(marks=True, only=[2]).layers[0].paths[:8], marked.layers[1].paths[:8])
        self.assertAlmostEqual(self.job(repeat=3).layers[0].draw_mm, 3 * plain.layers[0].draw_mm)
        later = self.job(only=[2], first_line=2).layers[0]
        self.assertEqual((later.paths, later.first), (plain.layers[1].paths[1:], 1))
        for wrong in ({"first_line": 9}, {"first_line": 0}, {"repeat": 0}, {"repeat": 1.5}, {"repeat": True}):
            with self.assertRaises(MachineError):
                self.job(**wrong)

    def test_rings_go_round_again(self):
        d = Drawing(100, 100, margin=0)
        d.add([(10, 10), (50, 10), (50, 50), (10, 10)], 1)
        path = build_job(d, profile("axidraw-a4"), repeat=2).layers[0].paths[0]
        self.assertEqual(path, [(10, 10), (50, 10), (50, 50), (10, 10), (50, 10), (50, 50), (10, 10)])

    def test_too_much_ink(self):
        self.assertEqual(self.job().warnings, [])
        d = Drawing(100, 100, margin=0, pen_width=0.5)
        for _ in range(8):
            for k in range(20):
                d.add([(20, 20 + k / 2), (40, 20 + k / 2)], 1)
        self.assertIn("Viel Tinte", build_job(d, profile("axidraw-a4")).warnings[0])

    def test_paper_travels_to_the_server(self):
        d = to_plotter(sketch(self.SOURCE))
        self.assertEqual(drawing_from_json(json.loads(json.dumps(drawing_to_json(d)))).meta["paper"], "#eeeeee")
        self.assertEqual(self.job().summary()["paper"], "#eeeeee")

    def test_runner_tells_where_to_go_on(self):
        job = self.job(only=[2])
        run = PlotRunner(job, "simulation")
        self.assertEqual(run.status()["line"], 1)
        run.start("start")
        run.wait(20)
        self.assertEqual((run.state, run.stroke, run.status()["pen"]), ("fertig", 2, 2))

    def test_bridge(self):
        self.assertIn("stabilo-88", [p["key"] for p in bridge.dispatch("plot_options", {})["pen_sets"]])
        out = bridge.dispatch("sketch_plot", {"source": self.SOURCE, "options": {"light_first": True, "marks": True, "pens": {"pen_set": "nein"}}})
        self.assertIn("Unbekanntes Stift-Set", str(out))

    def test_number_means_exactly_this_example(self):
        from plotart.cli import _load_sketch_source
        for number, start in (("25", "25_"), ("1", "01_"), ("250", "250_")):
            self.assertTrue(_load_sketch_source(number)[1].startswith(start))


if __name__ == "__main__":
    unittest.main()
