"""p5.js → plotart: übersetzen, was geht, und ehrlich sagen, was nicht geht."""
import unittest
from pathlib import Path

from plotart.bridge import dispatch
from plotart.languages.p5_convert import convert_p5
from plotart.sketch.runner import run_sketch

EXAMPLES = Path(__file__).parent.parent / "plotart/languages/examples"
SKETCH = """// Kreise im Kreis
let n = 12;
let punkte = [];
class Ball {
  constructor(x, y) { this.x = x; this.y = y; this.r = random(5, 20); }
  zeichne(f) { fill(f); circle(this.x, this.y, this.r); }
}
let ball;
function setup() {
  createCanvas(600, 500);
  ball = new Ball(100, 100);
  for (let i = 0; i < n; i++) { punkte.push({ x: random(width), y: random(height) }); }
  noStroke();
}
function kreis(x, y, r) { fill(255, 100, 0); circle(x, y, r); }
function draw() {
  background(20);
  for (const p of punkte) { kreis(p.x, p.y, 20 + 10 * Math.sin(frameCount * 0.05)); }
  ball.zeichne('red');
  if (n === 12 && punkte.length !== 3) { text(`n ${n}!`, 20, 20); }
}
"""


class P5Convert(unittest.TestCase):
    def test_typical_sketch_runs(self):
        r = convert_p5(SKETCH)
        self.assertTrue(r["ok"], r["source"])
        self.assertEqual(r["warnings"], [])
        out = run_sketch(r["source"])
        self.assertIsNone(out["error"], r["source"])
        self.assertEqual((out["width"], out["height"], out["animated"]), (600, 500, True))
        self.assertEqual(out["items"], 15)                       # Hintergrund, 12 Kreise, Ball, Text

    def test_params_stay_sliders(self):
        source = (EXAMPLES / "p5_02_kacheln.js").read_text(encoding="utf-8")
        out = run_sketch(convert_p5(source)["source"])
        self.assertIsNone(out["error"])
        self.assertEqual([p["name"] for p in out["params"]], ["Raster", "Strichstärke", "Farbe"])

    def test_strings_and_comments_are_left_alone(self):
        r = convert_p5("// let it be === so\nfunction setup() { createCanvas(9, 9); print('const { a: 1 } === let'); }")
        self.assertIn('"const { a: 1 } === let"', r["source"])
        self.assertIn("# let it be === so", r["source"])

    def test_vectors(self):
        r = convert_p5("let v = createVector(1, 2);\nlet w = createVector(3, 4);\nfunction setup() { createCanvas(9, 9); v.add(w); print(v.x + v.y); }")
        out = run_sketch(r["source"])
        self.assertIsNone(out["error"], r["source"])
        self.assertIn("10", out["log"])

    def test_says_what_is_missing(self):
        r = convert_p5("function setup() { createCanvas(9, 9); createSlider(0, 1); [1].map(x => x * 2); }")
        text = " ".join(r["warnings"])
        self.assertIn("param()", text)
        self.assertIn("Pfeilfunktionen", text)
        self.assertIn("# Hinweis", r["source"])

    def test_never_crashes(self):
        for source in ["", "{", "}", "`", "function", "class A {", "let x = {a: {b: [1, {c: 2}]}}", "'", "for (let a of"]:
            self.assertIn("source", convert_p5(source), source)

    def test_command(self):
        self.assertIn("def setup", dispatch("p5_convert", {"source": SKETCH})["source"])


if __name__ == "__main__":
    unittest.main()
