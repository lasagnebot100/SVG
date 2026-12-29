"""Plotter, laser, cutting plotter, 3D printer – everything on simulated boards, nothing on real hardware."""
import json
import math
import struct
import tempfile
import threading
import time
import unittest
from importlib.util import find_spec
from pathlib import Path
from xml.etree import ElementTree

from plotart import bridge
from plotart.core import Drawing
from plotart.machines import MachineError, prepare
from plotart.machines.drivers import DRIVERS
from plotart.machines.gcode import to_gcode
from plotart.machines.job import build_job
from plotart.machines.motion import Plan
from plotart.machines.player import player_html
from plotart.machines.profiles import MACHINES, profile
from plotart.machines.runner import PlotRunner
from plotart.machines.setup import (drawing_for, drawing_from_json, drawing_to_json, job_for, read_machine_file,
                                    sketch_job)
from plotart.machines.testsheet import SHEETS
from plotart.machines.virtual import VirtualGrbl, virtual_link
from plotart.sketch import execute, to_plotter
from plotart.sketch.fills import STYLES, fill_paths
from plotart.sketch.laser import cutter_svg, laser_svg, plan_laser
from plotart.sketch.stl import STLError, mesh_stl, open_edges, relief_stl, triangulate
from plotart.sketch.strokefont import fonts, stroke_paths, text_width

HAS_SHAPELY, HAS_PILLOW = find_spec("shapely") is not None, find_spec("PIL") is not None
SQUARE = [(20, 20), (70, 20), (70, 70), (20, 70), (20, 20)]


def drawing(layers=2) -> Drawing:
    d = Drawing(150, 100, margin=0)
    d.add(SQUARE, 1)
    if layers > 1:
        d.add([(100 + 20 * math.cos(a / 40 * math.tau), 50 + 20 * math.sin(a / 40 * math.tau)) for a in range(41)], 2)
    return d


def device(key):
    return profile(key, laser_power=50) if key == "grbl-laser" else profile(key)


def sketch(source):
    sk, _log, err, _ms = execute(source, None, 1)
    assert err is None, err
    return sk


class Rig:
    """A job on a simulated board that acts at a chosen point of the work."""

    def __init__(self, key="axidraw-a4", layers=1, link=None, **kw):
        self.job = build_job(drawing(layers), device(key))
        self.link = link or virtual_link(self.job.machine)
        self.run = PlotRunner(self.job, driver=DRIVERS[self.job.machine.protocol](self.link, self.job), **kw)

    def at(self, part, action):
        original, self.fired = self.run._progress, False

        def progress(mm, x, y):
            original(mm, x, y)
            if not self.fired and self.run.done / self.run.work >= part:
                self.fired = True
                action()
        self.run._progress = progress

    def start(self):
        self.run.start(self.run.confirm_word)
        return self

    def until(self, state):
        end = time.monotonic() + 20
        while self.run.state != state:
            if time.monotonic() > end or self.run.state in ("fertig", "gestoppt", "fehler"):
                raise AssertionError(f"{self.run.state}: {self.run.message}")
            time.sleep(0.002)

    def end(self):
        if not self.run.wait(30):
            raise AssertionError("läuft noch")
        return self.run.state


