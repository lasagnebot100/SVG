"""Kurs: p5.js, Grundlagen."""
from ..model import Course

COURSE = Course("p5-grundlagen", "p5.js: Grundlagen", "p5", 1,
                "Zeichnen mit JavaScript: Formen, Variablen, Schleifen, Zufall, Maus und Bewegung. Ohne Vorkenntnisse.",
                goal="Du schreibst bewegte Skizzen, die auf die Maus reagieren und auf jeder Web-Seite laufen.", order=30, after="p5-aufbau")

COURSE.lesson("leinwand", "setup und die erste Form", "createCanvas, circle", """
Ein p5.js-Sketch besteht aus Funktionen. `setup()` läuft einmal am Anfang. Alles zwischen `{` und `}` gehört dazu, jede Anweisung endet mit einem Strichpunkt.
```
function setup() {
  createCanvas(600, 600);
  circle(300, 300, 200);
}
```
Der Punkt (0, 0) liegt links oben, x wächst nach rechts, y nach unten.
""", '''
function setup() {
  createCanvas(600, 600);
  background(245);
  circle(300, 300, 200);
}
''', "Zeichne zusätzlich ein Rechteck und eine Linie.",
"rect(x, y, breite, höhe); misst von der linken oberen Ecke. line(x1, y1, x2, y2); verbindet zwei Punkte.", '''
function setup() {
  createCanvas(600, 600);
  background(245);
  circle(300, 300, 200);
  rect(60, 60, 120, 80);
  line(0, 600, 600, 0);
}
''', [("Ein Rechteck", lambda k: k.ran("rect", "square") >= 1), ("Eine Linie", lambda k: k.ran("line") >= 1), ("Der Kreis ist noch da", lambda k: k.ran("circle", "ellipse") >= 1)])

COURSE.lesson("farben", "Farben", "fill, stroke, noStroke", """
`fill(…)` bestimmt die Füllung, `stroke(…)` die Kontur, `strokeWeight(…)` ihre Dicke. Beides gilt für alles, was danach kommt.
Farben schreibst du als Hex-Wert `"#1f5fbf"`, als Name `"tomato"` oder als drei Zahlen für Rot, Grün und Blau. Eine vierte Zahl macht die Farbe durchsichtig: `fill(255, 0, 80, 120)`.
""", '''
function setup() {
  createCanvas(600, 600);
  background("#f4f1ea");
  circle(230, 300, 280);
  circle(370, 300, 280);
}
''', "Gib den Kreisen zwei verschiedene, durchsichtige Farben ohne Kontur.",
"noStroke(); kommt einmal nach background. Vor jeden Kreis kommt eine eigene Zeile mit fill und vier Zahlen.", '''
function setup() {
  createCanvas(600, 600);
  background("#f4f1ea");
  noStroke();
  fill(31, 95, 191, 170);
  circle(230, 300, 280);
  fill(255, 90, 60, 170);
  circle(370, 300, 280);
}
''', [("Zwei Füllfarben", lambda k: k.ran("fill") >= 2), ("Keine Kontur", lambda k: k.ran("noStroke") >= 1),
     ("Durchsichtig (vier Zahlen oder acht Hex-Stellen)", lambda k: k.code(r"fill\s*\([^,()]+,[^,()]+,[^,()]+,[^,()]+\)|fill\s*\(\s*[\"']#[0-9a-fA-F]{8}"))])

COURSE.lesson("draw", "draw läuft immer weiter", "draw, frameCount", """
`draw()` läuft etwa 60-mal in der Sekunde. `frameCount` zählt die Bilder mit: 1, 2, 3 … Damit bewegt sich etwas:
```
function draw() {
  background(245);
  circle(frameCount, 300, 50);
}
```
`background` am Anfang wischt das alte Bild weg. Ohne diese Zeile bleibt eine Spur stehen.
""", '''
function setup() {
  createCanvas(600, 600);
}

function draw() {
  background("#16213e");
  fill("#ffcf33");
  noStroke();
  circle(300, 300, 80);
}
''', "Lass den Kreis hin und her schwingen.",
"sin(frameCount * 0.05) pendelt zwischen -1 und 1. Mal 200 und plus 300 ergibt eine Bewegung zwischen 100 und 500.", '''
function setup() {
  createCanvas(600, 600);
}

function draw() {
  background("#16213e");
  fill("#ffcf33");
  noStroke();
  circle(300 + sin(frameCount * 0.05) * 200, 300, 80);
}
''', [("frameCount oder millis() treibt an", lambda k: k.code(r"frameCount|millis\(|deltaTime")), ("sin() oder cos() lässt es schwingen", lambda k: k.ran("sin", "cos") >= 1)])

