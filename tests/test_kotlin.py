"""Kotlin im Studio: Java finden, Einrichtung, Importe, Fehler – und echte Läufe mit PLOTART_TEST_KOTLIN=1."""
import hashlib
import io
import os
import re
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from plotart import bridge, cli
from plotart.languages import kotlin as K

STILL = '''fun main() {
    val gart = Gart.of("probe", 120, 80)
    val g = gart.gartvas()
    val n = param("Anzahl", 5, 1, 20)
    val farbe = colorParam("Farbe", "#1f5fbf")
    val art = param("Art", "a", listOf("a", "b"))
    val an = param("An", true)
    g.canvas.clear(CssColors.white)
    repeat(n) { g.canvas.drawCircle(Random.nextFloat() * 120f, (Math.random() * 80).toFloat(), 9f, fillOf(farbe)) }
    println("$n $art $an ${(1..9).shuffled()}")
    gart.saveImage(g)
    gart.window().showImage(g)
}
'''


class OfflineTests(unittest.TestCase):
    """Without Java and without internet."""

    def _java(self, folder, version):
        home = Path(folder, f"jdk{version}")
        exe = home / "bin" / ("java.exe" if sys.platform == "win32" else "java")
        exe.parent.mkdir(parents=True)
        exe.write_text("", encoding="utf-8")
        (home / "release").write_text(f'JAVA_VERSION="{"1.8.0_40" if version == 8 else f"{version}.0.1"}"\n', encoding="utf-8")
        return str(exe)

    def test_find_java(self):
        with tempfile.TemporaryDirectory() as tmp:
            old, j21, j25 = (self._java(tmp, v) for v in (8, 21, 25))
            self.assertEqual([K._java_version(j) for j in (old, j21, j25)], [8, 21, 25])
            env = {"PLOTART_JAVA": "", "JAVA_HOME": ""}
            with mock.patch.dict(os.environ, env), mock.patch.object(K.shutil, "which", return_value=old):
                with mock.patch.object(K, "_java_candidates", return_value=[j21, j25]):
                    self.assertEqual(K.find_java(), (j25, 25))                 # Java 8 in PATH is too old
                    with mock.patch.dict(os.environ, {"PLOTART_JAVA": str(Path(j21).parent.parent)}):
                        self.assertEqual(K.find_java()[1], 21)                 # the chosen one wins
                with mock.patch.object(K, "_java_candidates", return_value=[]):
                    self.assertEqual(K.find_java(), (None, 8))
                    self.assertIn("Java 8", K.status()["message"])
                    with self.assertRaises(K.KotlinError) as cm:
                        K.run_kotlin("fun main() {}")
        self.assertIn("adoptium.net", str(cm.exception))

    def test_imports_keep_the_lines(self):
        src = "// Titel\n/* mehr\n Text */\nfun main() {}\n"
        out = K.add_imports(src)
        self.assertEqual(out.count("\n"), src.count("\n"))
        self.assertTrue(out.splitlines()[3].startswith("import plotart.*; import dev.oblac.gart.*"))
        self.assertTrue(out.splitlines()[3].endswith("fun main() {}"))
        out = K.add_imports("package kunst\n\nimport java.io.File\nfun main() {}\n")
        self.assertTrue(out.startswith("package kunst; import plotart.*"))
        own = "import dev.oblac.gart.Gart\nfun main() {}\n"
        self.assertEqual(K.add_imports(own), own)

    def test_download_checks_the_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, target = Path(tmp, "quelle"), Path(tmp, "ziel", "datei.jar")
            src.write_bytes(b"inhalt")
            K._fetch(src.as_uri(), hashlib.sha256(b"inhalt").hexdigest(), target)
            self.assertEqual(target.read_bytes(), b"inhalt")
            target.unlink()
            with self.assertRaises(K.KotlinError) as cm:
                K._fetch(src.as_uri(), "0" * 64, target)
            self.assertIn("Prüfsumme", str(cm.exception))
            self.assertEqual(list(target.parent.iterdir()), [])                # nothing half-finished is left
            with self.assertRaises(K.KotlinError) as cm:
                K._fetch(Path(tmp, "fehlt").as_uri(), "0" * 64, target, tries=1)
            self.assertIn("Internet", str(cm.exception))

    def test_bundled_gart(self):
        with zipfile.ZipFile(K.SRC / "gart-src.zip") as z:
            names = z.namelist()
        self.assertGreater(len(names), 300)
        for replaced in ("Window.kt", "media.kt", "io/params.kt", "video/VideoRecorder.kt"):
            self.assertNotIn(f"dev/oblac/gart/{replaced}", names)              # plotart brings its own version
        self.assertIn("BSD 2-Clause", (K.SRC / "GART-LICENSE").read_text(encoding="utf-8"))
        for system in K.SKIA_NATIVE:
            with mock.patch.object(K, "_target", return_value=system):
                files = K._downloads()
            self.assertTrue(all(u.startswith("https://") and re.fullmatch("[0-9a-f]{64}", h) for u, h in files.values()))

    def test_examples_listed(self):
        ex = bridge.dispatch("sketch_examples", {})["kotlin"]
        self.assertEqual(ex[0]["title"], "Kotlin: Kreise mit Reglern")
        self.assertTrue(all("param(" in e["source"] and "fun main()" in e["source"] for e in ex))

    def test_studio_and_web_build(self):
        studio = (Path(K.__file__).parent.parent / "static" / "studio.html").read_text(encoding="utf-8")
        self.assertIn('<option value="kotlin">', studio)
        self.assertIn('"kotlin_run"', studio)
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
        import build_web
        self.assertIn("plotart/languages/examples/k01_kreise.kt", build_web.python_files())

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp, "bild.kt")
            f.write_text("fun main() {}", encoding="utf-8")
            result = {"frames": [b"a", b"b"], "width": 5, "height": 4, "log": "hallo", "error": None, "ms": 10}
            with mock.patch.object(K, "run_kotlin", return_value=result) as run, redirect_stdout(io.StringIO()) as out:
                with self.assertRaises(SystemExit) as cm:
                    cli.main(["kotlin", str(f), "-s", "3", "-p", "Anzahl=7", "-o", tmp])
            self.assertEqual(cm.exception.code, 0)
            self.assertEqual(run.call_args.args[1:4], ({"Anzahl": "7"}, 3, None))
            self.assertEqual(len(list(Path(tmp, "bild_3").glob("bild_*.png"))), 2)
            self.assertIn("hallo", out.getvalue())
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
                cli.main(["kotlin", str(Path(tmp, "fehlt.kt"))])
            self.assertEqual(cm.exception.code, 1)


