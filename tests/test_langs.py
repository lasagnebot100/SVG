"""Bibliotheken und weitere Sprachen: Processing-Bibliotheken, p5-Erweiterungen, Hydra, OpenSCAD, openFrameworks."""
import io
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from plotart import bridge
from plotart.languages import desktop, list_examples, pde_libs, scad
from plotart.languages import openframeworks as OF
from plotart.languages.processing import copy_data, prepare_sketch
from plotart.sketch import run_sketch
from plotart.sketch.algorithms import meshfile
from plotart.sketch.data import DataError

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "plotart/static"

LIST = """# comment
contributions:
- id: 7
  status: VALID
  source: https://example.org/kugel.txt
  type: library
  name: Kugelbahn
  authors: Someone
  url: https://example.org
  categories:
  - Simulation
  sentence: "Rolling balls: physics for sketches"
  version: '3'
  prettyVersion: 1.2
  minRevision: 0
  maxRevision: 0
  download: https://example.org/kugel.zip
- id: 8
  status: BROKEN
  source: https://example.org/x.txt
  type: library
  name: Kaputt
  download: https://example.org/x.zip
"""


def library_zip(extra=None) -> bytes:
    jar = io.BytesIO()
    with zipfile.ZipFile(jar, "w") as z:
        z.writestr("org/kugel/Bahn.class", b"x")
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        z.writestr("Kugelbahn/library/Kugelbahn.jar", jar.getvalue())
        z.writestr("Kugelbahn/library.properties", "name=Kugelbahn\nversion=3\nprettyVersion=1.2\n")
        z.writestr("Kugelbahn/examples/Rollen/Rollen.pde", "void setup() {}\n")
        z.writestr("Kugelbahn/examples/Rollen/data/bild.png", b"png")
        for name, content in (extra or {}).items():
            z.writestr(name, content)
    return data.getvalue()


class ProcessingLibraries(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        env = {"PLOTART_CACHE": str(base / "cache"), "PLOTART_SKETCHBOOK": str(base / "buch")}
        self.files = {pde_libs.LIST_URL: LIST.encode(), "https://example.org/kugel.zip": library_zip()}
        patches = [mock.patch.dict(os.environ, env), mock.patch.object(pde_libs, "_open", self.open),
                   mock.patch.object(pde_libs, "packages", lambda: {"7": {"name": "Kugelbahn", "packages": ["org.kugel"]}})]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)
        self.libraries = base / "buch/libraries"

    def open(self, url, timeout=30):
        data = io.BytesIO(self.files[url])
        data.headers = {"Content-Length": str(len(self.files[url]))}
        return data

    def test_list_find_install_use_remove(self):
        names = [e["name"] for e in pde_libs.catalogue()]
        self.assertIn("Kugelbahn", names)
        self.assertNotIn("Kaputt", names)
        code = "// import org.nichts.*;\nimport org.kugel.*;\nimport java.util.List;\nimport processing.pdf.*;"
        found = pde_libs.missing(code)
        self.assertEqual([(m["line"], m["id"]) for m in found], [(2, "7")])
        pde_libs.install("7")
        self.assertEqual(pde_libs.missing(code), [])
        self.assertEqual([e["name"] for e in pde_libs.installed()], ["Kugelbahn"])
        self.assertEqual(pde_libs.import_lines(["Kugelbahn"]), ["import org.kugel.*;"])
        self.assertEqual(pde_libs.list_library_examples("Kugelbahn"), [{"path": "Rollen", "title": "Rollen"}])
        self.assertIn("setup", pde_libs.load_example("Kugelbahn", "Rollen")["source"])
        pde_libs.remove("Kugelbahn")
        self.assertEqual(pde_libs.installed(), [])
        self.assertTrue(any((self.libraries / "old").iterdir()), "entfernte Bibliotheken bleiben erhalten")

    def test_only_listed_libraries_and_no_escape_from_the_folder(self):
        for bad in ("https://example.org/kugel.zip", "99", "../7"):
            with self.assertRaises(pde_libs.LibraryError):
                pde_libs.install(bad)
        self.files["https://example.org/kugel.zip"] = library_zip({"Kugelbahn/../../../boese.txt": "x"})
        try:
            pde_libs.install("7")
        except pde_libs.LibraryError:
            pass
        self.assertEqual([p for p in Path(self.tmp.name).rglob("boese.txt")], [])
        for name in ("..", "old", "../buch", ""):
            with self.assertRaises(pde_libs.LibraryError):
                pde_libs.remove(name)
        with self.assertRaises(pde_libs.LibraryError):
            pde_libs.load_example("Kugelbahn", "../../library")

    def test_commands(self):
        r = desktop.run_command("pde_libs_list", {}, Path(self.tmp.name))
        self.assertEqual([e for e in r["all"] if e["id"] == "7"][0]["packages"], ["org.kugel"])
        self.assertIn("error", desktop.run_command("pde_lib_install", {"id": "99"}, Path(self.tmp.name)))
        with mock.patch("plotart.languages.processing.find_processing", lambda: ("x", "cli")):
            r = desktop.run_command("pde_run", {"source": "\nimport org.kugel.*;"}, Path(self.tmp.name))
        self.assertEqual(r["sketch_error"]["line"], 2)
        self.assertEqual(r["missing_libs"][0]["name"], "Kugelbahn")

    def test_shipped_packages(self):
        mock.patch.stopall()
        import json
        known = json.loads(pde_libs.PACKAGES_FILE.read_text(encoding="utf-8"))
        self.assertGreater(len(known), 90)
        self.assertTrue(any("controlP5" in e["packages"] for e in known.values()))

    def test_sketch_folder(self):
        base = Path(self.tmp.name)
        (base / "daten").mkdir()
        for n in ("ja.png", "nein.png"):
            (base / "daten" / n).write_bytes(b"x")
        copy_data('loadImage("ja.png");', base / "sketch", base / "daten")
        self.assertEqual([p.name for p in (base / "sketch/data").iterdir()], ["ja.png"])
        # without draw() Processing would end before the picture is saved
        prepare_sketch("void setup() { size(100, 100); }", base / "a")
        self.assertIn("noLoop", next((base / "a").glob("*.pde")).read_text(encoding="utf-8"))
        prepare_sketch("void setup() {}\nvoid draw() { }", base / "b")
        self.assertNotIn("noLoop", next((base / "b").glob("*.pde")).read_text(encoding="utf-8"))

    def test_asset_get_stays_in_the_folder(self):
        base = Path(self.tmp.name)
        (base / "daten").mkdir()
        (base / "daten/a.txt").write_text("hallo")
        (base / "geheim.txt").write_text("nein")
        self.assertEqual(desktop.run_command("asset_get", {"name": "a.txt"}, base / "daten")["data"], "aGFsbG8=")
        self.assertIn("error", desktop.run_command("asset_get", {"name": "../geheim.txt"}, base / "daten"))


