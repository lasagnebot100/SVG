"""Alltagsfunktionen: Rezept im Bild, eigene Paletten, Webcam/Sensoren, Skizzen-Ordner, Druck-PDF."""
import base64
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

from plotart import bridge
from plotart.sketch import execute, render_png, render_svg
from plotart.sketch import live_inputs, palettes, recipe
from plotart.sketch.color import USER_PALETTES
from plotart.sketchfiles import SketchFileError, SketchFolder

try:
    from PIL import Image
except ImportError:
    Image = None

needs_pil = unittest.skipUnless(Image, "Pillow fehlt")
CODE = 'size(60, 40)\nn = param("n", 3, 1, 9)\nbackground("#aa3311")\nrect(0, 0, 10, 10)\n# „Grüße“ <b>&amp;</b>\n'
ROOT = Path(__file__).resolve().parent.parent


def run(code, params=None, seed=1):
    sk, _log, err, _ms = execute(code, params, seed)
    if err:
        raise AssertionError(err["message"])
    return sk


class RecipeTest(unittest.TestCase):
    R = recipe.make(CODE, 42, {"n": 5, "__keys__": {"n": [[0, 1]]}, "__input__": {}}, palettes={"Meer": ["#001122"]})

    def test_make_and_check(self):
        self.assertEqual(self.R["keys"], {"n": [[0, 1]]})
        self.assertEqual(self.R["params"], {"n": 5})
        self.assertIsNone(recipe.check({"source": ""}))
        self.assertIsNone(recipe.check([1]))
        self.assertEqual(recipe.check({"source": "x", "seed": "abc", "lang": "cobol", "params": 3})["params"], {})

    @needs_pil
    def test_png_roundtrip(self):
        png = render_png(run(CODE), scale=1)
        out = recipe.into_png(recipe.into_png(png, recipe.make("alt")), self.R)
        self.assertEqual(out.count(b"iTXtplotart"), 1)
        self.assertEqual(recipe.from_png(out), recipe.check(self.R))
        a, b = Image.open(io.BytesIO(png)), Image.open(io.BytesIO(out))
        self.assertEqual(a.tobytes(), b.tobytes())
        self.assertIsNone(recipe.from_png(png))
        self.assertIsNone(recipe.from_png(out[:60]))

    def test_svg_roundtrip(self):
        svg = render_svg(run(CODE), {"seed": 1, "params": {}})
        out = recipe.into_svg(recipe.into_svg(svg, recipe.make("alt")), self.R)
        self.assertEqual(recipe.from_svg(out)["source"], CODE)
        self.assertEqual(out.count("<plotart-rezept>"), 1)
        import xml.etree.ElementTree as ET
        ET.fromstring(out)

    @needs_pil
    def test_cli_opens_a_picture(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d, "bild.py")
            src.write_text('size(20, 20)\nbackground(palette("Meer")[0])\nn = param("n", 1, 0, 9)\nprint("n", n, "seed", seed)\n',
                           encoding="utf-8")
            palettes.save(d, {"Meer": ["#001122"]})

            def cli(*a):
                return subprocess.run([sys.executable, "-m", "plotart", "sketch", *a], cwd=ROOT, capture_output=True,
                                      text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
            r = cli(str(src), "--png", "--scale", "1", "-s", "7", "-p", "n=4", "-o", str(Path(d, "aus")))
            self.assertEqual(r.returncode, 0, r.stderr)
            with tempfile.TemporaryDirectory() as other:          # anderswo, ohne die Paletten-Datei
                pic = Path(other, "x.png")
                pic.write_bytes(Path(d, "aus", "bild_7.png").read_bytes())
                r = cli(str(pic), "-o", other)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertTrue(Path(other, "x_7.svg").exists())
                self.assertIn("4", r.stdout)
                r = cli(str(pic), "--png", "--no-svg", "--no-recipe", "--scale", "1", "-o", str(Path(other, "ohne")))
                self.assertIsNone(recipe.read_file(Path(other, "ohne", "x_7.png")))


class PaletteTest(unittest.TestCase):
    def tearDown(self):
        palettes.set_user({})

    def test_own_palette(self):
        bridge.dispatch("sketch_run", {"source": "size(9,9)", "palettes": {"Mein Meer": ["#001122", "#AABBCC", "rot"]}})
        self.assertEqual(USER_PALETTES, {"Mein Meer": ["#001122", "#aabbcc"]})
        run('assert palette("Mein Meer") == ["#001122", "#aabbcc"]\nassert "Mein Meer" in palettes()')
        err = execute('palette("Mein Mer")')[2]
        self.assertIn("Mein Meer", err["message"])

    def test_clean_and_used(self):
        own = palettes.clean({"A\n\"b": ["#000000"], "": ["#000000"], "leer": [], "x": "nein"})
        self.assertEqual(own, {"Ab": ["#000000"]})
        two = {"Meer": ["#001122"], "Wald": ["#112200"]}
        self.assertEqual(list(palettes.used_in('palette("Meer")', {}, two)), ["Meer"])
        self.assertEqual(list(palettes.used_in("x", {"p": "Wald"}, two)), ["Wald"])
        self.assertEqual(palettes.used_in("palettes()", {}, two), two)

    def test_viewer_takes_them_along(self):
        from plotart.viewer import build_viewer
        palettes.set_user({"Meer": ["#001122"], "Wald": ["#112200"]})
        page = build_viewer('size(9,9)\nbackground(palette("Meer")[0])', 1, {})
        used = re.search(r"const PALETTES = (.*);", page)
        self.assertEqual(json.loads(used[1]), {"Meer": ["#001122"]})


class LiveInputTest(unittest.TestCase):
    def tearDown(self):
        live_inputs.set_camera(None)
        live_inputs.set_sensors({})

    def test_sensor(self):
        bridge.apply_context({"sensors": {"licht": 512, "temp": "21.5", "x": "kaputt"}})
        run('assert sensor("licht") == 512\nassert sensor(1) == 21.5\nassert sensor("fehlt", 7) == 7\n'
            'assert abs(sensor("licht", low=0, high=1024) - 0.5) < 1e-9\nassert sensor("licht", low=0, high=100) == 1')

    @needs_pil
    def test_camera(self):
        run('assert not webcam_on()\nassert webcam().width > 10\nassert webcam_motion()[2] == 0')
        im = Image.new("RGB", (40, 30), "blue")
        im.paste("red", (0, 0, 20, 30))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=95)
        bridge.apply_context({"camera": {"jpg": base64.b64encode(buf.getvalue()).decode(), "motion": [0.2, 0.4, 9]}})
        run('assert webcam_on()\na = webcam()\nassert (a.width, a.height) == (40, 30)\n'
            "x, y, m = webcam_motion()\nassert abs(x - 0.8 * width) < 1e-6 and abs(y - 0.4 * height) < 1e-6 and m == 1\n"
            "assert abs(webcam_motion(mirror=False)[0] - 0.2 * width) < 1e-6\n")
        left = live_inputs.camera_image(True).get(4, 10)
        self.assertGreater(left.b, left.r)                   # gespiegelt: links ist jetzt Blau
        bridge.apply_context({"camera": {"jpg": "kein base64!"}})
        self.assertIsNone(live_inputs.CAMERA["jpg"])


class FolderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.f = SketchFolder(self.tmp.name)

    def names(self):
        return sorted(x["name"] for x in self.f.list())

    def save(self, name, text="x = 1"):
        return self.f.save(name, text, None)

    def test_numbers_stay_with_their_sketch(self):
        nr = lambda: {x["name"]: x["nr"] for x in self.f.list()}
        self.save("a")
        self.assertEqual(nr(), {"a.py": 1})
        self.save("b")
        self.assertEqual(nr(), {"a.py": 1, "b.py": 2})
        self.f.move("a", "Serie/c")
        self.assertEqual(nr(), {"Serie/c.py": 1, "b.py": 2})
        gone = self.f.trash("b")
        self.save("b", "x = 2")                                  # same name, but another work
        self.assertEqual(nr()["b.py"], 3)
        restored = self.f.trash_restore(gone["id"])["name"]
        self.assertEqual(nr()[restored], 2)
        (self.f.dir / ".plotart/.nummern.json").write_text("kaputt")
        self.assertEqual(sorted(nr().values()), [1, 2, 3])       # numbered anew instead of failing

    def test_subfolders_and_move(self):
        self.save("a")
        self.f.folder_new("Serie/Meer")
        self.save("Serie/Meer/b")
        self.assertEqual(self.names(), ["Serie/Meer/b.py", "a.py"])
        self.assertEqual(self.f.folders(), ["Serie", "Serie/Meer"])
        self.f._meta_path(self.f._path("a")).parent.mkdir(exist_ok=True, parents=True)
        self.f._meta_path(self.f._path("a")).write_text('{"favorites": []}')
        self.assertEqual(self.f.move("a", "Serie/c")["name"], "Serie/c.py")
        self.assertTrue(self.f._meta_path(self.f._path("Serie/c")).exists())
        with self.assertRaises(SketchFileError):
            self.f.move("Serie/c", "Serie/Meer/b")
        self.assertEqual(self.f.move("Serie/c", "Serie/C")["name"], "Serie/C.py")
        with self.assertRaises(SketchFileError):
            self.f.folder_remove("Serie")

    def test_names_stay_inside(self):
        for bad in ("../x", "a/../../x", "daten/x", "/etc/x", ".plotart/x", "C:/x", "a/.b/x", "con/x", "a\\..\\..\\x"):
            with self.subTest(bad), self.assertRaises(SketchFileError):
                p = self.f._path(bad)
                if p.is_relative_to(self.f.dir) and bad == "/etc/x":
                    raise SketchFileError("bleibt im Ordner")
        with tempfile.TemporaryDirectory() as other:
            try:
                os.symlink(other, Path(self.tmp.name, "link"))
            except OSError:
                self.skipTest("keine Verknüpfungen")
            with self.assertRaises(SketchFileError):
                self.f._path("link/x")
            self.assertEqual(self.f.folders(), [])

    def test_copy(self):
        self.save("a", "x = 5")
        self.assertEqual(self.f.copy("a")["name"], "a Kopie.py")
        self.assertEqual(self.f.copy("a Kopie")["name"], "a Kopie 2.py")
        self.assertEqual(self.f.load("a Kopie 2")["source"], "x = 5")

    def test_trash(self):
        self.save("a", "eins")
        t = self.f.trash("a")
        self.assertEqual(self.names(), [])
        self.save("a", "zwei")
        self.assertEqual(self.f.trash_restore(t["id"])["name"], "a 2.py")
        self.assertEqual(self.f.load("a 2")["source"], "eins")
        self.assertEqual(self.f.trash_list(), [])
        for bad in ("..", "", "../..", "x"):
            with self.assertRaises(SketchFileError):
                self.f.trash_restore(bad)
        self.f.trash("a")
        self.assertEqual(self.f.trash_empty()["count"], 1)
        self.assertEqual(self.names(), ["a 2.py"])

    def test_thumbs(self):
        self.save("a")
        jpg = base64.b64encode(b"\xff\xd8\xff\xe0abc").decode()
        self.f.thumb_save("a", jpg)
        self.assertEqual(self.f.thumbs(["a", "b"]), {"a.py": jpg})
        with self.assertRaises(SketchFileError):
            self.f.thumb_save("a", base64.b64encode(b"<html>").decode())