@unittest.skipUnless(os.environ.get("PLOTART_TEST_KOTLIN"), "echtes Kotlin nur mit PLOTART_TEST_KOTLIN=1 (lädt rund 75 MB)")
class RealTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        K.shutdown()

    def test_still_seed_and_params(self):
        a = K.run_kotlin(STILL, seed=3)
        self.assertIsNone(a["error"], a["error"])
        self.assertEqual((len(a["frames"]), a["width"], a["height"]), (1, 120, 80))  # saved and shown = one picture
        specs = {p["name"]: p for p in a["params"]}
        self.assertEqual((specs["Anzahl"]["min"], specs["Anzahl"]["max"], specs["Anzahl"]["default"]), (1, 20, 5))
        self.assertEqual([specs[n]["kind"] for n in ("Farbe", "Art", "An")], ["color", "choice", "bool"])
        self.assertIs(specs["An"]["default"], True)
        total = "fun main() { var s = 0L; repeat(200000) { s += Random.nextInt(9) }; println(s) }"
        sums = set()
        for _ in range(8):                                                          # also once the JVM has optimised the code
            sums.add(K.run_kotlin(total, seed=5)["log"])
        self.assertEqual(len(sums), 1, sums)
        b = K.run_kotlin(STILL, seed=3)
        self.assertEqual((a["frames"], a["log"]), (b["frames"], b["log"]))           # same seed, same picture
        self.assertNotEqual(K.run_kotlin(STILL, seed=4)["frames"], a["frames"])
        c = K.run_kotlin(STILL, {"Anzahl": 9, "Farbe": "#ff0000", "Art": "b", "An": False}, seed=3)
        self.assertTrue(c["log"].startswith("9 b false"), c["log"])

    def test_animation_and_knobs_of_gart(self):
        src = '''package kunst
import dev.oblac.gart.*
import dev.oblac.gart.gfx.*
import dev.oblac.gart.io.*
fun main() {
    val gart = Gart.of("lauf", 60, 40, 25)
    val r = pf("radius", 5f, 1f..9f)
    println(pi("seed", 42))
    val m = gart.movie()
    m.record(gart.window()).show { c, d, f ->
        c.clear(-1)
        c.drawCircle(f.frame * 5f, 20f, r, fillOfRed())
        f.onFrame(4) { println("vier") }
    }.onKey { println(it) }
}
'''
        r = K.run_kotlin(src, frames=6, seed=11)
        self.assertIsNone(r["error"], r["error"])
        self.assertEqual((len(r["frames"]), len(set(r["frames"])), r["fps"]), (6, 6, 25))
        self.assertIn("11", r["log"].splitlines())
        self.assertIn("vier", r["log"])
        self.assertEqual([(p["name"], p["min"], p["max"]) for p in r["params"]], [("radius", 1, 9)])

    def test_working_folder_stays_untouched(self):
        # File("").deleteRecursively() empties the current folder since Java 25
        old = os.getcwd()
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "ordner").mkdir()
            Path(tmp, "ordner", "wichtig.txt").write_text("bleibt", encoding="utf-8")
            os.chdir(tmp)
            try:
                K.shutdown()
                for i in range(3):                                                     # a changed piece removes the old classes
                    r = K.run_kotlin(f"fun main() {{ println({i}); println(java.io.File(\"\").absolutePath) }}")
                    self.assertNotIn(os.path.realpath(tmp), os.path.realpath(r["log"].splitlines()[1]))
                self.assertEqual(Path(tmp, "ordner", "wichtig.txt").read_text(encoding="utf-8"), "bleibt")
                self.assertEqual(len(list(Path(tmp).iterdir())), 1)
            finally:
                os.chdir(old)

    def test_errors(self):
        self.assertEqual(K.run_kotlin("fun main() {\n  val a = 1\n  foo(a)\n}\n")["error"]["line"], 3)
        r = K.run_kotlin("fun main() {\n  val a = intArrayOf(1)\n  println(\"vorher\")\n  a[3] = 2\n}\n")
        self.assertEqual((r["error"]["line"], r["log"]), (4, "vorher"))
        self.assertIn("main()", K.run_kotlin("val x = 3")["error"]["message"])
        self.assertIn("kein Bild", K.run_kotlin("fun main() {}")["error"]["message"])
        self.assertIn("Abgebrochen", K.run_kotlin("fun main() { while (true) {} }", timeout=4)["error"]["message"])
        self.assertIn("beendet", K.run_kotlin("fun main() { kotlin.system.exitProcess(1) }")["error"]["message"])
        self.assertIsNone(K.run_kotlin(STILL)["error"])                                # and it goes on

    def test_examples(self):
        for e in bridge.dispatch("sketch_examples", {})["kotlin"]:
            with self.subTest(e["name"]):
                r = K.run_kotlin(e["source"], seed=2, frames=3)
                self.assertIsNone(r["error"], r["error"])
                self.assertEqual(len(r["frames"]), 3 if "animation" in e["name"] else 1)


if __name__ == "__main__":
    unittest.main()