class StartAndStop(unittest.TestCase):
    def test_nothing_moves_without_confirmation(self):
        for key, word in (("axidraw-a4", "start"), ("grbl-laser", "laser")):
            rig = Rig(key)
            self.assertEqual(rig.run.confirm_word, word)
            for wrong in ("", "ja", None, "START", "start" if word == "laser" else "laser"):
                with self.assertRaises(MachineError):
                    rig.run.start(wrong)
            self.assertEqual((rig.run.state, rig.link.log), ("bereit", []))

    def test_every_machine_draws_everything(self):
        for key in MACHINES:
            with self.subTest(key):
                rig = Rig(key, 2)
                rig.start()
                if len(rig.job.layers) > 1 and rig.job.machine.tool == "stift":
                    rig.until("stiftwechsel")
                    self.assertIn("Stift 2", rig.run.message)
                    self.assertFalse(rig.link.queue)                          # stands still while the pen is changed
                    rig.run.resume()
                self.assertEqual(rig.end(), "fertig", rig.run.message)
                self.assertAlmostEqual(rig.link.drawn(), sum(la.draw_mm for la in rig.job.layers), delta=0.5)
                self.assertLess(math.dist(rig.link.head, (0, 0)), 0.05)
                self.assertEqual(rig.run.status()["progress"], 1.0)

    def test_starts_only_once(self):
        rig = Rig().start()
        rig.end()
        with self.assertRaises(MachineError):
            rig.run.start("start")

    def test_stop_before_the_start(self):
        rig = Rig()
        rig.run.stop()
        with self.assertRaises(MachineError):
            rig.run.start("start")
        self.assertEqual(rig.link.log, [])

    def test_stop_in_the_middle(self):
        for key in ("axidraw-a4", "idraw-a4", "grbl-stift", "grbl-servo", "grbl-laser"):
            with self.subTest(key):
                rig = Rig(key)
                rig.at(0.5, rig.run.stop)
                rig.start()
                self.assertEqual(rig.end(), "gestoppt")
                self.assertLess(rig.link.drawn(), 160)                        # of 200 mm
                before = len(rig.link.trace)
                rig.link.closed = False
                rig.link.sleep(20)                                            # nothing is left in the board
                self.assertEqual(len(rig.link.trace), before)
                if key == "grbl-laser":
                    self.assertEqual(rig.link.spindle, "M5")
                    self.assertFalse(rig.link.beam())
                    self.assertFalse(rig.run.go_home())
                elif key == "axidraw-a4":
                    self.assertTrue(rig.link.pen_up)
                else:
                    self.assertEqual(rig.link.z if "servo" not in key else rig.link.spindle,
                                     rig.job.machine.pen_up if "servo" not in key else "M5")

    def test_home_after_a_stop(self):
        for key in ("axidraw-a4", "grbl-stift", "idraw-a4"):
            with self.subTest(key):
                rig = Rig(key)
                rig.at(0.5, rig.run.stop)
                rig.start().end()
                self.assertGreater(math.dist(rig.link.head, (0, 0)), 20)
                drawn = rig.link.drawn()
                self.assertTrue(rig.run.go_home())
                self.assertLess(math.dist(rig.link.head, (0, 0)), 0.1)
                self.assertAlmostEqual(rig.link.drawn(), drawn, places=6)     # with the pen up
                self.assertEqual(rig.run.state, "gestoppt")

    def test_stop_on_the_way_home(self):
        rig = Rig("axidraw-a4")
        rig.at(0.5, rig.run.stop)
        rig.start().end()
        rig.run.driver.on_progress = lambda *_: rig.run.stop()
        self.assertFalse(rig.run.go_home())
        self.assertGreater(math.dist(rig.link.head, (0, 0)), 20)
        self.assertEqual(rig.run.state, "gestoppt")

    def test_pause_and_resume(self):
        for key in ("axidraw-a4", "grbl-servo", "grbl-laser"):
            with self.subTest(key):
                rig = Rig(key)
                rig.at(0.5, rig.run.pause)
                rig.start().until("pausiert")
                if key == "axidraw-a4":
                    self.assertTrue(rig.link.pen_up)
                if key == "grbl-laser":
                    self.assertFalse(rig.link.beam())
                rig.run.resume()
                self.assertEqual(rig.end(), "fertig", rig.run.message)
                self.assertAlmostEqual(rig.link.drawn(), 200, delta=0.5)      # nothing missing, nothing twice

    def test_stop_during_pause_and_pen_change(self):
        for key in ("axidraw-a4", "grbl-laser"):
            rig = Rig(key)
            rig.at(0.3, rig.run.pause)
            rig.start().until("pausiert")
            rig.run.stop()
            self.assertEqual(rig.end(), "gestoppt")
        rig = Rig("grbl-stift", 2).start()
        rig.until("stiftwechsel")
        rig.run.stop()
        self.assertEqual(rig.end(), "gestoppt")
        self.assertAlmostEqual(rig.link.drawn(), 200, delta=0.5)

    def test_frame_keeps_the_tool_off(self):
        for key in ("axidraw-a4", "grbl-laser"):
            rig = Rig(key, mode="rahmen")
            self.assertEqual(rig.run.confirm_word, "start")
            self.assertEqual(rig.start().end(), "fertig", rig.run.message)
            self.assertEqual(rig.link.drawn(), 0)
            self.assertAlmostEqual(max(t[2] for t in rig.link.trace), 70, delta=0.05)


class WhenThingsGoWrong(unittest.TestCase):
    def test_cable_pulled(self):
        rig = Rig("grbl-servo")
        rig.at(0.5, lambda: setattr(rig.link, "broken", True))
        self.assertEqual(rig.start().end(), "fehler")
        self.assertIn("Verbindung zum Gerät verloren", rig.run.message)
        self.assertIn("am Schalter ausschalten", rig.run.message)

    def test_stop_does_not_arrive(self):
        rig = Rig("axidraw-a4")

        def pull_and_stop():
            rig.link.broken = True
            rig.run.stop()
        rig.at(0.5, pull_and_stop)
        rig.start().end()
        self.assertIn("sofort am Schalter ausschalten", rig.run.message)
        self.assertFalse(rig.run.go_home())

    def test_wrong_board(self):
        m = profile("grbl-stift")
        rig = Rig("grbl-stift", link=VirtualGrbl(m, answer="[VER:0.9j:]"))
        self.assertEqual(rig.start().end(), "fehler")
        self.assertIn("kein GRBL 1.1", rig.run.message)
        self.assertEqual(rig.link.trace, [])

    def test_laser_needs_laser_mode(self):
        rig = Rig("grbl-laser", link=VirtualGrbl(device("grbl-laser"), laser_mode=False))
        self.assertEqual(rig.start().end(), "fehler")
        self.assertIn("$32", rig.run.message)
        self.assertFalse([c for c in rig.link.log if c.startswith(("M3", "M4", "G0", "G1"))])

    def test_outside_the_work_area(self):
        for kw in ({"offset": (200, 0)}, {"offset": (-30, 0)}, {"offset": (0, 180)}):
            with self.assertRaisesRegex(MachineError, "passt nicht"):
                build_job(drawing(), profile("axidraw-a4"), **kw)
        with self.assertRaisesRegex(MachineError, "ungültige Koordinaten"):
            d = Drawing(100, 100, margin=0)
            d.add([(0, 0), (float("nan"), 3)])
            build_job(d, profile("axidraw-a4"))
        with self.assertRaisesRegex(MachineError, "keine Linien"):
            build_job(Drawing(100, 100, margin=0), profile("axidraw-a4"))

    def test_impossible_settings(self):
        for key, kw in (("axidraw-a4", {"pen_up": 30, "pen_down": 30}), ("axidraw-a4", {"draw_speed": float("nan")}),
                        ("grbl-laser", {"laser_power": 120}), ("grbl-stift", {"origin": "mitte"}), ("hobel", {}),
                        ("axidraw-a4", {"farbe": 1})):
            with self.assertRaises(MachineError):
                profile(key, **kw)
        with self.assertRaisesRegex(MachineError, "Laserleistung fehlt"):
            build_job(drawing(), profile("grbl-laser"))
        with self.assertRaisesRegex(MachineError, "Zu schnell"):
            build_job(drawing(), profile("axidraw-a4", travel_speed=300))


