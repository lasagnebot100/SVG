"""Windows-App, soweit sie ohne Windows prüfbar ist: Nachrichten, Ordner, Updates. Die fertige App prüft desktop/test_app.py."""
import hashlib
import http.server
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

from plotart import desktop

ROOT = Path(__file__).resolve().parent.parent
SETUP = b"MZ" + bytes(range(256)) * 2000


class GitHub(http.server.BaseHTTPRequestHandler):
    """Antwortet wie api.github.com/…/releases/latest."""
    tag, digest, asset, status = "v99.0.0", "sha256:" + hashlib.sha256(SETUP).hexdigest(), "plotart-setup.exe", 200

    def log_message(self, *a):
        pass

    def do_GET(self):
        body = SETUP
        if self.path != "/setup":
            a = {"name": self.asset, "size": len(SETUP), "digest": self.digest,
                 "browser_download_url": f"http://127.0.0.1:{self.server.server_address[1]}/setup"}
            body = json.dumps({"tag_name": self.tag, "name": "99.0.0 – Prüfung", "assets": [a] if self.asset else []}).encode()
        self.send_response(self.status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.github = type("GitHub", (GitHub,), {})
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), self.github)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.env = {"PLOTART_APP_DATA": str(self.tmp / "daten"), "PLOTART_APP_DOCUMENTS": str(self.tmp / "dokumente"),
                    "PLOTART_UPDATE_URL": f"http://127.0.0.1:{srv.server_address[1]}/latest"}
        p = mock.patch.dict(os.environ, self.env)
        p.start()
        self.addCleanup(p.stop)


class Updates(Case):
    def test_newer_version_is_found_and_loaded(self):
        r = desktop.check_update()
        self.assertTrue(r["newer"])
        self.assertEqual(r["latest"], "99.0.0")
        self.assertEqual(desktop.load_update(), {"version": "99.0.0"})
        self.assertEqual(desktop.setup_file().read_bytes(), SETUP)

    def test_only_higher_numbers_with_an_installer_count(self):
        for tag, asset in (("v1.0.0", "plotart-setup.exe"), ("v99.0.0", None), ("v99.0.0", "notizen.txt"), ("unsinn", "plotart-setup.exe")):
            self.github.tag, self.github.asset = tag, asset
            self.assertFalse(desktop.check_update()["newer"], (tag, asset))
            with self.assertRaisesRegex(desktop.DesktopError, "neuesten Stand"):
                desktop.load_update()

    def test_damaged_or_unproven_download_is_never_installed(self):
        for digest, message in (("sha256:" + "0" * 64, "beschädigt"), (None, "Prüfsumme"), ("md5:abc", "Prüfsumme")):
            self.github.digest = digest
            with self.assertRaisesRegex(desktop.DesktopError, message):
                desktop.load_update()
            self.assertFalse(desktop.setup_file().exists())
            self.assertFalse(desktop.setup_file().with_suffix(".part").exists())

    def test_errors_are_explained(self):
        self.github.status = 404
        self.assertFalse(desktop.check_update()["newer"])
        self.github.status = 403
        with self.assertRaisesRegex(desktop.DesktopError, "in einer Stunde"):
            desktop.check_update()
        with mock.patch.dict(os.environ, {"PLOTART_UPDATE_URL": "http://127.0.0.1:9/"}), \
                self.assertRaisesRegex(desktop.DesktopError, "Internet"):
            desktop.check_update()


class Folders(Case):
    def test_choose_and_fall_back(self):
        self.assertEqual(desktop.sketch_dir(), self.tmp / "dokumente/skizzen")
        clone = self.tmp / "SVG"
        (clone / "skizzen").mkdir(parents=True)
        desktop.choose_folder(str(clone))
        self.assertEqual(desktop.sketch_dir(), clone / "skizzen")
        (clone / "skizzen").rmdir()
        self.assertEqual(desktop.sketch_dir(), self.tmp / "dokumente/skizzen")
        for bad in ("", str(self.tmp / "fehlt")):
            with self.assertRaises(desktop.DesktopError):
                desktop.choose_folder(bad)

    def test_only_project_files_are_handed_over(self):
        box = desktop.Opened()
        for name in ("a.plotart", "geheim.txt"):
            (self.tmp / name).write_bytes(b"x")
            box.add(str(self.tmp / name))
        box.add(str(self.tmp / "fehlt.plotart"))
        self.assertEqual(box.take()["name"], "a.plotart")
        self.assertIsNone(box.take()["name"])

    def test_package_names(self):
        for bad in ("", "--index-url=http://x", "a b", "https://x/y.whl", "../x", "x; rm"):
            with self.assertRaisesRegex(desktop.DesktopError, "nur den Namen"), mock.patch("subprocess.run") as run:
                desktop.add_package(bad)
            run.assert_not_called()


