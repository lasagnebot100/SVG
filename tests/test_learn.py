"""Kurse (plotart/learn), Fehlernummern und trim()."""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from plotart import bridge, learn
from plotart.learn.project import make_project, pen_colour
from plotart.sketch import errorcodes
from plotart.sketch.flatten import flatten
from plotart.sketch.runner import execute

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "plotart" / "static"


def points(sk):
    return [p for it in sk.items if it.kind in ("path", "rect", "ellipse")
            for pts, _ in flatten(it, sk.width, sk.height) for p in pts]


def run_sketch(source: str):
    sk, _, err, _ = execute(source, {}, 1)
    if err:
        raise AssertionError(err["message"])
    return sk


def margin(sk) -> float:
    pts = points(sk)
    return min(min(x for x, _ in pts), min(y for _, y in pts),
               sk.width - max(x for x, _ in pts), sk.height - max(y for _, y in pts))


def needs(source: str) -> str | None:
    """Optional package a lesson uses that is missing here."""
    import importlib.util
    for name, rx in (("numpy", r"numpy|reaction_diffusion|to_image|density\("), ("shapely", r"fill_lines|shape_|offset_shape"),
                     ("PIL", r"load_image|create_image|text_paths|text_shape")):
        if re.search(rx, source) and importlib.util.find_spec(name) is None:
            return name
    return None


class CourseTests(unittest.TestCase):
    def test_structure(self):
        pages = learn.pages()["kurse.json"]
        json.dumps(pages)
        keys = [c.key for c in learn.all_courses()]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertGreaterEqual(sum(len(c.lessons) for c in learn.all_courses()), 95)
        self.assertEqual({c.level for c in learn.all_courses()}, {level["key"] for level in pages["levels"]})
        for c in learn.all_courses():
            with self.subTest(c.key):
                self.assertIn(c.lang, pages["languages"])
                self.assertTrue(not c.after or c.after in keys)
                self.assertTrue((STATIC / "kurse" / f"{c.key}.webp").is_file(), "Titelbild fehlt: tools/build_course_covers.js")
                self.assertEqual(len({x.key for x in c.lessons}), len(c.lessons))
                for x in c.lessons:
                    self.assertTrue(x.text and x.task and x.hint and x.solution and x.checks, x.key)

    def test_every_python_and_processing_lesson(self):
        """The start must not pass yet, the solution must."""
        for c in learn.all_courses():
            if c.lang not in ("python", "processing"):
                continue
            for x in c.lessons:
                knobs = isinstance(x.solution, dict)
                for source, params, done in ((x.code, {}, False), (x.code if knobs else x.solution, x.solution if knobs else {}, True)):
                    if needs(source):
                        continue
                    with self.subTest(course=c.key, lesson=x.key, done=done):
                        r = bridge.dispatch("learn_run", {"course": c.key, "lesson": x.key, "source": source, "params": params, "seed": 1})
                        self.assertIsNone(r["sketch_error"])
                        self.assertEqual(r["done"], done, r["checks"])

    def test_unknown_lesson(self):
        self.assertIn("gibt es nicht", bridge.dispatch("learn_run", {"course": "python-grundlagen", "lesson": "gibtesnicht", "source": ""})["error"])


class ProjectTests(unittest.TestCase):
    def project(self, course, lesson, **kw):
        item = learn.find(course, lesson)
        return make_project({"course": course, "lesson": lesson, "source": item.solution, "seed": 1, **kw})

    def sheet(self, p):
        sk, _, err, _ = execute(p["source"], {}, 1)
        self.assertIsNone(err)
        self.assertEqual(sk.unit, "mm")
        self.assertIn(sorted((round(sk.width), round(sk.height))), ([210, 297], [148, 210]))    # A4, or A5 where the lesson asks for it
        self.assertGreaterEqual(margin(sk), 14.9)
        return sk

    def test_python_lessons_fit_the_sheet(self):
        for c in learn.all_courses():
            if c.lang not in ("python", "processing"):
                continue
            for x in c.lessons:
                knobs = isinstance(x.solution, dict)
                source = x.code if knobs else x.solution
                if needs(source) or needs(x.code):
                    continue
                with self.subTest(course=c.key, lesson=x.key):
                    p = make_project({"course": c.key, "lesson": x.key, "source": source, "kind": "plotter", "seed": 1,
                                      "params": x.solution if knobs else {}, "grid": {"w": 4, "h": 3, "rows": ["0az" * 20] * 45}})
                    self.assertEqual((p["lang"], p["panel"]), ("python", "area:plotter"))
                    self.sheet(p)

    def test_own_work_keeps_language_and_source(self):
        p = self.project("p5-grundlagen", "werk", kind="werk")
        self.assertEqual((p["lang"], p["approx"]), ("p5", False))
        self.assertIn("createCanvas", p["source"])

    def test_recorded_paths_stay_vectors(self):
        shapes = [["s", "#1d3fae", 2, [0, 0, 600, 600], False], ["f", "#ffffff", 1, [100, 100, 200, 100, 200, 200], True],
                  ["s", "#000000", 1, [-500, 300, 900, 300], False]]
        p = self.project("p5-grundlagen", "leinwand", kind="plotter", paths={"w": 600, "h": 600, "shapes": shapes})
        self.assertFalse(p["approx"])
        self.assertIn("dunkler", p["note"])                # white would be invisible on paper
        self.assertEqual(sum(it.kind == "path" for it in self.sheet(p).items), 3)

    def test_raster_is_labelled_as_approximation(self):
        p = self.project("shader", "kreis", kind="plotter", grid={"w": 4, "h": 4, "rows": ["0mz" * 20] * 60})
        self.assertTrue(p["approx"])
        self.assertIn("Näherung", p["note"])
        self.assertIn("Näherung", p["source"])
        self.sheet(p)

    def test_pale_pens(self):
        self.assertEqual(pen_colour("#1d3fae"), "#1d3fae")
        for pale in ("#ffffff", "#ffd166", "#c8f7c5"):
            r, g, b = (int(pen_colour(pale)[i:i + 2], 16) / 255 for i in (1, 3, 5))
            self.assertLess(0.2126 * r + 0.7152 * g + 0.0722 * b, 0.62, pale)

    def test_runs_isolated(self):
        """Commands that run a learner's code belong into the worker process."""
        self.assertLessEqual({"learn_run", "learn_project"}, bridge.USER_CODE_COMMANDS)