class Jobs(unittest.TestCase):
    def test_plan(self):
        p = Plan([(0, 0), (100, 0)], 50, 500)
        self.assertAlmostEqual(p.seconds, 100 / 50 + 50 / 500, places=3)      # trapezoid
        self.assertAlmostEqual(p.at(p.seconds)[0], 100, places=6)

    def test_estimate_matches_the_simulated_board(self):
        rig = Rig("axidraw-a4")
        rig.start().end()
        self.assertAlmostEqual(rig.link.time, rig.job.seconds, delta=0.12 * rig.job.seconds)

    def test_portrait_is_turned(self):
        d = Drawing(210, 297, margin=0)
        d.add([(0, 0), (210, 0), (210, 297)])
        job = build_job(d, profile("axidraw-a3"))
        self.assertFalse(job.rotated)
        d2 = Drawing(210, 290, margin=0)
        d2.add([(5, 5), (205, 5), (205, 285)])
        job = build_job(d2, profile("axidraw-a4"))
        self.assertTrue(job.rotated)
        self.assertEqual((job.width, job.height), (290, 210))
        self.assertEqual(job.layers[0].paths[0][0], (285, 5))

    def test_only_some_pens(self):
        self.assertEqual([la.name for la in build_job(drawing(), profile("axidraw-a4"), only=[2]).layers], ["Stift 2"])
        with self.assertRaises(MachineError):
            build_job(drawing(), profile("axidraw-a4"), only=[3])

    def test_gcode(self):
        pen = to_gcode(build_job(drawing(), profile("grbl-stift"), title="Grüße (1)"))
        self.assertTrue(pen.isascii())
        self.assertEqual(pen.splitlines().count("M0"), 1)
        self.assertEqual(pen.count("G0 Z0\n"), 2)
        laser = to_gcode(build_job(drawing(1), device("grbl-laser"))).splitlines()
        self.assertIn("M4 S500", laser)
        self.assertNotIn("M3", " ".join(laser))                               # M3 would burn at standstill
        self.assertGreater(len(laser) - laser[::-1].index("M5"), laser.index("M4 S500"))
        self.assertEqual(laser[-1], "M2")

    def test_timeline_and_player(self):
        job = build_job(drawing(), profile("axidraw-a4"), title="</script><b>")
        film = job.timeline()
        self.assertAlmostEqual(film["moves"][-1]["t"] + film["moves"][-1]["d"], job.seconds, delta=0.3)
        page = player_html(job)
        self.assertEqual(page.count("</script>"), 1)
        self.assertNotIn("__FILM__", page)

    def test_own_machine(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "meiner.json"
            f.write_text(json.dumps({"basis": "grbl-servo", "title": "Meiner", "width": 500}), encoding="utf-8-sig")
            self.assertEqual(read_machine_file(f), ("grbl-servo", {"title": "Meiner", "width": 500}))
            job = sketch_job(sketch("size(100, 100, 'mm')\ncircle(50, 50, 20)"), {"device": str(f)})
            self.assertEqual((job.machine.title, job.machine.width), ("Meiner", 500))
            with self.assertRaises(MachineError):                             # requests must not read files
                sketch_job(sketch("circle(50, 50, 20)"), {"device": str(f)}, files=False)
            f.write_text("{", encoding="utf-8")
            with self.assertRaisesRegex(MachineError, "JSON"):
                read_machine_file(f)

    def test_drawing_as_json(self):
        d = drawing()
        e = drawing_from_json(json.loads(json.dumps(drawing_to_json(d))))
        self.assertEqual([len(p) for ps in e.layers.values() for p in ps], [5, 41])
        self.assertEqual((e.width, e.colors), (d.width, d.colors))


class PenArt(unittest.TestCase):
    def test_fills_stay_inside_and_spare_holes(self):
        rings = [[(0, 0), (40, 0), (40, 40), (0, 40)], [(10, 10), (30, 10), (30, 30), (10, 30)]]
        for style in STYLES:
            if style == "konturen" and not HAS_SHAPELY:
                continue
            with self.subTest(style):
                paths = fill_paths(rings, style, 2, 30, 0.2)
                self.assertGreater(len(paths), 0)
                for x, y in (((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for p in paths for a, b in zip(p, p[1:])):
                    self.assertTrue(-0.1 <= x <= 40.1 and -0.1 <= y <= 40.1)
                    self.assertFalse(10.1 < x < 29.9 and 10.1 < y < 29.9, (x, y))
        self.assertEqual(fill_paths(rings, "punkte", 2, seed=4), fill_paths(rings, "punkte", 2, seed=4))
        with self.assertRaises(ValueError):
            fill_paths(rings, "wolle", 2)
        with self.assertRaises(ValueError):
            fill_paths(rings, "schraffur", 0)

    def test_plotter_fills_by_brightness(self):
        sk = sketch("size(200, 100, 'mm')\nno_stroke()\nfill(0)\nrect(0, 0, 50, 50)\nfill(190)\nrect(60, 0, 50, 50)\n"
                    "fill(255)\nrect(120, 0, 50, 50)")
        plain, filled = to_plotter(sk), to_plotter(sk, fill="schraffur")

        def length(d, n):
            return sum(math.dist(a, b) for p in d.layers[n] for a, b in zip(p, p[1:]))
        self.assertAlmostEqual(length(plain, 1), 200, delta=1)
        self.assertGreater(length(filled, 1), 2 * length(filled, 2))
        self.assertAlmostEqual(length(filled, 3), 200, delta=1)               # white: only the outline
        some = to_plotter(sk, fills={"#000000": {"style": "kreuz", "spacing": 5}})
        self.assertGreater(length(some, 1), 1000)
        self.assertAlmostEqual(length(some, 2), 200, delta=1)

    def test_few_pens(self):
        sk = sketch("size(100, 100, 'mm')\nno_fill()\nfor i, c in enumerate(['#ff0000', '#f01010', '#0000ff', '#1010e0']):\n"
                    "    stroke(c)\n    circle(50, 50, 10 + 10 * i)")
        self.assertEqual(len(to_plotter(sk).layers), 4)
        d = to_plotter(sk, pens=2)
        self.assertEqual(list(d.colors.values()), ["#f01010", "#1010e0"])
        self.assertEqual(sum(len(p) for p in d.layers.values()), 4)
        self.assertEqual(list(to_plotter(sk, pens=["red", "lime", "blue"]).colors.values()), ["#ff0000", "#0000ff"])

    def test_single_line_fonts(self):
        for font in fonts():
            for ch in "AXaxäöüÄÖÜß€éñ„“–5?Ωπ":
                self.assertTrue(stroke_paths(ch, 0, 0, 10, font), (font, ch))
        self.assertLess(len(stroke_paths("a", 0, 0, 10)), len(stroke_paths("ä", 0, 0, 10)))
        w = text_width("Jänner", 10)
        xs = [x for p in stroke_paths("Jänner", 100, 0, 10, align="right") for x, _ in p]
        self.assertTrue(100 - w - 1e-6 <= min(xs) and max(xs) <= 100 + 1e-6)
        with self.assertRaises(ValueError):
            stroke_paths("a", 0, 0, 10, "comic")

    def test_in_a_sketch(self):
        sk = sketch("size(100, 100, 'mm')\nstroke_text('Hallo', 10, 50, 12, 'serif')\n"
                    "fill_lines(circle_shape(50, 50, 40), 'spirale', 2)\nprint(stroke_fonts()[0])")
        self.assertEqual(len(sk.items), 2)
        text = sketch("size(100, 100, 'mm')\nno_stroke()\nfill(0)\ntext('Hallo', 10, 50)")
        self.assertEqual(to_plotter(text).layers, {})
        self.assertGreater(len(to_plotter(text, text_font="sans").layers[1]), 4)


class LaserAndCutter(unittest.TestCase):
    SOURCE = """size(100, 80, "mm")
no_fill()
stroke("#ff0000")
rect(5, 5, 90, 70)
rect(20, 20, 10, 10)
rect(30, 20, 10, 10)
stroke("#0000ff")
line(5, 70, 95, 70)
no_stroke()
fill(0)
circle(70, 40, 20)
"""

    def test_operations_and_order(self):
        plan = plan_laser(sketch(self.SOURCE))
        st = plan.stats()
        self.assertEqual((st["areas"], st["marks"]), (1, 1))
        self.assertAlmostEqual(st["cut_mm"], 320 + 70, delta=0.1)             # the shared edge only once
        outer = max(plan.cuts, key=lambda p: max(x for x, _ in p))
        self.assertIs(plan.cuts[-1], outer)                                   # the part falls out last
        root = ElementTree.fromstring(laser_svg(plan))
        self.assertEqual(root.get("width"), "100mm")
        self.assertEqual([g.get("id") for g in root.iter("{http://www.w3.org/2000/svg}g")],
                         ["gravieren", "ritzen", "schneiden"])

    @unittest.skipUnless(HAS_SHAPELY, "shapely fehlt")
    def test_kerf(self):
        sk = sketch("size(100, 100, 'mm')\nno_fill()\nstroke('#ff0000')\nrect(10, 10, 80, 80)\nrect(40, 40, 20, 20)")
        hole, part = plan_laser(sk, kerf=0.2).cuts
        self.assertAlmostEqual(max(x for x, _ in part) - min(x for x, _ in part), 80.2, places=3)
        self.assertAlmostEqual(max(x for x, _ in hole) - min(x for x, _ in hole), 19.8, places=3)

    def test_laser_job(self):
        options = {"device": "grbl-laser", "laser": {"schneiden": {"power": 90, "speed": 5, "passes": 2},
                   "ritzen": {"power": 10}, "gravieren": {"power": 20, "speed": 60}, "line_distance": 1}}
        job = sketch_job(sketch(self.SOURCE), options)
        s = job.summary()
        self.assertEqual([(la["name"], la["power"], la["passes"]) for la in s["layers"]],
                         [("gravieren", 20, 1), ("ritzen", 10, 1), ("schneiden", 90, 2)])
        self.assertTrue(any("unbeaufsichtigt" in w for w in s["warnings"]))
        del options["laser"]["schneiden"]
        with self.assertRaisesRegex(MachineError, "schneiden: Die Laserleistung fehlt"):
            sketch_job(sketch(self.SOURCE), options)

    @unittest.skipUnless(HAS_SHAPELY, "shapely fehlt")
    def test_cutter_welds(self):
        sk = sketch("size(100, 100, 'mm')\nno_stroke()\nfill('red')\nrect(10, 10, 30, 30)\nrect(20, 20, 30, 30)\nfill('blue')\n"
                    "circle(80, 80, 10)")
        svg, st = cutter_svg(sk, mirror=True)
        ElementTree.fromstring(svg)
        self.assertEqual((st["colors"], st["paths"]), (["#ff0000", "#0000ff"], 2))
        self.assertIn("scale(-1 1)", svg)
        self.assertEqual(cutter_svg(sk, weld=False)[1]["paths"], 3)


class Printing3D(unittest.TestCase):
    @staticmethod
    def triangles(data):
        n = struct.unpack_from("<I", data, 80)[0]
        assert len(data) == 84 + 50 * n
        rows = [struct.unpack_from("<12f", data, 84 + 50 * i) for i in range(n)]
        return [(r[3:6], r[6:9], r[9:12]) for r in rows]

    @staticmethod
    def volume(tris):
        return sum(a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
                   + a[2] * (b[0] * c[1] - b[1] * c[0]) for a, b, c in tris) / 6

    def test_shapes(self):
        for shape, size in (("box(100)", [50, 50, 50]), ("cylinder(40, 100)", [40, 40, 50]), ("sphere(80)", [50, 50, 50]),
                            ("torus(60, 20)", None)):
            with self.subTest(shape):
                data, info = mesh_stl(sketch(f"size(200, 200)\ntranslate(100, 100)\n{shape}"), 50)
                tris = self.triangles(data)
                self.assertEqual(open_edges(tris), 0)
                self.assertGreater(self.volume(tris), 0)                      # faces look outwards
                self.assertAlmostEqual(min(p[2] for t in tris for p in t), 0, places=4)
                if size:
                    self.assertEqual(info["size"], size)
                if shape == "box(100)":
                    self.assertAlmostEqual(self.volume(tris), 125000, delta=1)

    def test_open_mesh_and_flat_sketch(self):
        _, info = mesh_stl(sketch("size(200, 200)\nplane(100)"))
        self.assertTrue(info["warnings"])
        with self.assertRaisesRegex(STLError, "keine 3D-Formen"):
            mesh_stl(sketch("circle(50, 50, 20)"))

    def test_hollow_polygon(self):
        arrow = [(0, 0, 0), (4, 0, 0), (4, 4, 0), (2, 1, 0), (0, 4, 0)]
        for pts in (arrow, arrow[::-1], [(z, x, y) for x, y, z in arrow]):
            tris = triangulate(pts)
            area = sum(math.dist((0, 0, 0), [(b[(k + 1) % 3] - a[(k + 1) % 3]) * (c[(k + 2) % 3] - a[(k + 2) % 3])
                                             - (b[(k + 2) % 3] - a[(k + 2) % 3]) * (c[(k + 1) % 3] - a[(k + 1) % 3])
                                             for k in range(3)]) / 2
                       for a, b, c in ([pts[i] for i in t] for t in tris))
            self.assertAlmostEqual(area, 10)

    @unittest.skipUnless(HAS_PILLOW, "Pillow fehlt")
    def test_relief(self):
        sk = sketch("size(200, 100)\nbackground(0)\nno_stroke()\nfill(255)\nrect(0, 0, 100, 100)")
        for invert, left, right in ((False, 4, 1), (True, 1, 4)):
            data, info = relief_stl(sk, 100, 3, 1, invert, detail=40)
            tris = self.triangles(data)
            self.assertEqual(open_edges(tris), 0)
            self.assertGreater(self.volume(tris), 0)
            self.assertEqual(info["size"], [100, 50, 4])
            top = {(round(p[0]), p[2]) for t in tris for p in t if p[2] > 0}
            self.assertIn((0, left), top)
            self.assertIn((100, right), top)
        with self.assertRaises(STLError):
            relief_stl(sk, 1)


class BridgeAndServer(unittest.TestCase):
    SOURCE = "size(100, 100, 'mm')\nno_fill()\ncircle(50, 50, 40)"

    def test_bridge(self):
        o = bridge.dispatch("plot_options", {})
        self.assertEqual(len(o["machines"]), len(MACHINES))
        for fmt in ("timeline", "html", "gcode", "drawing"):
            out = bridge.dispatch("sketch_plot", {"source": self.SOURCE, "format": fmt, "options": {"device": "grbl-servo"}})
            self.assertIn(fmt, out)
        self.assertIn("error", bridge.dispatch("sketch_plot", {"source": self.SOURCE, "options": {"device": "x"}}))
        self.assertIn("sketch_error", bridge.dispatch("sketch_plot", {"source": "circle("}))
        self.assertIn("<svg", bridge.dispatch("sketch_laser", {"source": self.SOURCE, "options": {"cut_all": True}})["svg"])
        self.assertIn("<svg", bridge.dispatch("sketch_laser", {"source": self.SOURCE, "cutter": True})["svg"])
        self.assertIn("stl_base64", bridge.dispatch("sketch_stl", {"source": "size(100, 100)\nbox(20)"}))
        for cmd in ("sketch_plot", "sketch_laser", "sketch_stl"):
            self.assertIn(cmd, bridge.USER_CODE_COMMANDS)

    def test_server(self):
        import urllib.error
        import urllib.request
        from http.server import ThreadingHTTPServer
        from plotart.sketch.worker import SketchWorker
        from plotart.sketchfiles import SketchFolder
        from plotart.web import Handler
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        Handler.worker, Handler.sketches, Handler.token, Handler.plot = SketchWorker(timeout=30), SketchFolder(tmp.name), None, None
        srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(Handler.worker.close)
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

        def call(cmd, **req):
            r = urllib.request.Request(f"http://127.0.0.1:{srv.server_port}/api/{cmd}", json.dumps(req).encode())
            try:
                with urllib.request.urlopen(r, timeout=60) as f:
                    return json.loads(f.read())
            except urllib.error.HTTPError as exc:
                return json.loads(exc.read())
        self.assertEqual(call("plot_status")["state"], "leer")
        job = call("plot_prepare", source=self.SOURCE, port="simulation", options={"device": "axidraw-a4"})
        self.assertEqual((job["state"], job["confirm"]), ("bereit", "start"))
        self.assertIn("Nicht gestartet", call("plot_start", id=job["id"])["error"])
        self.assertIn("Unbekannter Auftrag", call("plot_start", id="x", confirm="start")["error"])
        self.assertEqual(call("plot_status")["state"], "bereit")
        call("plot_start", id=job["id"], confirm="start")
        Handler.plot.wait(20)
        self.assertEqual(call("plot_status")["state"], "fertig")
        job = call("plot_prepare", source=self.SOURCE, port="simulation", options={"device": "axidraw-a4"})
        self.assertEqual(call("plot_stop")["state"], "gestoppt")              # without an id, at any time
        self.assertIn("schon gestartet", call("plot_start", id=job["id"], confirm="start")["error"])
        self.assertIn("error", call("plot_prepare", source=self.SOURCE, options={"device": "/etc/passwd"}))
        Handler.plot = None


class Sheet(unittest.TestCase):
    """The area „Plotter“: paper, margins, pens in passes, tidy lines, checks, test sheets."""
    WORK = ('size(400, 300)\nbackground("#ffffff")\nno_fill()\nstroke("#d2412f")\ncircle(200, 150, 200)\n'
            'stroke("#1a1a1a")\nfor x in (100, 300, 200):\n    line(x, 50, x, 250)\nline(100, 50, 100, 250)')

    def plot(self, fmt="summary", code=None, **options):
        r = bridge.dispatch("sketch_plot", {"source": code or self.WORK, "seed": 1, "format": fmt, "options": options})
        self.assertNotIn("sketch_error", r)
        return r

    def drawing(self, code=None, tool="stift", **options):
        return drawing_for(sketch(code or self.WORK), tool, options)[0]

    def test_paper_and_margin(self):
        d = self.drawing(sheet={"paper": "A4", "margin": 20})
        self.assertEqual((d.width, d.height), (297, 210))                      # landscape like the work
        x0, y0, x1, y1 = prepare.bounds(d)
        self.assertGreaterEqual(min(x0, y0), 20 - 0.01)
        self.assertLessEqual(x1, 277.01)
        self.assertLessEqual(y1, 190.01)
        self.assertEqual(d.report["sheet"]["area"], [20, 20, 277, 190])
        d = self.drawing(sheet={"paper": "A4", "margin": 20, "landscape": False, "fit": "zeichnung"})
        x0, _, x1, _ = prepare.bounds(d)
        self.assertEqual((round(x0, 1), round(x1, 1)), (20, 190))              # the lines alone fill the area
        for bad in ({"paper": "Z9"}, {"paper": "A4", "margin": 200}, {"paper": "eigen"}, {"paper": "A4", "fit": "quer"}):
            self.assertIn("error", self.plot(sheet=bad))

    def test_automatic_paper(self):
        auto = {"paper": "auto", "margin": 15}
        d = self.drawing('size("A5")\nline(5, 5, 100, 100)', sheet=auto)       # in mm: size and margins are part of the work
        self.assertEqual((round(d.width), round(d.height), d.report["sheet"]["margin"], d.report["sheet"]["scale"]), (148, 210, 0, 100))
        d = self.drawing(sheet=auto)
        self.assertEqual((d.width, d.height, d.report["sheet"]["margin"]), (297, 210, 15))

    def test_lines_outside_are_cut_and_reported(self):
        r = self.plot(sheet={"paper": "A6", "margin": 10, "fit": "original", "scale": 300})["summary"]
        x0, y0, x1, y1 = r["bounds"]
        self.assertGreaterEqual(min(x0, y0), 9.99)
        self.assertTrue(any(f["level"] == "warnung" for f in r["findings"]), r["findings"])

    def test_tidy_keeps_the_picture(self):
        before = self.drawing(sheet={"paper": "A4", "margin": 10}, tidy={"duplicates": "behalten", "simplify": 0, "order": "werk"})
        after = self.drawing(sheet={"paper": "A4", "margin": 10})
        black = {k: next(n for n, c in d.colors.items() if c == "#1a1a1a") for k, d in (("b", before), ("a", after))}
        self.assertEqual(len(before.layers[black["b"]]), 4)
        self.assertEqual(len(after.layers[black["a"]]), 3)                     # the same line only once
        self.assertEqual(after.report["saved"]["duplicates"], 1)
        self.assertLessEqual(after.stats()["travel_mm"], before.stats()["travel_mm"])

    def test_small_circles_stay_round(self):
        d = self.drawing('size("A4")\nno_fill()\ncircle(100, 100, 5)', tidy={"simplify": 0})
        ring = d.layers[1][0]
        for (ax, ay), (bx, by) in zip(ring, ring[1:]):
            self.assertLess(2.5 - math.dist(((ax + bx) / 2, (ay + by) / 2), (100, 100)), 0.03)

    def test_simplify(self):
        wave = [(i / 10, math.sin(i / 10)) for i in range(400)]
        short = prepare.straighten(wave, 0.02)
        self.assertLess(len(short), 120)
        self.assertEqual((short[0], short[-1]), (wave[0], wave[-1]))
        for x, y in wave:                                                      # nothing is further off than allowed
            i = next(i for i in range(len(short) - 1) if short[i][0] <= x <= short[i + 1][0])
            (ax, ay), (bx, by) = short[i], short[i + 1]
            self.assertLess(abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) / math.dist((ax, ay), (bx, by)), 0.0201)

    def test_shared_edges(self):
        a, b = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)], [(10, 0), (20, 0), (20, 10), (10, 10), (10, 0)]
        self.assertEqual(prepare.without_doubles([a, list(reversed(a))])[1], 1)
        left, n = prepare.without_doubles([a, b], edges=True)
        length = sum(math.dist(p, q) for path in left for p, q in zip(path, path[1:]))
        self.assertEqual((round(length), n > 0), (70, True))

    def test_passes_by_layer_and_as_in_the_work(self):
        two = 'size(100, 100)\nno_fill()\nstroke("#111111")\nlayer("vorne")\nline(0, 0, 50, 50)\nlayer("hinten")\nline(0, 9, 50, 60)'
        self.assertEqual(sorted(self.drawing(two, pens={"by_layer": True}).names.values()), ["hinten", "vorne"])
        turns = 'size(100, 100)\nfor i, c in enumerate(["#ff0000", "#0000ff", "#ff0000"]):\n    stroke(c)\n    line(0, i * 9, 50, i * 9)'
        d = self.drawing(turns, pens={"in_order": True})
        self.assertEqual([d.colors[n] for n in sorted(d.layers)], ["#ff0000", "#0000ff", "#ff0000"])

    def test_own_settings_for_a_pen(self):
        s = self.plot(pen_settings={"1": {"name": "Rot", "speed": 5, "color": "#aa0000"}, "2": {"repeat": 2}}, order=[2, 1])["summary"]
        self.assertEqual([la["name"] for la in s["layers"]], ["Stift 2", "Rot"])
        slow = {la["name"]: la["seconds"] for la in s["layers"]}["Rot"]
        fast = {la["name"]: la["seconds"] for la in self.plot(pen_settings={"1": {"name": "Rot"}})["summary"]["layers"]}["Rot"]
        self.assertGreater(slow, fast * 3)
        r = self.plot(pen_settings={"1": {"with": 2}})
        self.assertEqual((len(r["summary"]["layers"]), len(r["pens"])), (1, 2))  # one pen, but both can still be chosen
        self.assertIn("error", self.plot(pen_settings={"1": {"speed": -3}}))
        m = profile("grbl-servo")
        code = self.plot("gcode", device=m.key, pen_settings={"2": {"down": 77}})["gcode"]
        self.assertIn("S77", code)

    def test_files(self):
        svg = self.plot("svg", sheet={"paper": "A4", "margin": 15})["svg"]
        self.assertIn('width="297mm" height="210mm" viewBox="0 0 297 210"', svg)
        self.assertEqual(svg.count('inkscape:groupmode="layer"'), 2)
        import base64
        import io
        import zipfile
        z = zipfile.ZipFile(io.BytesIO(base64.b64decode(self.plot("svg-stifte")["zip_base64"])))
        self.assertEqual(len(z.namelist()), 2)
        self.assertTrue(all(z.read(n).count(b'groupmode="layer"') == 1 for n in z.namelist()))

    def test_svg_as_source(self):
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="50mm" viewBox="0 0 200 100">'
               '<path d="M20 20L180 80" stroke="blue" fill="none"/></svg>')
        d = self.drawing(source={"kind": "svg", "text": svg})
        self.assertEqual((round(d.width), round(d.height)), (100, 50))
        self.assertEqual([round(v) for v in prepare.bounds(d)], [10, 10, 90, 40])
        self.assertIn("error", self.plot(source={"kind": "svg", "text": "<svg"}))

    @unittest.skipUnless(HAS_PILLOW, "braucht Pillow")
    def test_pixels_become_lines_and_say_so(self):
        s = bridge.dispatch("sketch_plot", {"source": 'size(200, 200)\nbackground(40)', "seed": 1,
                                        "options": {"source": {"kind": "pixel", "spacing": 3}}})["summary"]
        self.assertGreater(s["layers"][0]["paths"], 5)
        self.assertTrue(any("nnäherung" in f["text"] + f["tip"] for f in s["findings"]), s["findings"])

    def test_test_sheets(self):
        for kind in SHEETS:
            with self.subTest(kind):
                self.assertGreater(self.plot(code='size("A4")', test=kind)["summary"]["seconds"], 10)
        speeds = self.plot(code='size("A4")', test="tempo")["summary"]["layers"]
        self.assertFalse(any(la["change"] for la in speeds[1:]))               # one pen, only the speed changes
        self.assertIn("error", self.plot(test="kaffee"))

    def test_same_pen_goes_on_without_a_pause(self):
        d, settings = drawing_for(sketch('size("A4")'), "stift", {"test": "tempo"})
        job = job_for(d, settings, device("axidraw-a4"), {"test": "tempo"})
        run = PlotRunner(job, driver=DRIVERS["ebb"](virtual_link(job.machine), job))
        seen = []
        original = run._progress
        run._progress = lambda *a: (seen.append(run.state), original(*a))
        run.start(run.confirm_word)
        self.assertTrue(run.wait(30), run.message)
        self.assertEqual((run.state, set(seen) & {"stiftwechsel"}), ("fertig", set()))

    def test_pen_height(self):
        """Lowers the pen, waits for the person, lifts it again. Nothing is drawn."""
        for key in ("axidraw-a4", "grbl-servo"):
            with self.subTest(key):
                job = build_job(drawing(1), device(key))
                run = PlotRunner(job, mode="stift", driver=DRIVERS[job.machine.protocol](virtual_link(job.machine), job))
                run.start(run.confirm_word)
                end = time.time() + 10
                while run.state != "pausiert" and time.time() < end:
                    time.sleep(0.01)
                self.assertEqual(run.state, "pausiert", run.message)
                run.resume()
                self.assertTrue(run.wait(10))
                self.assertEqual(run.state, "fertig", run.message)


