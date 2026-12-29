"""Kurs: Processing. Läuft in plotart ohne Installation, weil die Skizze nach Python übertragen wird."""
import ast

from ..model import Course

COURSE = Course("processing-grundlagen", "Processing: Grundlagen", "processing", 1,
                "Der Klassiker: feste Datentypen, setup und draw, Schleifen, Felder und Klassen. Läuft hier ohne Installation.",
                goal="Du liest und schreibst Processing-Skizzen und kannst Beispiele aus dem Netz verändern.", order=40)

COURSE.lesson("start", "Die erste Skizze", "size, ellipse", """
Processing ist mit Java verwandt: Jede Anweisung endet mit einem Strichpunkt, Blöcke stehen in geschwungenen Klammern. `//` leitet eine Notiz ein.
```
void setup() {
  size(600, 600);
}
```
`void` heißt: Diese Funktion gibt nichts zurück. In `ellipse(x, y, breite, höhe)` stehen Mittelpunkt und Maße.
""", '''
void setup() {
  size(600, 600);
  background(245);
  ellipse(300, 300, 200, 200);
}
''', "Zeichne ein Gesicht: mindestens zwei Augen und eine Linie als Mund.",
"Zwei kleine ellipse(…) für die Augen, line(260, 350, 340, 350) für den Mund.", '''
void setup() {
  size(600, 600);
  background(245);
  ellipse(300, 300, 200, 200);
  ellipse(265, 275, 24, 24);
  ellipse(335, 275, 24, 24);
  line(260, 345, 340, 345);
}
''', [("Mindestens drei Ellipsen", lambda k: len(k.shapes("ellipse")) >= 3), ("Eine Linie", lambda k: k.calls("line") >= 1)])

COURSE.lesson("typen", "Zahlen brauchen einen Typ", "int, float", """
In Processing sagst du dazu, was in einer Variable steckt: `int` für ganze Zahlen, `float` für Kommazahlen, `String` für Text, `color` für Farben.
**Achtung:** Zwei ganze Zahlen geteilt ergeben wieder eine ganze Zahl. `1 / 2` ist 0! Schreib `1.0 / 2`, wenn du 0,5 willst.
""", '''
void setup() {
  size(600, 600);
  background(#1d3557);
  noStroke();
  fill(#f1faee);
  ellipse(300, 300, 150, 150);
}
''', "Leg zwei Variablen an, eine int und eine float, und verwende beide für den Kreis.",
"int d = 150; und float faktor = 1.5; Danach ellipse(width / 2, height / 2, d * faktor, d);", '''
void setup() {
  size(600, 600);
  background(#1d3557);
  noStroke();
  fill(#f1faee);
  int d = 150;
  float faktor = 1.5;
  ellipse(width / 2, height / 2, d * faktor, d);
}
''', [("Eine int-Variable", lambda k: k.code(r"\bint\s+\w+\s*=")), ("Eine float-Variable", lambda k: k.code(r"\bfloat\s+\w+\s*=")), ("Eine Form im Bild", lambda k: len(k.shapes()) >= 1)])

COURSE.lesson("schleifen", "Schleifen", "for", """
```
for (int i = 0; i < 10; i++) {
  line(i * 60, 0, 300, 600);
}
```
`int i = 0` ist der Start, `i < 10` die Bedingung, `i++` der Schritt. Viele gerade Linien, deren Enden wandern, ergeben gebogene Hüllkurven.
""", '''
void setup() {
  size(600, 600);
  background(250);
  stroke(#1f2226);
  line(0, 0, 0, 600);
}
''', "Zeichne mit einer Schleife mindestens 30 Linien, deren Enden wandern, sodass eine Kurve entsteht.",
"for (int i = 0; i <= 600; i += 15) { line(0, i, i, 600); }", '''
void setup() {
  size(600, 600);
  background(250);
  stroke(#1f2226);
  for (int i = 0; i <= 600; i += 12) {
    line(0, i, i, 600);
    line(600, i, i, 0);
  }
}
''', [("Eine Schleife", lambda k: k.code(r"\bfor\s*\(")), ("Mindestens 30 Linien", lambda k: len(k.shapes("path")) >= 30),
     ("Die Enden wandern", lambda k: len({round(p[0]) for x in k.lines() for p in x}) >= 10)])

COURSE.lesson("bewegung", "Bewegung mit draw", "draw, globale Variablen", """
`draw()` läuft immer wieder. Damit sich etwas merkt, wo es ist, steht die Variable **oben**, außerhalb aller Funktionen:
```
float x = 0;

void draw() {
  background(250);
  x = x + 2;
  ellipse(x, 300, 40, 40);
}
```
Stünde sie in `draw()`, würde sie in jedem Bild neu bei 0 beginnen.
""", '''
float x = 300;

void setup() {
  size(600, 600);
}

void draw() {
  background(#16213e);
  noStroke();
  fill(#ffcf33);
  ellipse(x, 300, 60, 60);
}
''', "Lass den Ball laufen und an beiden Seiten umkehren.",
"Oben float tempo = 4; In draw: x = x + tempo; if (x > width || x < 0) { tempo = -tempo; }", '''
float x = 300;
float tempo = 4;

void setup() {
  size(600, 600);
}

void draw() {
  background(#16213e);
  noStroke();
  fill(#ffcf33);
  x = x + tempo;
  if (x > width - 30 || x < 30) {
    tempo = -tempo;
  }
  ellipse(x, 300, 60, 60);
}
''', [("x ändert sich in draw()", lambda k: k.function("draw") is not None and any(isinstance(n, ast.Name) and n.id == "x" and isinstance(n.ctx, ast.Store) for n in ast.walk(k.function("draw")))),
     ("Eine Bedingung kehrt um", lambda k: k.code(r"\bif\s*\(") and k.code(r"=\s*-|\*=\s*-|\*\s*-\s*1"))])