SCAD = """// Titel
breite = 20; // [5:50]
// Dicke der Wand
wand = 1.5;  // [0.5:0.25:4]
form = "rund"; // [rund:Rund, eckig:Eckig]
hohl = true;
n = 3;
liste = [1, 2];
seed = 1;
/* [Hidden] */
intern = 5;
/* [Mehr] */
$fn = 40;
module x() { y = 7; }
z = 8;
cube(breite * $t);
"""


class OpenSCAD(unittest.TestCase):
    def test_sliders(self):
        r = scad.prepare(SCAD, {"breite": 30, "hohl": False, "form": 'eck"ig', "wand": 1.5}, seed=9)
        specs = {s["name"]: s for s in r["params"]}
        self.assertEqual(list(specs), ["breite", "wand", "form", "hohl", "n", "$fn"])
        self.assertEqual((specs["breite"]["kind"], specs["breite"]["min"], specs["breite"]["max"]), ("int", 5, 50))
        self.assertEqual((specs["wand"]["step"], specs["wand"]["help"]), (0.25, "Dicke der Wand"))
        self.assertEqual(specs["form"]["choices"], [["rund", "Rund"], ["eckig", "Eckig"]])
        self.assertEqual(r["defines"], ["breite=30", 'form="eck\\"ig"', "hohl=false", "seed=9"])
        self.assertTrue(r["animated"])
        self.assertFalse(scad.prepare("cube(1); // $t")["animated"])
        self.assertEqual(bridge.COMMANDS["scad_prepare"]({"source": "a = 1;"})["params"][0]["name"], "a")

    @unittest.skipUnless(scad.find_openscad(), "OpenSCAD fehlt")
    def test_installed_openscad(self):
        r = scad.run_openscad("breite = 1; cube(breite);", ["breite=4"])
        points, _ = meshfile.parse_off(r["text"])
        self.assertEqual(max(p[0] for p in points), 4)
        self.assertIn("not a 3D object", scad.run_openscad("circle(3);", [])["log"])
        self.assertIn("<path", scad.run_openscad("circle(3);", [], kind="svg")["text"])
        self.assertIsNone(scad.run_openscad("cube(", [])["text"])