COURSE.lesson("maus", "Auf die Maus hören", "mouseX, mouseY", """
`mouseX` und `mouseY` sagen, wo die Maus gerade ist, `mouseIsPressed` ist wahr, solange du drückst. Am Tablet zählt dein Finger.
```
if (mouseIsPressed) {
  fill("tomato");
}
```
Lass `background` in `draw()` weg, dann malst du auf der Leinwand.
""", '''
function setup() {
  createCanvas(600, 600);
  background("#f4f1ea");
}

function draw() {
  noStroke();
  fill(31, 95, 191, 40);
  circle(300, 300, 40);
}
''', "Mach daraus einen Pinsel: Der Kreis folgt der Maus, und beim Drücken ändert sich die Farbe.",
"circle(mouseX, mouseY, 40); und davor if (mouseIsPressed) { fill(255, 90, 60, 80); }", '''
function setup() {
  createCanvas(600, 600);
  background("#f4f1ea");
}

function draw() {
  noStroke();
  fill(31, 95, 191, 40);
  if (mouseIsPressed) {
    fill(255, 90, 60, 80);
  }
  circle(mouseX, mouseY, 40);
}
''', [("Die Form folgt der Maus", lambda k: k.code(r"mouseX") and k.code(r"mouseY")), ("Drücken verändert etwas", lambda k: k.code(r"mouseIsPressed|function\s+mousePressed|function\s+mouseDragged"))])

COURSE.lesson("schleife", "Wiederholen mit for", "let, for", """
`let` legt eine Variable an. Eine `for`-Schleife zählt damit:
```
for (let i = 0; i < 10; i++) {
  circle(30 + i * 60, 300, 40);
}
```
Das heißt: Beginne bei 0, mach weiter, solange `i` kleiner als 10 ist, und erhöhe `i` jedes Mal um 1. `i++` ist die Kurzform für `i = i + 1`.
""", '''
function setup() {
  createCanvas(600, 600);
  background("#1d3557");
  fill("#f1faee");
  noStroke();
  for (let x = 30; x < 600; x += 60) {
    circle(x, 300, 40);
  }
}
''', "Setz eine zweite Schleife um die erste, sodass ein Raster die ganze Leinwand füllt.",
"for (let y = 30; y < 600; y += 60) { … } kommt außen herum. In circle steht dann y statt 300.", '''
function setup() {
  createCanvas(600, 600);
  background("#1d3557");
  fill("#f1faee");
  noStroke();
  for (let y = 30; y < 600; y += 60) {
    for (let x = 30; x < 600; x += 60) {
      circle(x, y, 40);
    }
  }
}
''', [("Zwei Schleifen ineinander", lambda k: k.nested_loop()), ("Mindestens 80 Formen", lambda k: k.ran("circle", "ellipse", "rect", "square") >= 80)])

COURSE.lesson("zufall", "Zufall und Regler", "random, plotart.param", """
`random(10, 50)` liefert eine Zahl zwischen 10 und 50. `random(["#e63946", "#1d3557"])` greift einen Eintrag aus einer Liste heraus.
In plotart bekommst du dazu Regler: `plotart.param("Anzahl", 40, 5, 200)` heißt Name, Startwert, kleinster und größter Wert. Der Seed gilt auch hier: gleicher Seed, gleiches Bild.
""", '''
function setup() {
  createCanvas(600, 600);
  background("#f4f1ea");
  noStroke();
  fill("#e63946");
  for (let i = 0; i < 40; i++) {
    circle(300, 300, 20);
  }
}
''', "Verteile die Kreise zufällig, mit zufälliger Größe und Farbe. Die Anzahl kommt aus einem Regler.",
"circle(random(600), random(600), random(10, 90)); Davor fill(random([\"#e63946\", \"#1d3557\", \"#ffcf33\"])); und const n = plotart.param(…) vor der Schleife.", '''
function setup() {
  createCanvas(600, 600);
  background("#f4f1ea");
  noStroke();
  const n = plotart.param("Anzahl", 60, 5, 300);
  for (let i = 0; i < n; i++) {
    fill(random(["#e63946", "#1d3557", "#ffcf33"]));
    circle(random(600), random(600), random(10, 90));
  }
}
''', [("random() bestimmt Lage und Größe", lambda k: k.ran("random") >= 60), ("Ein Regler", lambda k: k.params() >= 1), ("Verschiedene Farben", lambda k: k.ran("fill") >= 5)])

