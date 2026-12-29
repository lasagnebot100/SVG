"""Studio-Oberfläche: alle Dateien werden ausgeliefert, verpackt und passen zusammen."""
import re
import sys
import tempfile
import threading
import tomllib
import unittest
import urllib.error
import urllib.request
from fnmatch import fnmatch
from http.server import ThreadingHTTPServer
from pathlib import Path

from plotart import bridge, changelog, web

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "plotart" / "static"
PAGES = ("studio.html", "generators.html", *sorted(p.name for p in STATIC.glob("*.js")))
SCRIPTS = PAGES[2:]
STUDIO = [name for name in SCRIPTS if not name.startswith("lernen")]       # lernen.js belongs to the page lernen.html


def text(name):
    return (STATIC / name).read_text(encoding="utf-8")


class Served(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        web.Handler.token = None
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), web.Handler)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def get(self, path):
        try:
            with urllib.request.urlopen(self.base + path, timeout=20) as r:
                return r.status, r.headers.get_content_type(), r.read()
        except urllib.error.HTTPError as e:
            with e:
                return e.code, "", b""

    def test_static_files(self):
        for path, kind in (("/", "text/html"), ("/studio.css", "text/css"), ("/icons.svg", "image/svg+xml"),
                           ("/generatoren", "text/html"), ("/lernen", "text/html"), ("/kurse.json", "application/json"),
                           ("/fehler.json", "application/json"), ("/kurse/plotter.webp", "image/webp"), ("/thumbs/01_erste_schritte.webp", "image/webp")):
            status, got, body = self.get(path)
            self.assertEqual((status, got), (200, kind), path)
            self.assertTrue(body, path)
        for script in SCRIPTS:
            self.assertEqual(self.get("/" + script)[0], 200)

    def test_fonts_of_the_stylesheets(self):
        for name in ("studio.css", "generators.html"):
            for font in re.findall(r'url\("(fonts/[^"]+)"\)', text(name)):
                self.assertEqual(self.get("/" + font)[0], 200, font)

    def test_thumbs_stay_in_their_folder(self):
        for path in ("/thumbs/../studio.html", "/thumbs/..%2Fstudio.html", "/thumbs/%2e%2e%2f%2e%2e%2fweb.py",
                     "/thumbs/", "/thumbs/gibt_es_nicht.webp"):
            self.assertEqual(self.get(path)[0], 404, path)


class Consistency(unittest.TestCase):
    def test_every_icon_exists(self):
        have = set(re.findall(r'id="([\w-]+)"', text("icons.svg")))
        used = set()
        for name in PAGES:
            used |= set(re.findall(r"icons\.svg#([\w-]+)", text(name)))
            used |= set(re.findall(r'\bicon: "([\w-]+)"', text(name)))
            used |= set(re.findall(r'setIcon\([^,]+, "([\w-]+)"\)', text(name)))
        self.assertGreater(len(used), 30)
        self.assertEqual(used - have, set())

    def test_ids_used_in_the_script_exist(self):
        html = text("studio.html")
        ids = re.findall(r'\bid="([\w-]+)"', html)
        self.assertEqual(len(ids), len(set(ids)), "doppelte id")
        used = set(re.findall(r'(?<![\w.])\$\("([\w-]+)"\)', html + "".join(map(text, STUDIO))))
        made = re.findall(r'(?:\bid=|\.id = )"([\w-]+)"', "".join(map(text, STUDIO)))      # built by the scripts themselves
        self.assertEqual(used - set(ids) - set(made), set())

    def test_ids_of_the_course_page_exist(self):
        html, js = text("lernen.html"), text("lernen.js") + text("fehler.js")
        have = set(re.findall(r'\bid="([\w-]+)"', html + js))
        self.assertEqual(set(re.findall(r'(?<![\w.])\$\("([\w-]+)"\)', text("lernen.js"))) - have, set())

    def test_areas_and_hints_fit_the_page(self):
        html, frame, hints = text("studio.html"), text("rahmen.js"), text("hinttexts.js")
        names = dict(re.findall(r'(\w+): (?:"(\w+)"|null)', re.search(r"const NAMES = \{(.*?)\};", frame)[1]))
        for target in re.findall(r'data-go="([\w-]+)', html):
            self.assertIn(target, names)
        for box in filter(None, names.values()):
            self.assertIn(f'class="area" id="{box}"', html)
        ids, texts = set(re.findall(r'\bid="([\w-]+)"', html)), re.findall(r"""^\s*(?:"([^"]+)"|'([^']+)'): "((?:[^"\\]|\\.)*)",""", hints, re.M)
        self.assertGreater(len(texts), 150)
        for key, other, line in texts:
            for name in re.findall(r"#([\w-]+)", key + other):
                self.assertIn(name, ids, "Erklärung für etwas, das es nicht gibt")
            self.assertRegex(line, r"^.{1,48}?: .{8,}")          # „Name: Erklärung“
        self.assertEqual(len(texts), len({k + o for k, o, _ in texts}))

    def test_no_function_is_defined_twice(self):
        """Classic scripts share one namespace: a second definition silently replaces the first."""
        names = re.findall(r"^(?:async )?function (\w+)", "\n".join(map(text, ("studio.html", *SCRIPTS))), re.M)
        self.assertEqual({n for n in names if names.count(n) > 1}, set())

    def test_machines_start_only_after_a_confirmation(self):
        js = text("plotter.js")
        self.assertNotIn("plot_start", "".join(text(p) for p in PAGES if p != "plotter.js"))
        self.assertEqual(js.count('"plot_start"'), 1)
        self.assertLess(js.index("if (!yes)"), js.index('"plot_start"'))

    def test_thumbnails_match_the_examples(self):
        """No leftovers; a missing picture is fine, the gallery then renders it itself."""
        thumbs = {p.stem for p in (STATIC / "thumbs").glob("*.webp")}
        examples = {p.stem for p in (ROOT / "plotart/sketch/examples").glob("[0-9]*.py")}
        self.assertEqual(thumbs - examples, set())
        self.assertGreaterEqual(len(thumbs), 138)

    def test_package_contains_everything(self):
        with open(ROOT / "pyproject.toml", "rb") as f:
            patterns = tomllib.load(f)["tool"]["setuptools"]["package-data"]["plotart"]
        for path in STATIC.rglob("*"):
            rel = path.relative_to(ROOT / "plotart").as_posix()
            if path.is_file() and "/." not in rel:
                self.assertTrue(any(fnmatch(rel, p) for p in patterns), rel)


