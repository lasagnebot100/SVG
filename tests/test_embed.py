"""Einbetten: Web-Seite im iframe, Schnipsel, React-Komponente und Startprojekt (npm-Build mit PLOTART_TEST_REACT=1)."""
import base64
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from plotart import bridge, cli, embed
from plotart.sketch.export3d import read_glb
from plotart.viewer import build_viewer, package_files

STILL = '"""Fläche & <Linie>"""\nsize(300, 200)\nn = param("Anzahl", 5, 1, 20)\nfor i in range(n):\n    circle(random(300), 100, 20)\n'
ANIM = 'size(100, 100)\ndef draw():\n    background(255)\n    circle(t * 100, 50, 10)\n'
SOLID = '"""Würfel"""\nsize(200, 200)\ntranslate(100, 100)\nbox(40)\n'


def _has_pillow():
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False


class PackageTests(unittest.TestCase):
    def test_embed_package(self):
        files = embed.build_embed(STILL, 3, {"Anzahl": 7})
        self.assertLessEqual({"werk.html", "einbetten.html", "PlotartWerk.jsx", "PlotartWerk.d.ts"}, set(files))
        self.assertNotIn("modell.glb", files)
        page = files["werk.html"].decode("utf-8")
        self.assertIn('{ seed: 3, params: {"Anzahl": 7} }', page)
        self.assertRegex(page, r'const POSTER = "data:image/(webp|svg\+xml);base64,')
        copy = files["einbetten.html"].decode("utf-8")
        self.assertNotIn("%%", copy)
        self.assertIn("Fläche &amp; &lt;Linie&gt; einbetten", copy)
        data = json.loads(re.search(r"const DATA = (.*);\n", copy).group(1))
        self.assertIn("aspect-ratio: 300 / 200", data["iframe"])
        for key in ("iframe", "click"):                      # the copy page replaces exactly this
            self.assertIn("%URL%?embed=1", data[key])
        self.assertIn('"%URL%"', data["react"])

    def test_snippets_escape(self):
        s = embed.iframe_snippet('A "B" <c>', 100, 50, "https://x.at/w.html?a=1", click=True)
        self.assertIn('src="https://x.at/w.html?a=1&amp;embed=1&amp;controls=1&amp;start=click"', s)
        self.assertIn('title="A &quot;B&quot; &lt;c&gt;"', s)
        self.assertNotIn("allow-same-origin", s)             # the artwork stays isolated from the website
        self.assertIn('title={"A \\"B\\" <c>"}', embed.react_snippet('A "B" <c>', 1, 1))

    @unittest.skipUnless(_has_pillow(), "braucht Pillow")
    def test_poster(self):
        from PIL import Image
        for src in (STILL, ANIM):
            ext, data = embed.poster(src)
            self.assertEqual(ext, "webp")
            self.assertEqual(max(Image.open(io.BytesIO(data)).size), embed.POSTER_PX)

    def test_poster_without_pillow(self):
        with mock.patch.dict("sys.modules", {"PIL": None, "cairosvg": None}):
            self.assertEqual(embed.poster(STILL)[0], "svg")
            self.assertIsNone(embed.poster(ANIM))

    def test_react_project(self):
        files = embed.build_react_project(SOLID, 4)
        for name in ("package.json", ".gitignore", "README.md", "src/App.jsx", "src/PlotartWerk.jsx",
                     "src/three/Szene.jsx", "public/werk.html"):
            self.assertIn(name, files)
        self.assertTrue(read_glb(files["public/modell.glb"])["meshes"])
        info = json.loads(files["src/werk.json"])
        self.assertEqual((info["title"], info["seed"], info["ratio"], info["model"]), ("Würfel", 4, "200 / 200", "modell.glb"))
        self.assertIn("<title>Würfel</title>", files["index.html"].decode("utf-8"))
        flat = embed.build_react_project(STILL)
        self.assertNotIn("public/modell.glb", flat)
        self.assertIsNone(json.loads(flat["src/werk.json"])["model"])

    def test_errors(self):
        with self.assertRaisesRegex(embed.EmbedError, "Zeile 2"):
            embed.build_embed("size(10, 10)\nfehlt()")
        self.assertIn("Zeile 2", bridge.dispatch("embed_package", {"source": "size(10, 10)\nfehlt()"})["error"])

    def test_bridge_zip(self):
        self.assertIn("embed_package", bridge.USER_CODE_COMMANDS)
        for react, name, inside in ((False, "wuerfel_einbetten", "werk.html"), (True, "wuerfel_react", "public/werk.html")):
            r = bridge.dispatch("embed_package", {"source": SOLID, "seed": 2, "react": react})
            self.assertEqual(r["name"], name)
            with zipfile.ZipFile(io.BytesIO(base64.b64decode(r["zip_base64"]))) as z:
                self.assertIn(f"{name}/{inside}", z.namelist())