@needs_pil
class PrintPdfTest(unittest.TestCase):
    def pdf(self, code='size(100, 50)\nbackground("#ff0000")', **kw):
        from plotart.sketch.printpdf import export_print_pdf
        with tempfile.TemporaryDirectory() as d:
            res = export_print_pdf(run(code), Path(d, "x.pdf"), kw.pop("print_width", 100), **kw)
            return res, Path(d, "x.pdf").read_bytes()

    def test_boxes(self):
        res, data = self.pdf(dpi=72, title="Prüfung (1) „ü“")
        self.assertEqual(res["size_mm"], (100, 50))

        def box(name):
            return [float(v) * 25.4 / 72 for v in re.search(rb"/%s \[([^\]]+)\]" % name, data)[1].split()]
        media, trim, bleed = box(b"MediaBox"), box(b"TrimBox"), box(b"BleedBox")
        self.assertAlmostEqual(trim[2] - trim[0], 100, 1)
        self.assertAlmostEqual(trim[3] - trim[1], 50, 1)
        self.assertAlmostEqual(bleed[2] - bleed[0], 106, 1)
        self.assertAlmostEqual(media[2], 126, 1)
        start = int(re.search(rb"startxref\n(\d+)", data)[1])
        self.assertTrue(data[start:].startswith(b"xref"))
        for i, off in enumerate(re.findall(rb"(\d{10}) 00000 n", data), 1):
            self.assertTrue(data[int(off):].startswith(b"%d 0 obj" % i))

    def test_bleed_is_filled(self):
        from plotart.sketch.printpdf import with_bleed
        code = 'size(100, 50)\nbackground("white")\nno_stroke()\nfill("#0000ff")\nrect(0, 0, 10, 50)'
        for edge in ("zoom", "mirror"):
            im = with_bleed(run(code), 100, 50, 3, 72, edge)
            self.assertEqual(im.size, (283 + 18, 142 + 18) if edge else None)
            self.assertEqual(im.getpixel((1, 80)), (0, 0, 255), edge)
            self.assertEqual(im.getpixel((1, 1)), (0, 0, 255), edge)

    def test_errors(self):
        from plotart.sketch.printpdf import PrintError
        for kw in ({"bleed": 99}, {"dpi": 5}, {"edge": "x"}, {"print_width": 4000, "dpi": 300}, {"print_width": None}):
            with self.subTest(kw), self.assertRaises(PrintError):
                self.pdf(**kw)