class ErrorCodeTests(unittest.TestCase):
    def test_entries(self):
        codes = [e["code"] for e in errorcodes.ENTRIES]
        self.assertEqual(len(codes), len(set(codes)))
        for e in errorcodes.ENTRIES:
            with self.subTest(e["code"]):
                self.assertRegex(e["code"], r"^[A-Z]\d{3}$")
                self.assertIn(e["code"][0], errorcodes.AREAS)
                self.assertTrue(e["title"] and e["meaning"] and e["fix"])

    def test_python_examples_give_their_own_number(self):
        for e in errorcodes.ENTRIES:
            if e["code"][0] not in "PS" or not e.get("bad") or needs(e["bad"]) or needs(e.get("good") or ""):
                continue
            with self.subTest(e["code"]):
                r = bridge.dispatch("sketch_run", {"source": e["bad"], "params": {}, "seed": 1})
                self.assertEqual((r["sketch_error"] or {}).get("code"), e["code"], r["sketch_error"])
                if e.get("good"):
                    self.assertIsNone(bridge.dispatch("sketch_run", {"source": e["good"], "params": {}, "seed": 1})["sketch_error"])

    MESSAGES = [("Name", "ReferenceError: kreis is not defined", "p5", "", "J101"), ("", "Der Typ passt nicht. (TS2322)", "typescript", "", "J108"),
                ("", "R wurde nicht gefunden. Installieren von https://cran.r-project.org", "", "r_run", "L102"),
                ("", "object 'x' not found", "", "r_run", "L110"), ("", "Syntax error: Expecting ')'.", "", "kotlin_run", "L111"),
                ("", "etwas ganz Neues", "", "r_run", "L199"), ("", "etwas ganz Neues", "", "", "A999")]

    def test_messages(self):
        for _, text, lang, command, code in self.MESSAGES:
            with self.subTest(text):
                self.assertEqual(errorcodes.code_for(text, lang=lang, command=command), code)

    def test_browser_finds_the_same_numbers(self):
        """fehler.js sorts the messages like code_for() does; all patterns must work in both languages."""
        import shutil
        if not shutil.which("node"):
            self.skipTest("Node.js fehlt")
        script = ("globalThis.window=globalThis;globalThis.fetch=async()=>({ok:true,json:async()=>JSON.parse(require('fs').readFileSync(process.argv[2],'utf8'))});"
                  f"require('vm').runInThisContext(require('fs').readFileSync({json.dumps(str(STATIC / 'fehler.js'))},'utf8'));"
                  "Fehler.load().then(()=>console.log(JSON.stringify(JSON.parse(process.argv[3]).map(m=>Fehler.codeFor(m[1],m[2],m[3])))))")
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "f.json").write_text(json.dumps(errorcodes.catalog()), encoding="utf-8")
            Path(tmp, "t.js").write_text(script, encoding="utf-8")
            out = subprocess.run(["node", str(Path(tmp, "t.js")), str(Path(tmp, "f.json")), json.dumps(self.MESSAGES)],
                                 capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout), [m[-1] for m in self.MESSAGES])


class TrimTests(unittest.TestCase):
    def test_trim(self):
        sk = run_sketch('size("A4")\nline(-50, 100, 400, 100)\ncircle(0, 0, 100)\nrect(50, 50, 20, 20)\ntrim(20)\n')
        self.assertAlmostEqual(margin(sk), 20, places=3)
        self.assertEqual(sum(it.kind == "rect" for it in sk.items), 1)       # inside: stays as it is

    def test_transformed_and_outside(self):
        sk = run_sketch('size(400, 400)\ntranslate(200, 200)\nrotate(0.5)\nrect(-300, -10, 600, 20)\ntrim(30)\n')
        self.assertGreaterEqual(margin(sk), 29.999)

    def test_example_300(self):
        path = next((ROOT / "plotart/sketch/examples").glob("300_*.py"))
        sk = run_sketch(path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(margin(sk), 17.999)
        self.assertGreater(len(sk.items), 100)


if __name__ == "__main__":
    unittest.main()