class Program(Case):
    """The real process, as plotart.exe starts it."""

    def setUp(self):
        super().setUp()
        env = {k: v for k, v in os.environ.items() if k != "PLOTART_OUTPUT"} | {"PYTHONPATH": str(ROOT), "PYTHONUTF8": "1"}
        self.p = subprocess.Popen([sys.executable, "-u", "-m", "plotart.desktop"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  text=True, encoding="utf-8", env=env, cwd=self.tmp)
        self.addCleanup(self.p.stdout.close)
        self.addCleanup(self.p.kill)
        for line in self.p.stdout:
            if m := re.match(r'\{"plotart": "ready", "url": "(http://[^"]+)"\}', line):
                self.url = m[1]
                break

    def call(self, cmd, body=None, ok=True):
        req = urllib.request.Request(self.url + "api/" + cmd, json.dumps(body or {}).encode())
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as exc:
            with exc:
                answer = json.load(exc)
                self.assertFalse(ok, answer)
                return answer

    def tell(self, line):
        self.p.stdin.write(line + "\n")
        self.p.stdin.flush()

    def test_start_open_quit(self):
        info = self.call("desktop_info")
        self.assertTrue(info["app"])
        self.assertEqual(Path(info["skizzen"]), self.tmp / "dokumente/skizzen")
        self.assertEqual(Path(info["exporte"]), self.tmp / "dokumente/output")
        self.assertIn("<svg", self.call("sketch_run", {"source": "size(50, 50)\ncircle(25, 25, 9)"})["svg"])
        project = self.tmp / "Übung 1.plotart"
        project.write_bytes(b"zip")
        self.tell(f"open {project}")
        for _ in range(50):
            if (r := self.call("desktop_opened"))["name"]:
                break
            threading.Event().wait(0.1)
        self.assertEqual(r["name"], "Übung 1.plotart")
        self.assertTrue(self.call("desktop_update_check")["newer"])
        # a new package folder is seen without a restart
        folder = self.tmp / "daten/pakete" / f"{sys.version_info[0]}.{sys.version_info[1]}"
        (folder / "eigenes_paket").mkdir(parents=True)
        (folder / "eigenes_paket/__init__.py").write_text("wert = 7")
        self.assertTrue(self.call("desktop_packages_reload")["ok"])
        r = self.call("sketch_run", {"source": "import eigenes_paket\nsize(50, 50)\nprint(eigenes_paket.wert)"})
        self.assertIn("7", r["log"])
        r = self.call("sketch_run", {"source": "import gibt_es_nicht"})
        self.assertIn("Python-Paket hinzufügen", json.dumps(r, ensure_ascii=False))
        self.tell("quit")
        self.assertEqual(self.p.wait(15), 0)
        self.p.stdin.close()

    def test_ends_with_the_window(self):
        self.p.stdin.close()                       # plotart.exe is gone, whatever the reason
        self.assertEqual(self.p.wait(15), 0)


class NotTheApp(unittest.TestCase):
    def test_commands_do_nothing_in_the_browser_version(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("PLOTART_APP", None)
            self.assertEqual(desktop.run_command("desktop_info", {}, None), {"app": False})
            for cmd in ("desktop_update_load", "desktop_package_add", "desktop_show", "desktop_opened"):
                self.assertIsNone(desktop.run_command(cmd, {"name": "scipy"}, None))


class Sources(unittest.TestCase):
    def test_words_between_page_and_window_match(self):
        js = (ROOT / "plotart/static/desktop.js").read_text(encoding="utf-8")
        cs = (ROOT / "desktop/host/Windows.cs").read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r'send\("(\w+)"\)', js)), set(re.findall(r'word == "(\w+)"', cs)))
        self.assertIn('PostWebMessageAsString("close")', cs)
        self.assertIn('e.data === "close"', js)

    def test_update_file_has_the_same_name_everywhere(self):
        cs = (ROOT / "desktop/host/Windows.cs").read_text(encoding="utf-8")
        iss = (ROOT / "desktop/plotart.iss").read_text(encoding="utf-8-sig")
        self.assertIn('"update", "plotart-setup.exe"', cs)
        self.assertIn("OutputBaseFilename=plotart-setup", iss)
        self.assertTrue(desktop.SETUP.fullmatch("plotart-setup.exe"))
        self.assertIn("CheckForMutexes('plotart-app')", iss)


if __name__ == "__main__":
    unittest.main()
