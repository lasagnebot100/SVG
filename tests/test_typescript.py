"""TypeScript und Three.js im Studio: Pakete, Lizenzen, Beispiele, Übersetzen und Typprüfung (mit Node, falls vorhanden)."""
import gzip
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from plotart import bridge, project, web
from plotart.sketch import recipe, run_sketch

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "plotart/static"
IMPORT = re.compile(r'\bfrom\s+"([^"]+)"')


def pack(name):
    return json.loads(gzip.decompress((STATIC / "vendor" / name).read_bytes()))


class Packages(unittest.TestCase):
    def test_everything_works_without_internet(self):
        three = pack("three.pack")
        names = set(three)
        for name, code in three.items():
            for need in re.findall(r'\b(?:from|import)\s*"(three(?:/[^"]*)?|https?:[^"]*)"', code):
                self.assertIn(need, names, name)                         # no CDN, nothing left out
        for name in ("controls/OrbitControls", "postprocessing/UnrealBloomPass", "loaders/GLTFLoader", "exporters/GLTFExporter"):
            self.assertIn(f"three/addons/{name}.js", names)
        ts = pack("typescript.pack")
        self.assertTrue(ts["version"].startswith("6."), "TypeScript 7 läuft nicht im Browser")
        self.assertIn("wurde nicht gefunden", ts["de"])
        self.assertIn("/lib/lib.dom.d.ts", pack("types.pack"))
        for name in ("three", "types", "typescript"):
            self.assertIn(f"/vendor/{name}.pack", web.FILES)

    def test_licences(self):
        text = (STATIC / "vendor/TYPESCRIPT-THREE-LICENSE").read_text(encoding="utf-8")
        for word in ("three.js authors", "Microsoft Corporation", "Apache License", "opentype.js", "three.pack", "types.pack", "typescript.pack"):
            self.assertIn(word, text)
        for name in ("three", "typescript"):
            self.assertIn(pack(f"{name}.pack")["version"], text)