class Models(unittest.TestCase):
    TETRA = "OFF\n# Kommentar\n4 4 0\n0 0 0\n10 0 0\n0 10 0\n0 0 10\n3 0 2 1 255 0 0\n3 0 1 3 249 215 44\n3 1 2 3\n3 0 3 2\n"

    @staticmethod
    def volume(points, faces):
        s = 0
        for f in faces:
            for j in range(1, len(f) - 1):
                (a, b, c), (d, e, g), (h, i, k) = points[f[0]], points[f[j]], points[f[j + 1]]
                s += a * (e * k - g * i) - b * (d * k - g * h) + c * (d * i - e * h)
        return s / 6

    def test_formats_agree(self):
        points, faces = meshfile.load_mesh(self.TETRA)
        self.assertAlmostEqual(self.volume(points, faces), 1000 / 6)            # outside stays outside
        self.assertEqual(meshfile.load_mesh(self.TETRA).colors, ["#ff0000", None, None, None])
        raw = meshfile.parse_off(self.TETRA)
        with tempfile.TemporaryDirectory() as tmp:
            head = b"solid but binary".ljust(80) + struct.pack("<I", 4)
            tri = b"".join(struct.pack("<12fH", 0, 0, 0, *(c for i in f for c in raw[0][i]), 0) for f in raw[1])
            Path(tmp, "a.stl").write_bytes(head + tri)
            text = "".join("facet normal 0 0 0\nouter loop\n" + "".join("vertex %g %g %g\n" % raw[0][i] for i in f) + "endloop\nendfacet\n" for f in raw[1])
            Path(tmp, "b.stl").write_text("solid x\n" + text + "endsolid x\n")
            Path(tmp, "c.obj").write_text("".join("v %g %g %g\n" % p for p in raw[0]) + "".join("f " + " ".join(f"{i + 1}//1" for i in f) + "\n" for f in raw[1]))
            for name in ("a.stl", "b.stl", "c.obj"):
                p, f = meshfile.load_mesh(os.path.join(tmp, name))
                self.assertEqual((len(p), len(f)), (4, 4), name)
                self.assertAlmostEqual(self.volume(p, f), 1000 / 6, 3, name)

    def test_size_and_long_edges(self):
        points, faces = meshfile.load_mesh(self.TETRA, 200, max_edge=30)
        self.assertGreater(len(faces), 100)
        self.assertAlmostEqual(self.volume(points, faces), 200 ** 3 / 6, 0)
        edges = [tuple((f[i], f[(i + 1) % 3])) for f in faces for i in range(3)]
        self.assertEqual({(b, a) for a, b in edges}, set(edges), "keine Lücken")

    def test_errors_are_german(self):
        for bad in ("OFF\n4 9 0\n1 2 3\n", "OFF\n1 1 0\n0 0 0\n3 0 1 2\n", "gibtsnicht.stl"):
            with self.assertRaises(DataError):
                meshfile.load_mesh(bad)

    def test_example(self):
        src = (ROOT / "plotart/sketch/examples/200_modell_aus_datei.py").read_text(encoding="utf-8")
        self.assertIsNone(run_sketch(src, {}, 1)["error"])


