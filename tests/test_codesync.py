"""Der Code läuft mit: static/codesync.js findet Regler, Griffe und Ebenen im Code und schreibt neue Werte hinein."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from plotart.sketch import run_sketch

STATIC = Path(__file__).resolve().parent.parent / "plotart" / "static"
EXAMPLES = STATIC.parent / "sketch" / "examples"
RUN = """
const C = require(process.argv[1]), jobs = JSON.parse(require("fs").readFileSync(0, "utf8"));
const write = (src, lang, params) => { for (const s of C.scan(src, lang).reverse()) src = src.slice(0, s.from) + C.wanted(s, s.text, params) + src.slice(s.to); return src; };
console.log(JSON.stringify(jobs.map(([what, ...a]) => what === "write" ? write(...a) : C[what](...a))));
"""


@unittest.skipUnless(shutil.which("node"), "Node ist nicht installiert")
class CodeSyncTest(unittest.TestCase):
    def js(self, *jobs):
        r = subprocess.run(["node", "-e", RUN, str(STATIC / "codesync.js")], input=json.dumps(jobs), capture_output=True, text=True,
                           encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def write(self, src, params, lang="python"):
        return self.js(["write", src, lang, params])[0]

    def test_values_keep_their_form(self):
        out = self.js(["literal", 55, "40"], ["literal", 1, "0.5"], ["literal", 80, "60L"], ["literal", 71, "70f"], ["literal", 0.1 + 0.2, "0.5"],
                      ["literal", False, "True"], ["literal", True, "FALSE"], ["literal", False, "true"], ["literal", "it's", "'rot'"],
                      ["literal", "#ff0000", '"#1f5fbf"'], ["literal", -3, "2.0"])
        self.assertEqual(out, ["55", "1.0", "80L", "71f", "0.3", "False", "TRUE", "false", "'it\\'s'", '"#ff0000"', "-3.0"])

    def test_sliders(self):
        src = 'n = param("Anzahl", 40, 1, 200)\nf = param("Farbe", default="#1f5fbf")  # param("Anzahl", 1)\ng = param("Größe", width / 2, 1, 9)\n'
        new = self.write(src, {"Anzahl": 77, "Farbe": "#aa0000", "Größe": 5})
        self.assertEqual(new, src.replace("40, 1", "77, 1").replace("#1f5fbf", "#aa0000"))
        self.assertEqual(self.write(src, {}), src)
        self.assertEqual(self.write('def param(a, b):\n    pass\nx.param("A", 3)\ntext("param(\'A\', 3)", 0, 0)\n', {"A": 9}),
                         'def param(a, b):\n    pass\nx.param("A", 3)\ntext("param(\'A\', 3)", 0, 0)\n')

    def test_other_languages(self):
        self.assertEqual(self.write('/* param("A", 1) */ let a = plotart.param("A", 5, 1, 12); // param("A", 1)', {"A": 7}, "p5"),
                         '/* param("A", 1) */ let a = plotart.param("A", 7, 1, 12); // param("A", 1)')
        self.assertEqual(self.write('x <- plotart_param("Polar", FALSE) # it\'s', {"Polar": True}, "r"), 'x <- plotart_param("Polar", TRUE) # it\'s')
        scad = 'breite = 20; // [5:50]\nmodule a() {\n  breite = 3;\n}\nart = "rund"; // [rund, eckig]\n'
        self.assertEqual(self.write(scad, {"breite": 31, "art": "eckig"}, "openscad"), scad.replace("20", "31").replace('"rund"', '"eckig"'))

    def test_handles(self):
        src = 'p = handle("Sonne", 400, 200)\nq = handle("Mond", width / 2, 90)\nw = handles("Weg", [(1, 2), (3, 4.5)])\n'
        new = self.write(src, {"Sonne": [[410.5, -20]], "Mond": [[1, 1]], "Weg": [[1, 2], [30, 40], [5, 6]]})
        self.assertEqual(new, 'p = handle("Sonne", 410.5, -20)\nq = handle("Mond", width / 2, 90)\nw = handles("Weg", [(1, 2), (30, 40), (5, 6)])\n')

    def test_layers(self):
        src = 'with layer("Himmel"):\n    circle(1, 2, 3)\nlayer("Berg", 0.5, "multiply")\nlayer("Haus", visible=False)\n'
        params = {"__layers__": {"set": {"Himmel": {"opacity": 0.3, "hidden": True}, "Berg": {"opacity": 1, "blend": "screen"}, "Haus": {"hidden": False}}}}
        new = self.write(src, params)
        self.assertEqual(new, 'with layer("Himmel", opacity=0.3, visible=False):\n    circle(1, 2, 3)\nlayer("Berg", 1, "screen")\nlayer("Haus", visible=True)\n')
        self.assertEqual(self.js(["layerValues", ', 0.5, blend="multiply"'])[0], {"opacity": 0.5, "blend": "multiply", "visible": True})

    def test_code_and_sliders_give_the_same_picture(self):
        """Für die ersten Beispiele: Wert im Regler und Wert im Code zeichnen dasselbe."""
        for name in ("01", "05", "44", "73"):
            path = next(EXAMPLES.glob(f"{name}_*.py"))
            src = path.read_text(encoding="utf-8")
            specs = run_sketch(src)["params"]
            params = {p["name"]: (p["default"] + p["step"] if p["default"] + p["step"] <= p["max"] else p["min"]) if p["kind"] in ("int", "float")
                      else p["choices"][-1][0] if p["kind"] == "choice" else p["default"] for p in specs}
            new = self.write(src, params)
            self.assertNotEqual(new, src, path.name)
            self.assertEqual(run_sketch(new)["svg"], run_sketch(src, params)["svg"], path.name)

    def test_every_example_has_its_sliders_in_the_code(self):
        """Alle Regler mit festem Vorgabewert werden gefunden."""
        sources = [p.read_text(encoding="utf-8") for p in sorted(EXAMPLES.glob("*.py"))]
        found = self.js(*[["scan", s, "python"] for s in sources])
        self.assertGreater(sum(s["kind"] == "param" for sites in found for s in sites), 600)


class LayerOrderTest(unittest.TestCase):
    SRC = 'size(100, 100)\n{}layer("A")\nfill("red")\ncircle(1, 1, 1)\nlayer("B")\nfill("blue")\ncircle(2, 2, 2)\n'

    def test_order_in_code(self):
        by_code = run_sketch(self.SRC.format('layer_order("B", "A")\n'))
        by_studio = run_sketch(self.SRC.format(""), {"__layers__": {"order": ["B", "A"]}})
        self.assertIsNone(by_code.get("sketch_error"))
        self.assertEqual([l["name"] for l in by_code["layers"]], ["B", "A"])
        self.assertEqual(by_code["svg"], by_studio["svg"])


if __name__ == "__main__":
    unittest.main()