class PageTests(unittest.TestCase):
    def test_component_and_page_speak_the_same_language(self):
        page = build_viewer(STILL)
        component = (embed.HERE / "component" / "PlotartWerk.jsx").read_text(encoding="utf-8")
        incoming = set(re.findall(r"^  (?:async )?(\w+)\(.*\) \{", re.search(r"const IN = \{\n(.*?)\n\};", page, re.S).group(1), re.M))
        self.assertEqual(incoming, {"set", "random", "reset", "pause", "play", "image"})
        self.assertEqual(set(re.findall(r'send\("(\w+)"', component)), incoming)
        self.assertLessEqual(set(re.findall(r'kind === "(\w+)"', component)), set(re.findall(r'tell\("(\w+)"', page)))

    def test_only_the_surrounding_page_is_heard(self):
        page = build_viewer(STILL)
        self.assertIn("e.source !== window.parent", page)
        self.assertNotIn('<link href="https://fonts', page)       # fonts are added by script, not in the embed view
        self.assertFalse(any("/embed/" in f for f in package_files()))

    def test_browser_studio_has_the_templates(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("build_web", Path(__file__).parent.parent / "tools" / "build_web.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertIn("plotart/embed/react/src/three/Szene.jsx", mod.python_files())


class CliTests(unittest.TestCase):
    def _run(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err), self.assertRaises(SystemExit) as cm:
            cli.main(list(argv))
        return cm.exception.code, out.getvalue(), err.getvalue()

    def test_sketch_embed(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, _ = self._run("sketch", "44", "--embed", "--no-svg", "--url", "https://x.at/w.html", "-o", tmp)
            self.assertEqual(code, 0)
            folder = Path(tmp, "44_muster_truchet_1_einbetten")
            self.assertTrue((folder / "werk.html").is_file())
            self.assertIn("https://x.at/w.html", (folder / "einbetten.html").read_text(encoding="utf-8"))
            self.assertIn("einbetten.html", out)

    def test_react_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp, "neu")
            self.assertEqual(self._run("react", "25", "-o", str(target))[0], 0)
            (target / "src" / "App.jsx").write_text("meins", encoding="utf-8")
            code, _, err = self._run("react", "25", "-o", str(target))
            self.assertEqual(code, 1)
            self.assertIn("gibt es schon", err)
            self.assertEqual((target / "src" / "App.jsx").read_text(encoding="utf-8"), "meins")


@unittest.skipUnless(os.environ.get("PLOTART_TEST_REACT") == "1", "PLOTART_TEST_REACT=1 baut das Startprojekt mit npm")
class NpmTests(unittest.TestCase):
    def test_build(self):
        npm = shutil.which("npm")
        self.assertIsNotNone(npm, "npm fehlt")
        with tempfile.TemporaryDirectory() as tmp:
            embed.write_files(embed.build_react_project(SOLID), tmp)
            for cmd in (["install", "--no-audit", "--no-fund"], ["run", "build"]):
                r = subprocess.run([npm, *cmd], cwd=tmp, capture_output=True, text=True, encoding="utf-8", timeout=300)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertTrue(Path(tmp, "dist", "index.html").is_file())
            self.assertTrue(Path(tmp, "dist", "werk.html").is_file())


if __name__ == "__main__":
    unittest.main()