COURSE.lesson("felder", "Viele Werte: Arrays", "float[]", """
Ein Array ist eine Reihe gleichartiger Werte mit fester Länge:
```
float[] y = new float[60];
y[0] = 120;
```
`y.length` ist die Anzahl. Die Stellen gehen von 0 bis `y.length - 1`. In `setup()` füllst du das Array, in `draw()` verwendest du es.
""", '''
float[] hoehe = new float[60];

void setup() {
  size(600, 600);
  background(250);
  noStroke();
  fill(#2a9d8f);
  rect(0, 300, 9, 300);
}
''', "Fülle das Array mit zufälligen Höhen und zeichne daraus 60 Balken.",
"for (int i = 0; i < hoehe.length; i++) { hoehe[i] = random(50, 500); rect(i * 10, height - hoehe[i], 9, hoehe[i]); }", '''
float[] hoehe = new float[60];

void setup() {
  size(600, 600);
  background(250);
  noStroke();
  fill(#2a9d8f);
  for (int i = 0; i < hoehe.length; i++) {
    hoehe[i] = 100 + noise(i * 0.1) * 400;
  }
  for (int i = 0; i < hoehe.length; i++) {
    rect(i * 10, height - hoehe[i], 9, hoehe[i]);
  }
}
''', [("Das Array wird gefüllt", lambda k: k.code(r"\w+\[\w+\]\s*=")), ("60 Balken", lambda k: len(k.shapes("rect")) >= 60)])

COURSE.lesson("klassen", "Klassen", "class, new", """
```
class Ball {
  float x, y;
  Ball(float x_, float y_) { x = x_; y = y_; }
  void zeigen() { ellipse(x, y, 20, 20); }
}
```
Die Funktion mit dem Namen der Klasse ist der **Konstruktor**: Er läuft bei `new Ball(100, 200)`. Mit `Ball[] b = new Ball[50];` hast du Platz für fünfzig, jeden musst du noch mit `new` anlegen.
""", '''
class Ball {
  float x, y, d;
  Ball(float x_, float y_) {
    x = x_;
    y = y_;
    d = random(10, 40);
  }
  void zeigen() {
    ellipse(x, y, d, d);
  }
}

Ball einer;

void setup() {
  size(600, 600);
  einer = new Ball(300, 300);
}

void draw() {
  background(#f4f1ea);
  noStroke();
  fill(#e63946);
  einer.zeigen();
}
''', "Lass mindestens 40 Bälle nach unten fallen und oben wieder beginnen.",
"Ball[] alle = new Ball[60]; in setup() mit einer Schleife füllen. Eine neue Methode void fallen() { y = y + d * 0.1; if (y > height) y = 0; }", '''
class Ball {
  float x, y, d;
  Ball(float x_, float y_) {
    x = x_;
    y = y_;
    d = random(10, 40);
  }
  void fallen() {
    y = y + d * 0.1;
    if (y > height) y = 0;
  }
  void zeigen() {
    ellipse(x, y, d, d);
  }
}

Ball[] alle = new Ball[60];

void setup() {
  size(600, 600);
  for (int i = 0; i < alle.length; i++) {
    alle[i] = new Ball(random(width), random(height));
  }
}

void draw() {
  background(#f4f1ea);
  noStroke();
  fill(#e63946);
  for (int i = 0; i < alle.length; i++) {
    alle[i].fallen();
    alle[i].zeigen();
  }
}
''', [("Mindestens 40 Bälle", lambda k: len(k.shapes("ellipse")) >= 40), ("Eine Methode bewegt sie", lambda k: k.count(r"\bvoid\s+\w+\s*\(") >= 4)])

COURSE.lesson("werk", "Werkstück: ein Klassiker", "10 PRINT", """
Ein berühmtes Programm aus einer Zeile: Auf dem Commodore 64 zeichnete es zufällig Schrägstriche in beide Richtungen, und es entstand ein Labyrinth. Ein ganzes [Buch](https://10print.org/) handelt davon.
`random(1) < 0.5` ist in der Hälfte der Fälle wahr. Ersetze die Striche danach durch eigene Kacheln.
""", '''
void setup() {
  size(600, 600);
  background(#40318d);
  stroke(#a59aea);
  strokeWeight(4);
  int s = 20;
  for (int y = 0; y < height; y += s) {
    for (int x = 0; x < width; x += s) {
      line(x, y, x + s, y + s);
    }
  }
}
''', "Lass bei jeder Kachel den Zufall über die Richtung entscheiden und ergänze eine dritte Art von Kachel.",
"float z = random(1); if (z < 0.45) { … } else if (z < 0.9) { line(x + s, y, x, y + s); } else { ellipse(x + s / 2, y + s / 2, s / 2, s / 2); }", '''
void setup() {
  size(600, 600);
  background(#40318d);
  stroke(#a59aea);
  strokeWeight(4);
  noFill();
  int s = 20;
  for (int y = 0; y < height; y += s) {
    for (int x = 0; x < width; x += s) {
      float z = random(1);
      if (z < 0.47) {
        line(x, y, x + s, y + s);
      } else if (z < 0.94) {
        line(x + s, y, x, y + s);
      } else {
        ellipse(x + s / 2, y + s / 2, s / 2, s / 2);
      }
    }
  }
}
''', [("Der Zufall entscheidet", lambda k: k.calls("random") >= 1 and k.has(ast.If)), ("Mindestens 400 Kacheln", lambda k: len(k.shapes()) >= 400), ("Drei Arten von Kacheln", lambda k: k.code(r"\belse\s+if\b|\bswitch\b"))])