class CourseTest(unittest.TestCase):
    def test_every_lesson_can_be_solved(self):
        """The start code must not pass yet, the solution must."""
        lessons = bridge.dispatch("course_lessons", {})["lessons"]
        self.assertEqual(len(lessons), 15)
        for lesson in lessons:
            for code, done in ((lesson["code"], False), (lesson["solution"], True)):
                with self.subTest(lesson=lesson["key"], done=done):
                    r = bridge.dispatch("course_check", {"key": lesson["key"], "source": code, "seed": 1})
                    self.assertEqual(all(c["ok"] for c in r["checks"]), done, r)


class ExampleTests(unittest.TestCase):
    def tearDown(self):
        live_inputs.set_sensors(None)
        live_inputs.set_camera(None)

    def test_examples_163_to_169(self):
        from plotart.sketch import run_sketch
        variants = {163: ("Form", ("punkte", "striche", "quadrate")), 164: ("Schwerkraft", (-0.2, 0.4)),
                    165: ("Blätter", (5, 34)), 166: ("Spuren", (1, 4)), 167: ("Streifen", (6, 90)),
                    168: ("Vielfaches", (2, 7.5)), 169: ("Raster", (2, 8))}
        if Image is None:
            del variants[163]                 # Bilder brauchen Pillow
        live_inputs.set_sensors({"licht": 900, "drehung": 0.2, "taste": 1})
        folder = Path(__file__).resolve().parent.parent / "plotart/sketch/examples"
        for n, (name, values) in variants.items():
            code = next(folder.glob(f"{n}_*.py")).read_text(encoding="utf-8")
            for value in values:
                with self.subTest(n=n, value=value):
                    r = run_sketch(code, {name: value}, seed=3)
                    self.assertIsNone(r["error"], r["error"])

    def test_data_beside_a_sketch_in_a_folder(self):
        from plotart.sketch import data
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "serie").mkdir()
            self.assertEqual(data.near(root / "serie" / "a.py"), [str(root / "serie")])
            (root / ".plotart").mkdir()
            self.assertEqual(data.near(root / "serie" / "a.py"), [str(root / "serie"), str(root)])


if __name__ == "__main__":
    unittest.main()