class News(unittest.TestCase):
    """„Was ist neu“: one source for Studio, GitHub and version number."""

    def test_newest_entry_is_the_installed_version(self):
        import plotart
        r = bridge.dispatch("changelog", {})
        self.assertEqual(r["version"], plotart.__version__)
        self.assertEqual(r["releases"][0]["version"], plotart.__version__)
        numbers = [tuple(map(int, v["version"].split("."))) for v in r["releases"]]
        self.assertEqual(numbers, sorted(set(numbers), reverse=True))
        for v in r["releases"]:
            self.assertTrue(v["groups"] and all(g["items"] for g in v["groups"]), v["version"])

    def test_waiting_notes_can_be_read(self):
        for path in (ROOT / "docs/neu").glob("*.md"):
            if path.name != "LIESMICH.md":
                self.assertTrue(changelog.read_items(path.read_text(encoding="utf-8"), path.name), path.name)

    def test_release_collects_the_notes(self):
        import datetime
        import shutil
        sys.path.insert(0, str(ROOT / "tools"))
        self.addCleanup(sys.path.remove, str(ROOT / "tools"))
        import release
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "plotart").mkdir()
            (root / "docs/neu").mkdir(parents=True)
            for name in ("CHANGELOG.md", "__init__.py"):
                shutil.copy(ROOT / "plotart" / name, root / "plotart" / name)
            with self.assertRaises(SystemExit):                      # nothing described yet
                release.release("99.0.0", "Test", root)
            (root / "docs/neu/a.md").write_text("### Behoben\n- **A:** geht\n", encoding="utf-8")
            (root / "docs/neu/b.md").write_text("### Neu\n- **B:** „neu“\n", encoding="utf-8")
            with self.assertRaises(SystemExit):                      # not higher than the last one
                release.release("1.0.0", "Test", root)
            release.release("99.0.0", "Test", root, datetime.date(2027, 1, 5))
            top = changelog.releases((root / "plotart/CHANGELOG.md").read_text(encoding="utf-8"))[0]
            self.assertEqual((top["version"], top["title"], top["date"]), ("99.0.0", "Test", "5. Jänner 2027"))
            self.assertEqual([g["kind"] for g in top["groups"]], ["Neu", "Behoben"])
            self.assertIn('__version__ = "99.0.0"', (root / "plotart/__init__.py").read_text(encoding="utf-8"))
            self.assertEqual(list((root / "docs/neu").glob("*.md")), [])


class WebBuild(unittest.TestCase):
    def test_browser_version_has_the_ui_files(self):
        sys.path.insert(0, str(ROOT / "tools"))
        self.addCleanup(sys.path.remove, str(ROOT / "tools"))
        import build_web
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            build_web.build(out, "https://example.invalid/")
            for name in ("icons.svg", "LIZENZEN.txt", "thumbs/01_erste_schritte.webp", *SCRIPTS, *(p.name for p in STATIC.glob("*.css"))):
                self.assertTrue((out / name).is_file(), name)
            self.assertIn("plotart/CHANGELOG.md", build_web.python_files())
            self.assertEqual(len(list((out / "fonts").glob("*.woff2"))), 3)


if __name__ == "__main__":
    unittest.main()
