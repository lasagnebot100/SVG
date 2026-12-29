"""Einrichtung und Python-Pakete (plotart/setup_check.py). winget selbst prüft desktop/test_app.py auf echtem Windows."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from plotart import desktop, setup_check as s

ROOT = Path(__file__).resolve().parent.parent


class Programs(unittest.TestCase):
    def test_every_program_is_described_and_checked(self):
        r = s.status()
        self.assertEqual({p["key"] for p in r["programs"]} | {"msys2"}, set(s.PROGRAMS))
        for p in r["programs"]:
            self.assertIn(p["state"], ("ok", "teil", "alt", "fehlt"))
            self.assertTrue(p["use"] and p["url"].startswith("https://"))
            self.assertFalse(p["install"] and sys.platform != "win32")
        json.dumps(r)

    def test_old_java_is_not_enough(self):
        with mock.patch("plotart.languages.kotlin.find_java", return_value=(None, 8)):
            r = s.check("java")
        self.assertEqual((r["state"], r["found"]), ("alt", "Java 8"))
        self.assertIn("oder neuer", r["note"])

    def test_r_without_its_packages(self):
        answer = mock.Mock(stdout="FEHLT ggplot2 aRtsy")
        with mock.patch("plotart.languages.r.find_rscript", return_value=r"C:\Program Files\R\R-4.6.1\bin\Rscript.exe"), \
                mock.patch.object(s, "_rscript", return_value=answer):
            r = s.check("r")
        self.assertEqual((r["state"], r["found"], r["missing"]), ("teil", "R 4.6.1", ["ggplot2", "aRtsy"]))

    def test_one_broken_check_does_not_hide_the_others(self):
        with mock.patch.dict(s.PROGRAMS["blender"], check=mock.Mock(side_effect=OSError("kaputt"))):
            self.assertIn("kaputt", s.check("blender")["note"])

    def test_only_known_programs_can_be_installed(self):
        for key in ("", "calc.exe", "java & calc", "openframeworks"):
            self.assertIn("error", s.run_command("setup_install", {"key": key}, ROOT))
        if sys.platform != "win32":
            self.assertIn("winget", s.run_command("setup_install", {"key": "java"}, ROOT)["error"])

    def test_graphics_says_when_the_processor_does_the_work(self):
        out = 'ERGEBNIS{"opengl": "NVIDIA GeForce RTX"}\nERGEBNIS{"opengl": "NVIDIA GeForce RTX", "webgpu": "Microsoft Basic Render Driver"}\n'
        with mock.patch.object(s.subprocess, "run", return_value=mock.Mock(stdout=out)):
            self.assertEqual([g["state"] for g in s.graphics()["graphics"]], ["ok", "teil"])
        with mock.patch.object(s.subprocess, "run", return_value=mock.Mock(stdout="")):      # driver crashed
            self.assertEqual([g["state"] for g in s.graphics()["graphics"]], ["fehlt", "fehlt"])


class Packages(unittest.TestCase):
    def names(self, query):
        return [i["name"] for i in s.search(query)["items"]]

    def test_search_by_name_purpose_and_typo(self):
        self.assertEqual(self.names("scipy")[0], "scipy")
        self.assertIn("osmnx", self.names("Karte"))
        self.assertEqual(self.names("sklearn")[0], "scikit-learn")            # not the placeholder of that name
        self.assertNotIn("sklearn", self.names("sklearn"))
        self.assertIn("numpy", self.names("nunpy"))
        self.assertEqual(self.names("x"), [])

    def test_catalog(self):
        known = {s.normal(n) for n in s.popular()}
        names = [n for _, group in s.CATALOG for n, *_ in group]
        self.assertEqual(len(names), len(set(names)))
        for n in names:
            self.assertRegex(n, f"^{s.NAME.pattern}$")
        self.assertGreater(len([n for n in names if s.normal(n) in known]), len(names) * .8)

    def test_what_the_sketch_needs(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "helfer.py").touch()
            need = s.needed("import math, helfer\nimport gibtesnicht_xy.teil\nfrom sklearn_fehlt import x\nfrom . import y", Path(tmp))
        self.assertEqual([(n["module"], n["known"]) for n in need], [("gibtesnicht_xy", False), ("sklearn_fehlt", False)])
        with mock.patch.object(s.importlib.util, "find_spec", return_value=None):
            self.assertEqual(s.needed("import cv2")[0], {"module": "cv2", "name": "opencv-python-headless", "known": True})
        self.assertEqual(s.needed("das ist (kein Python"), [])

    def test_strange_names_never_reach_the_internet(self):
        with mock.patch.object(s.urllib.request, "urlopen", side_effect=AssertionError):
            for bad in ("", "../x", "a b", "x?y", "-r datei"):
                with self.assertRaises(desktop.DesktopError):
                    s.info(bad)

    def test_only_files_for_this_python_fit(self):
        wheel = {"packagetype": "bdist_wheel", "filename": "x-1.0-py3-none-any.whl", "size": 5}
        try:
            import pip._vendor.packaging  # noqa: F401
        except ImportError:
            self.skipTest("kein pip")
        self.assertEqual(s._fitting([wheel], ">=3.8"), wheel)
        self.assertIsNone(s._fitting([wheel], "<3"))
        self.assertIsNone(s._fitting([{**wheel, "filename": "x-1.0-cp27-cp27m-win32.whl"}, {"packagetype": "sdist", "filename": "x.tar.gz"}], None))


if __name__ == "__main__":
    unittest.main()
