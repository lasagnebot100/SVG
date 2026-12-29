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

from plotart import web

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "plotart" / "static"
PAGES = ("studio.html", "generators.html", "nodes.js", "ui.js", "machines.js", "extras.js", "inputs.js", "course.js", "druck.js")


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
                           ("/generatoren", "text/html"), ("/thumbs/01_erste_schritte.webp", "image/webp")):
            status, got, body = self.get(path)
            self.assertEqual((status, got), (200, kind), path)
            self.assertTrue(body, path)
        for script in ("ui", "nodes", "machines"):
            self.assertEqual(self.get(f"/{script}.js")[0], 200)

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
        used = set(re.findall(r'(?<![\w.])\$\("([\w-]+)"\)', html + "".join(
            text(n) for n in ("machines.js", "extras.js", "inputs.js", "course.js", "druck.js"))))
        self.assertEqual(used - set(ids), set())

    def test_machines_start_only_after_a_confirmation(self):
        js = text("machines.js")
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


class WebBuild(unittest.TestCase):
    def test_browser_version_has_the_ui_files(self):
        sys.path.insert(0, str(ROOT / "tools"))
        self.addCleanup(sys.path.remove, str(ROOT / "tools"))
        import build_web
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            build_web.build(out, "https://example.invalid/")
            for name in ("studio.css", "ui.js", "machines.js", "extras.js", "extras.css", "inputs.js", "course.js", "druck.js", "druck.css",
                         "icons.svg", "LIZENZEN.txt", "thumbs/01_erste_schritte.webp"):
                self.assertTrue((out / name).is_file(), name)
            self.assertEqual(len(list((out / "fonts").glob("*.woff2"))), 3)


if __name__ == "__main__":
    unittest.main()
