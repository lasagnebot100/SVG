"""Kurs: p5.js, Aufbau."""
from ..model import Course

COURSE = Course("p5-aufbau", "p5.js: Aufbau", "p5", 2, "Listen, Klassen, Kräfte, Pixel und 3D: aus Skizzen werden kleine Welten.",
                goal="Du baust Teilchensysteme, Bildfilter und interaktive 3D-Szenen.", order=40)

COURSE.lesson("listen", "Spuren in einer Liste", "push, shift", """
Eine Liste entsteht mit `let spur = [];`. `spur.push(wert)` hängt hinten an, `spur.shift()` nimmt vorne weg. Ein Punkt passt als Objekt hinein:
```
spur.push({ x: mouseX, y: mouseY });
for (const p of spur) circle(p.x, p.y, 10);
```
Nimmst du bei zu vielen Punkten immer den ältesten weg, bleibt die Spur gleich lang.
""", '''
let spur = [];

function setup() {
  createCanvas(600, 600);
}

function draw() {
  background("#101418");
  noStroke();
  fill("#ffcf33");
  const x = 300 + cos(frameCount * 0.03) * 200;
  const y = 300 + sin(frameCount * 0.05) * 200;
  circle(x, y, 20);
}
''', "Zeichne eine Spur aus den letzten 60 Punkten, die nach hinten kleiner wird.",
"spur.push({ x, y }); if (spur.length > 60) spur.shift(); Danach eine Schleife mit i, der Durchmesser ist i / 60 * 20.", '''
let spur = [];

function setup() {
  createCanvas(600, 600);
}

function draw() {
  background("#101418");
  noStroke();
  fill("#ffcf33");
  const x = 300 + cos(frameCount * 0.03) * 200;
  const y = 300 + sin(frameCount * 0.05) * 200;
  spur.push({ x, y });
  if (spur.length > 60) spur.shift();
  for (let i = 0; i < spur.length; i++) {
    circle(spur[i].x, spur[i].y, (i / 60) * 24);
  }
}
''', [("Punkte kommen in die Liste", lambda k: k.code(r"\.push\(\s*[\[{\w]")), ("Alte Punkte verschwinden", lambda k: k.code(r"\.shift\(|\.splice\(|\.slice\(")), ("Mindestens 20 Kreise im Bild", lambda k: k.ran("circle", "ellipse") >= 20)])

COURSE.lesson("klassen", "Teilchen mit Eigenleben", "class", """
Eine Klasse beschreibt, was ein Teilchen weiß und kann:
```
class Teilchen {
  constructor() { this.x = random(width); this.y = random(height); }
  bewegen() { this.x += 1; }
}
```
`this` ist das Teilchen selbst. Mit `new Teilchen()` entsteht eines, eine Schleife in `setup()` legt hundert davon in eine Liste.
""", '''
class Teilchen {
  constructor() {
    this.x = random(width);
    this.y = random(height);
    this.vx = random(-2, 2);
    this.vy = random(-2, 2);
  }
  zeichnen() {
    circle(this.x, this.y, 8);
  }
}

let teilchen = [];

function setup() {
  createCanvas(600, 600);
  for (let i = 0; i < 80; i++) teilchen.push(new Teilchen());
}

function draw() {
  background("#0f1a14");
  noStroke();
  fill("#8fd694");
  for (const t of teilchen) t.zeichnen();
}
''', "Schreib eine Methode bewegen(), die am Rand abprallt, und verbinde nahe Teilchen mit Linien.",
"if (this.x < 0 || this.x > width) this.vx *= -1; Für die Linien zwei Schleifen über teilchen und if (dist(a.x, a.y, b.x, b.y) < 80) line(…);", '''
class Teilchen {
  constructor() {
    this.x = random(width);
    this.y = random(height);
    this.vx = random(-2, 2);
    this.vy = random(-2, 2);
  }
  bewegen() {
    this.x += this.vx;
    this.y += this.vy;
    if (this.x < 0 || this.x > width) this.vx *= -1;
    if (this.y < 0 || this.y > height) this.vy *= -1;
  }
  zeichnen() {
    circle(this.x, this.y, 8);
  }
}

let teilchen = [];

function setup() {
  createCanvas(600, 600);
  for (let i = 0; i < 80; i++) teilchen.push(new Teilchen());
}

function draw() {
  background("#0f1a14");
  stroke(143, 214, 148, 90);
  for (const a of teilchen) {
    for (const b of teilchen) {
      if (dist(a.x, a.y, b.x, b.y) < 80) line(a.x, a.y, b.x, b.y);
    }
  }
  noStroke();
  fill("#8fd694");
  for (const t of teilchen) {
    t.bewegen();
    t.zeichnen();
  }
}
''', [("Die Teilchen bewegen sich", lambda k: k.code(r"this\.x\s*(\+=|=\s*this\.x)|\.add\(")), ("Sie prallen am Rand ab", lambda k: k.code(r"\*=\s*-|=\s*-\s*this\.v|=\s*-\s*abs|constrain")),
     ("Nahe Teilchen sind verbunden", lambda k: k.ran("dist") >= 100 and k.ran("line") >= 10)])