class Studio(unittest.TestCase):
    def test_examples(self):
        r = bridge.COMMANDS["sketch_examples"]({})
        three = pack("three.pack")
        for lang, prefix, n in (("typescript", "TypeScript:", 3), ("three", "Three.js:", 4)):
            self.assertGreaterEqual(len(r["more"][lang]), n)
            for ex in r["more"][lang]:
                self.assertTrue(ex["title"].startswith(prefix), ex["name"])
                self.assertIn("plotart.param(", ex["source"])
                for name in IMPORT.findall(ex["source"]):
                    self.assertIn(name, three)
        self.assertFalse([e for e in r["p5"] if "three" in e["name"]])

    def test_known_everywhere(self):
        for lang in ("typescript", "three"):
            self.assertIn(lang, recipe.LANGS)
            self.assertIn(lang, project.SUFFIXES)
            for name in ("ui.js", "extras.js", "studio.css"):
                self.assertIn(lang, (STATIC / name).read_text(encoding="utf-8"), name)

    def test_the_iframe_stays_closed(self):
        self.assertNotIn("allow-same-origin", (STATIC / "tslang.js").read_text(encoding="utf-8"))

    def test_web_build(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import build_web
        files = build_web.python_files()
        self.assertIn("plotart/languages/examples/ts01_faltenwurf.ts", files)
        self.assertIn("plotart/languages/examples/t01_wellenfeld.three.js", files)
        with tempfile.TemporaryDirectory() as tmp:
            build_web.build(Path(tmp), "https://example.org/")
            for name in ("tslang.js", "ts-worker.js", "vendor/three.pack", "vendor/types.pack", "vendor/typescript.pack"):
                self.assertTrue((Path(tmp) / name).is_file(), name)

    def test_transferred_scene(self):
        """What „Nach plotart“ writes: the camera sits in the origin and looks along -z."""
        off = "OFF\n4 1 0\n-1 -1 5\n1 -1 5\n1 1 5\n-1 1 5\n4 3 2 1 0 255 0 0\n"
        r = run_sketch(f'size(200, 200)\nm = load_mesh("""{off}""", center=False, up="y")\nperspective(radians(40), 0.1)\n'
                       "camera(0, 0, 0, 0, 0, -1)\nmesh(m[0], m[1], False, m.colors, in_order=True)\n", {}, 1)
        self.assertIsNone(r["error"], r["error"])
        near_first = ('size(200, 200)\nno_stroke()\nperspective(radians(40), 0.1)\ncamera(0, 0, 0, 0, 0, -1)\n'
                      'p = [(-1, -1, -5), (1, -1, -5), (1, 1, -5), (-1, 1, -5), (-1, -1, -9), (1, -1, -9), (1, 1, -9), (-1, 1, -9)]\n'
                      'mesh(p, [(0, 1, 2, 3), (4, 5, 6, 7)], False, ["#ff0000", "#0000ff"], in_order=ORDER)\n')
        for keep, last in (("True", "#0000ff"), ("False", "#ff0000")):
            svg = run_sketch(near_first.replace("ORDER", keep), {}, 1)["svg"]
            self.assertEqual(re.findall(r'fill="(#\w{6})"', svg)[-1], last, "Reihenfolge der Flächen")
        self.assertIn('fill="#ff0000"', r["svg"], "die Fläche ist zu sehen")


@unittest.skipUnless(shutil.which("node"), "Node fehlt")
class Compiler(unittest.TestCase):
    def ask(self, *jobs):
        r = subprocess.run(["node", str(ROOT / "tests/ts_check.js")], input=json.dumps(jobs), capture_output=True, text=True, encoding="utf-8", timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual([m.get("error") for m in out], [None] * len(jobs))
        return [m["result"] for m in out]

    def test_syntax(self):
        for name in ("tslang.js", "ts-worker.js"):
            r = subprocess.run(["node", "--check", str(STATIC / name)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_compile_and_lines(self):
        code = "interface A {\n  x: number;\n}\nimport { B } from \"three\";\nconst a: A = { x: 1 };\nthrow new Error(String(a.x) + B);\n"
        good, bad = self.ask({"job": "compile", "code": code}, {"job": "compile", "code": "let a = 1;\nf(1, 2;\n"})
        at = next(i for i, l in enumerate(good["js"].split("\n")) if "throw" in l)
        self.assertEqual((good["errors"], good["lines"][at], good["imports"]), ([], 6, [{"name": "three", "line": 4}]))
        self.assertNotIn("interface", good["js"])
        self.assertEqual((bad["errors"][0]["line"], bad["errors"][0]["message"]), (2, '")" wurde erwartet.'))

    def test_types(self):
        examples = bridge.COMMANDS["sketch_examples"]({})["more"]["typescript"]
        jobs = [{"job": "check", "code": e["source"], "mode": "three" if '"three"' in e["source"] else "p5", "strict": False} for e in examples]
        *checked, wrong, strict, names = self.ask(
            *jobs, {"job": "check", "mode": "p5", "strict": False, "code": "const v: p5.Vector = createVector(1, 2);\ncircle(v.x, 'a', 3);\nlet name = plotart.param('N', 5, 1, 9);"},
            {"job": "check", "mode": "p5", "strict": True, "code": "function f(a) { return a; }"},
            {"job": "complete", "mode": "three", "code": 'import * as THREE from "three";\nnew THREE.Vector3().leng', "pos": 56})
        for e, found in zip(examples, checked):
            self.assertEqual(found, [], e["name"])
        self.assertEqual([(d["line"], d["code"]) for d in wrong], [(2, 2345)])
        self.assertIn("nicht zugewiesen werden", wrong[0]["message"])
        self.assertEqual([d["code"] for d in strict], [7006])
        self.assertIn("lengthSq", names["names"])


if __name__ == "__main__":
    unittest.main()