class CommandLine(unittest.TestCase):
    def run_cli(self, *args):
        import contextlib
        import io
        from unittest import mock
        from plotart.cli import main
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), mock.patch("sys.stdin", io.StringIO("start\n")):
            try:
                main(list(args))
                code = 0
            except SystemExit as exc:
                code = exc.code
        return code, out.getvalue()

    def test_plot(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "kreis.py"
            f.write_text(BridgeAndServer.SOURCE, encoding="utf-8")
            code, text = self.run_cli("plot", str(f), "--anschluss", "simulation")
            self.assertEqual(code, 0, text)
            self.assertIn("Probelauf fertig", text)
            code, text = self.run_cli("plot", str(f), "--anschluss", "COM3")
            self.assertEqual(code, 1)                                          # piped "start" is not a person
            self.assertIn("in einem Terminal selbst bestätigst", text)
            code, text = self.run_cli("plot", str(f), "--vorschau", str(Path(tmp) / "v.html"), "--gcode",
                                      str(Path(tmp) / "v.gcode"), "--geraet", "grbl-servo")
            self.assertEqual(code, 0, text)
            self.assertTrue((Path(tmp) / "v.gcode").exists())
            own = str(Path(tmp) / "meiner.json")
            self.assertEqual(self.run_cli("plot", "--geraet", "grbl-servo", "--breite", "500", "--geraet-speichern", own)[0], 0)
            self.assertIn("meiner", self.run_cli("plot", str(f), "--geraet", own, "--anschluss", "simulation")[1])
            sheet = str(Path(tmp) / "blatt.svg")
            code, text = self.run_cli("plot", str(f), "--papier", "50x70", "--rand", "20", "--svg", sheet)
            self.assertEqual(code, 0, text)                                     # larger than the machine, but only a file
            self.assertIn('width="500mm"', Path(sheet).read_text(encoding="utf-8"))
            code, text = self.run_cli("plot", sheet, "--papier", "a4", "--anschluss", "simulation")
            self.assertEqual(code, 0, text)
            self.assertIn("Probelauf fertig", self.run_cli("plot", "--testblatt", "massstab", "--anschluss", "simulation")[1])
            code, text = self.run_cli("sketch", str(f), "--laser", "--alles-schneiden", "--schneiden", "-o", tmp)
            self.assertEqual(code, 0, text)
            self.assertTrue((Path(tmp) / "kreis_1_laser.svg").exists())
            self.assertEqual(self.run_cli("sketch", str(f), "--stl", "-o", tmp)[0], 1)


if __name__ == "__main__":
    unittest.main()