COURSE.lesson("kraefte", "Schwerkraft und Anziehung", "createVector", """
Ein **Vektor** ist ein Pfeil: Richtung und Länge in einem. Jedes Teilchen hat drei: Ort, Geschwindigkeit, Beschleunigung. In jedem Bild gilt:
```
tempo.add(kraft);
ort.add(tempo);
```
`p5.Vector.sub(ziel, ort)` ist der Pfeil vom Ort zum Ziel. `setMag(0.2)` kürzt ihn auf eine feste Länge, `limit(5)` begrenzt das Tempo. Mehr dazu in Daniel Shiffmans freiem Buch [The Nature of Code](https://natureofcode.com/forces/).
""", '''
let ort, tempo;

function setup() {
  createCanvas(600, 600);
  background("#f4f1ea");
  ort = createVector(100, 100);
  tempo = createVector(3, 0);
}

function draw() {
  ort.add(tempo);
  noStroke();
  fill(31, 95, 191, 60);
  circle(ort.x, ort.y, 12);
}
''', "Lass das Teilchen von der Mitte angezogen werden, sodass es auf einer Bahn kreist.",
"const kraft = p5.Vector.sub(createVector(300, 300), ort); kraft.setMag(0.05); tempo.add(kraft); vor ort.add(tempo);", '''
let ort, tempo;

function setup() {
  createCanvas(600, 600);
  background("#f4f1ea");
  ort = createVector(100, 100);
  tempo = createVector(3, 0);
}

function draw() {
  const kraft = p5.Vector.sub(createVector(300, 300), ort);
  kraft.setMag(0.05);
  tempo.add(kraft);
  tempo.limit(6);
  ort.add(tempo);
  noStroke();
  fill(31, 95, 191, 60);
  circle(ort.x, ort.y, 12);
}
''', [("Eine Kraft zeigt zur Mitte", lambda k: k.code(r"\.sub\(")), ("Sie verändert das Tempo", lambda k: k.count(r"\.add\(") >= 2)])

COURSE.lesson("stroemung", "Strömungsfeld", "Noise als Richtung", """
`noise(x, y)` als Winkel gelesen ergibt für jeden Ort eine Richtung. Tausend Teilchen, die dieser Richtung folgen, zeichnen weiche Bahnen.
Lösch das Bild nicht, dann sammeln sich die Spuren. Verlässt ein Teilchen die Leinwand, setz es an einen neuen zufälligen Ort.
""", '''
let teilchen = [];

function setup() {
  createCanvas(600, 600);
  background("#101418");
  for (let i = 0; i < 400; i++) teilchen.push({ x: random(600), y: random(600) });
}

function draw() {
  stroke(255, 207, 51, 20);
  for (const t of teilchen) {
    const x = t.x + 1;
    const y = t.y;
    line(t.x, t.y, x, y);
    t.x = x;
    t.y = y;
  }
}
''', "Lass die Teilchen dem Noise folgen und fang Teilchen ab, die das Bild verlassen.",
"const a = noise(t.x * 0.005, t.y * 0.005) * TWO_PI * 2; const x = t.x + cos(a) * 2; Am Ende if (x < 0 || x > 600 || y < 0 || y > 600) { … }", '''
let teilchen = [];

function setup() {
  createCanvas(600, 600);
  background("#101418");
  for (let i = 0; i < 400; i++) teilchen.push({ x: random(600), y: random(600) });
}

function draw() {
  stroke(255, 207, 51, 20);
  for (const t of teilchen) {
    const a = noise(t.x * 0.005, t.y * 0.005) * TWO_PI * 2;
    const x = t.x + cos(a) * 2;
    const y = t.y + sin(a) * 2;
    line(t.x, t.y, x, y);
    t.x = x;
    t.y = y;
    if (x < 0 || x > 600 || y < 0 || y > 600) {
      t.x = random(600);
      t.y = random(600);
    }
  }
}
''', [("noise() gibt die Richtung vor", lambda k: k.ran("noise") >= 100 and k.ran("cos", "sin") >= 100), ("Teilchen kommen zurück", lambda k: k.code(r"if\s*\([^{;]*(<|>)")), ("Mindestens 200 Linien je Bild", lambda k: k.ran("line") >= 200)])