COURSE.lesson("noise", "Sanfter Zufall", "noise", """
`noise(x)` springt nicht wie `random`, sondern ändert sich weich. Benachbarte Eingaben ergeben ähnliche Werte zwischen 0 und 1.
Gibst du als zweite Zahl die Zeit dazu, verformt sich das Ergebnis langsam: `noise(x * 0.01, frameCount * 0.01)`.
""", '''
function setup() {
  createCanvas(600, 600);
}

function draw() {
  background("#101418");
  stroke("#7fd3e0");
  strokeWeight(3);
  for (let x = 0; x < 600; x += 6) {
    const h = random(100, 300);
    line(x, 600, x, 600 - h);
  }
}
''', "Mach aus dem Flackern eine ruhige Welle, die sich langsam verändert.",
"const h = 100 + noise(x * 0.01, frameCount * 0.01) * 400;", '''
function setup() {
  createCanvas(600, 600);
}

function draw() {
  background("#101418");
  stroke("#7fd3e0");
  strokeWeight(3);
  for (let x = 0; x < 600; x += 6) {
    const h = 60 + noise(x * 0.008, frameCount * 0.01) * 460;
    line(x, 600, x, 600 - h);
  }
}
''', [("noise() statt random()", lambda k: k.ran("noise") >= 20 and k.ran("random") == 0), ("Die Zeit spielt mit", lambda k: k.code(r"noise\([^;]*(frameCount|millis|zeit|time|\bt\b)")),
     ("Mindestens 50 Linien", lambda k: k.ran("line") >= 50)])

COURSE.lesson("drehen", "Drehen und verschieben", "push, translate, rotate", """
`translate(300, 300)` legt den Nullpunkt in die Mitte, `rotate(winkel)` dreht alles, was danach kommt. `push()` merkt sich den Zustand, `pop()` stellt ihn wieder her.
Winkel sind im Bogenmaß: `TWO_PI` ist eine ganze Runde. Für zwölf gleiche Teile drehst du jedes Mal um `TWO_PI / 12`.
""", '''
function setup() {
  createCanvas(600, 600);
}

function draw() {
  background("#f4f1ea");
  noFill();
  stroke("#6a4c93");
  strokeWeight(2);
  push();
  translate(300, 300);
  ellipse(0, 110, 90, 220);
  pop();
}
''', "Zeichne eine Blüte aus mindestens zwölf Blättern, die sich langsam dreht.",
"Nach translate: rotate(frameCount * 0.005); dann eine Schleife mit ellipse(0, 110, 90, 220); rotate(TWO_PI / 12);", '''
function setup() {
  createCanvas(600, 600);
}

function draw() {
  background("#f4f1ea");
  noFill();
  stroke("#6a4c93");
  strokeWeight(2);
  push();
  translate(300, 300);
  rotate(frameCount * 0.005);
  for (let i = 0; i < 16; i++) {
    ellipse(0, 110, 90, 220);
    rotate(TWO_PI / 16);
  }
  pop();
}
''', [("Mindestens zwölf Blätter", lambda k: k.ran("ellipse", "circle", "bezier", "curve") >= 12), ("rotate() in einer Schleife", lambda k: k.ran("rotate") >= 12), ("Die Blüte dreht sich", lambda k: k.code(r"frameCount|millis\("))])

COURSE.lesson("werk", "Werkstück: deine erste Skizze", "alles zusammen", """
Du kennst Formen, Farben, Schleifen, Zufall, Noise, Maus und Bewegung. Verbinde drei davon zu einem eigenen Bild.
Gefällt es dir, mach ein eigenes Projekt daraus. Im Studio kannst du ein Video aufnehmen, Klang ergänzen oder die Skizze als Web-Seite weitergeben.
""", '''
function setup() {
  createCanvas(600, 600);
}

function draw() {
  background("#16213e");
  // Hier beginnt dein Bild.
}
''', "Baue ein bewegtes Bild mit einer Schleife, mindestens 30 Formen, einem Regler und einer Reaktion auf die Maus.",
"Ein Raster aus Kreisen, deren Größe vom Abstand zur Maus abhängt, ist ein guter Anfang: dist(x, y, mouseX, mouseY).", '''
function setup() {
  createCanvas(600, 600);
  noStroke();
}

function draw() {
  background("#16213e");
  const s = plotart.param("Abstand", 40, 20, 100);
  for (let y = s / 2; y < 600; y += s) {
    for (let x = s / 2; x < 600; x += s) {
      const d = dist(x, y, mouseX, mouseY);
      const welle = sin(d * 0.03 - frameCount * 0.08);
      fill(255, 150 + welle * 80, 60);
      circle(x, y, s * (0.5 + welle * 0.35));
    }
  }
}
''', [("Eine Schleife", lambda k: k.loops()), ("Mindestens 30 Formen", lambda k: k.ran("circle", "ellipse", "rect", "square", "line", "triangle", "vertex", "arc", "point") >= 30),
     ("Ein Regler", lambda k: k.params() >= 1), ("Die Maus verändert das Bild", lambda k: k.code(r"mouse[XY]|mouseIsPressed"))])