class OpenFrameworks(unittest.TestCase):
    def test_reading_the_sketch(self):
        self.assertEqual(OF.canvas_size("ofSetWindowShape( 640,480 );"), (640, 480))
        self.assertEqual(OF.canvas_size(""), (800, 800))
        self.assertEqual(OF.gl_version("#version 150"), (3, 2))
        self.assertTrue(OF.is_still("void draw() { ofDrawCircle(1, 2, 3); }"))
        self.assertTrue(OF.is_still("void draw() { for (int i = 0; i < 9; i++) ofDrawCircle(i, 2, 3); }"))
        self.assertFalse(OF.is_still("void draw() { ofDrawCircle(ofGetFrameNum(), 2, 3); }"))
        for ex in list_examples(".cpp"):
            self.assertFalse(OF.is_still(ex["source"]), ex["name"])

    def test_project_and_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "addons/ofxGui/src").mkdir(parents=True)
            (root / "addons/ofxGui/src/ofxPanel.h").touch()
            project = OF.write_project(root, '#include "ofxPanel.h"\nclass ofApp : public ofBaseApp {};')
            self.assertEqual((project / "addons.make").read_text(), "ofxGui\n")
            self.assertNotIn("__WIDTH__", (project / "src/main.cpp").read_text())
            self.assertTrue((project / "src/skizze.cpp.inc").read_text().startswith('#line 1 "skizze.cpp"\n#include'))
        e = OF.compile_error("In file included from src/main.cpp:4:\nskizze.cpp:12:5: error: expected ‘;’\n")
        self.assertEqual((e["line"], e["message"]), (12, "expected ‘;’"))
        self.assertIn("class ofApp", OF.compile_error("src/main.cpp:22:40: error: 'ofApp' was not declared")["message"])

    def test_missing_installation(self):
        with mock.patch.object(OF, "find_of", lambda: None):
            self.assertIn("openframeworks.cc", desktop.run_command("of_run", {"source": ""}, Path("."))["error"])
            self.assertFalse(desktop.run_command("of_status", {}, Path("."))["installed"])

    @unittest.skipUnless(os.environ.get("PLOTART_TEST_OF") and OF.find_of(), "nur mit PLOTART_TEST_OF=1 und openFrameworks")
    def test_real_build(self):
        code = ("#include \"ofxGui.h\"\nclass ofApp : public ofBaseApp {\nvoid setup() { ofSetWindowShape(200, 150); }\n"
                "void draw() { ofDrawCircle(ofRandom(200), ofGetFrameNum() * 9, plotart::param(\"Größe\", 9, 1, 50)); }\n};\n"
                "int main() { ofSetupOpenGL(200, 150, OF_WINDOW); ofRunApp(new ofApp()); }\n")
        a, b, c = (OF.run_of(code, {"Größe": g}, s, 3) for g, s in ((20, 1), (20, 1), (20, 2)))
        self.assertIsNone(a["error"])
        self.assertEqual((len(a["frames"]), a["width"], a["height"], a["params"][0]["name"]), (3, 200, 150, "Größe"))
        self.assertEqual(a["frames"], b["frames"])
        self.assertNotEqual(a["frames"], c["frames"])
        self.assertEqual(OF.run_of(code.replace("9, 1, 50))", "9, 1, 50)"), {}, 1, 1)["error"]["line"], 4)


class InTheStudio(unittest.TestCase):
    JS = (STATIC / "langs.js").read_text(encoding="utf-8")

    def test_examples(self):
        r = bridge.COMMANDS["sketch_examples"]({})
        for lang, n in (("hydra", 2), ("openscad", 3), ("openframeworks", 2)):
            self.assertGreaterEqual(len(r["more"][lang]), n)
            for ex in r["more"][lang]:
                self.assertFalse(ex["title"].startswith("//"), ex["name"])
        self.assertFalse([e for e in r["p5"] if "hydra" in e["name"]])

    def test_foreign_code_is_pinned_and_licensed(self):
        """GPL and AGPL programs are loaded by the user's browser, never shipped; everything shipped has its licence."""
        for url, sha in re.findall(r'\[CDN \+ "([^"]+)", "(\w+)"', self.JS):
            self.assertRegex(url, r"@\d+\.\d+\.\d+/")
            self.assertEqual(len(sha), 64)
        shipped = {p.name for p in (STATIC / "vendor").glob("*.js")}
        self.assertFalse([n for n in shipped if "hydra" in n or "openscad" in n])
        texts = "".join(p.read_text(encoding="utf-8") for p in (STATIC / "vendor").glob("*-LICENSE"))
        for name in shipped - {"codemirror.js"}:
            self.assertIn(name, texts)
        for f in re.findall(r'"(vendor/[\w.]+\.js)"', self.JS):
            self.assertTrue((STATIC / f).is_file(), f)

    def test_web_build_and_syntax(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import build_web
        files = build_web.python_files()
        for name in ("s01_vase.scad", "o01_wellenfeld.cpp", "h01_kaleidoskop.hydra.js"):
            self.assertIn("plotart/languages/examples/" + name, files)
        if shutil.which("node"):
            for name in ("langs.js", "figuren.js", "viewer3d.js"):
                r = subprocess.run(["node", "--check", str(STATIC / name)], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)

    def test_the_iframe_stays_closed(self):
        self.assertNotIn("allow-same-origin", self.JS)
        self.assertIn("crypto.subtle.digest", self.JS)


if __name__ == "__main__":
    unittest.main()