COURSE.lesson("pixel", "Jeder Bildpunkt einzeln", "loadPixels, pixels", """
`loadPixels()` öffnet die Leinwand als lange Liste. Jeder Bildpunkt belegt vier Einträge: Rot, Grün, Blau, Deckkraft, jeweils 0 bis 255.
```
const i = 4 * (y * width + x);
pixels[i] = 255;
```
`updatePixels()` schreibt alles zurück. `pixelDensity(1)` in `setup()` sorgt dafür, dass die Rechnung auf jedem Bildschirm stimmt.
""", '''
function setup() {
  createCanvas(200, 200);
  pixelDensity(1);
}

function draw() {
  loadPixels();
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const i = 4 * (y * width + x);
      pixels[i] = x;
      pixels[i + 1] = y;
      pixels[i + 2] = 120;
      pixels[i + 3] = 255;
    }
  }
  updatePixels();
}
''', "Berechne ein Plasma: Mische mehrere Sinuswellen aus x, y und der Zeit.",
"const w = sin(x * 0.05 + frameCount * 0.05) + sin(y * 0.07) + sin((x + y) * 0.04); liegt zwischen -3 und 3. Mit (w + 3) * 42 wird daraus 0 bis 252.", '''
function setup() {
  createCanvas(200, 200);
  pixelDensity(1);
}

function draw() {
  loadPixels();
  const t = frameCount * 0.04;
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const w = sin(x * 0.05 + t) + sin(y * 0.07 - t) + sin((x + y) * 0.04 + t * 0.5);
      const i = 4 * (y * width + x);
      pixels[i] = (w + 3) * 42;
      pixels[i + 1] = (3 - w) * 25;
      pixels[i + 2] = 140 + w * 30;
      pixels[i + 3] = 255;
    }
  }
  updatePixels();
}
''', [("Wellen in jedem Bildpunkt", lambda k: k.ran("sin", "cos") >= 40000 or k.code(r"Math\.(sin|cos)")), ("Die Zeit spielt mit", lambda k: k.code(r"frameCount|millis\(")), ("updatePixels() zeigt das Ergebnis", lambda k: k.ran("updatePixels") >= 1)])

COURSE.lesson("raum", "In den Raum", "WEBGL, box, orbitControl", """
`createCanvas(600, 600, WEBGL)` schaltet auf 3D. Der Nullpunkt liegt dann in der Mitte. `box(50)` und `sphere(30)` zeichnen Körper, `orbitControl()` lässt dich mit der Maus herumfahren.
`normalMaterial()` färbt nach der Richtung der Fläche und braucht kein Licht. Für echte Farben nimmst du `lights()` und `fill(…)`.
""", '''
function setup() {
  createCanvas(600, 600, WEBGL);
}

function draw() {
  background("#1b1f2a");
  orbitControl();
  normalMaterial();
  box(120);
}
''', "Bau eine Welle aus mindestens 60 Quadern, deren Höhe sich mit der Zeit ändert.",
"Zwei Schleifen von -4 bis 4, darin push(); translate(x * 50, 0, z * 50); box(40, 60 + sin(…) * 50, 40); pop(); Vorher rotateX(-0.6);", '''
function setup() {
  createCanvas(600, 600, WEBGL);
}

function draw() {
  background("#1b1f2a");
  orbitControl();
  rotateX(-0.6);
  rotateY(0.6);
  normalMaterial();
  for (let x = -4; x <= 4; x++) {
    for (let z = -4; z <= 4; z++) {
      const d = sqrt(x * x + z * z);
      push();
      translate(x * 44, 0, z * 44);
      box(38, 80 + sin(d - frameCount * 0.06) * 60, 38);
      pop();
    }
  }
}
''', [("3D ist eingeschaltet", lambda k: k.code(r"WEBGL")), ("Mindestens 60 Quader", lambda k: k.ran("box") >= 60), ("Die Höhe ändert sich", lambda k: k.code(r"(sin|cos|noise)\([^;]*(frameCount|millis)"))])
