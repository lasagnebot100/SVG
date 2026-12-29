"""Kurs: TypeScript und Three.js."""
from ..model import Course

COURSE = Course("typescript", "TypeScript: sicherer schreiben", "typescript", 2,
                "JavaScript mit Typen: Das Studio findet Tippfehler, bevor das Bild kaputtgeht.",
                goal="Du schreibst größere p5.js-Skizzen, bei denen der Computer mitprüft.", order=60, after="three")

COURSE.lesson("typen", "Typen für Variablen und Funktionen", ": number, : string", """
TypeScript ist JavaScript mit Zusatzangaben. Hinter dem Doppelpunkt steht, was erlaubt ist:
```
let radius: number = 40;
function punkt(x: number, y: number): void { circle(x, y, 10); }
```
Übergibst du aus Versehen einen Text, warnt der Editor. Beim Ausführen verschwinden die Angaben, übrig bleibt normales p5.js.
""", '''
function setup() {
  createCanvas(600, 600);
  background("#f4f1ea");
  noStroke();
  fill("#1f5fbf");
  circle(300, 300, 200);
}
''', "Schreib eine Funktion blume mit typisierten Angaben für x, y und Größe und zeichne damit mindestens fünf Blumen.",
"function blume(x: number, y: number, s: number): void { for (let i = 0; i < 6; i++) { … } } und danach fünf Aufrufe.", '''
function blume(x: number, y: number, s: number): void {
  for (let i = 0; i < 6; i++) {
    const w: number = (i / 6) * TWO_PI;
    circle(x + cos(w) * s, y + sin(w) * s, s);
  }
}

function setup() {
  createCanvas(600, 600);
  background("#f4f1ea");
  noStroke();
  for (let i = 0; i < 7; i++) {
    fill(random(["#1f5fbf", "#e63946", "#f2a541"]));
    blume(random(80, 520), random(80, 520), random(20, 50));
  }
}
''', [("Eine Funktion mit : number", lambda k: k.code(r"function\s+\w+\s*\([^)]*:\s*number")), ("Mindestens 25 Kreise", lambda k: k.ran("circle", "ellipse") >= 25)])

COURSE.lesson("interface", "Eigene Datenformen", "interface, type", """
Ein `interface` beschreibt, welche Angaben ein Ding hat:
```
interface Punkt { x: number; y: number; farbe: string; }
const punkte: Punkt[] = [];
```
`Punkt[]` ist eine Liste davon. Vergisst du die Farbe oder schreibst `punkt.fabre`, meldet das Studio die Zeile.
""", '''
function setup() {
  createCanvas(600, 600);
  background("#101418");
  noStroke();
  const punkte = [];
  for (const p of punkte) {
    fill(p.farbe);
    circle(p.x, p.y, 12);
  }
}
''', "Beschreibe einen Stern mit einem interface, fülle eine typisierte Liste mit mindestens 100 Sternen und zeichne sie.",
"interface Stern { x: number; y: number; r: number; } und const sterne: Stern[] = []; Danach eine Schleife mit sterne.push({ x: random(width), … });", '''
interface Stern {
  x: number;
  y: number;
  r: number;
  farbe: string;
}

function setup() {
  createCanvas(600, 600);
  background("#101418");
  noStroke();
  const sterne: Stern[] = [];
  for (let i = 0; i < 250; i++) {
    sterne.push({ x: random(width), y: random(height), r: random(1, 7), farbe: random(["#ffffff", "#ffe9a8", "#a8d0ff"]) });
  }
  for (const s of sterne) {
    fill(s.farbe);
    circle(s.x, s.y, s.r);
  }
}
''', [("Ein interface oder type", lambda k: k.code(r"\b(interface\s+\w+\s*\{|type\s+\w+\s*=)")), ("Eine typisierte Liste", lambda k: k.code(r":\s*(\w+\[\]|Array<)")), ("Mindestens 100 Formen", lambda k: k.ran("circle", "ellipse", "square", "rect", "point") >= 100)])

COURSE.lesson("auswahl", "Nur erlaubte Werte", "Union, as const", """
Ein Typ kann eine feste Auswahl sein: `type Kachel = "bogen" | "kreuz" | "punkt";`. Andere Texte sind dann ein Fehler.
Ein `switch` geht die Fälle durch. In plotart macht `plotart.param("Art", "bogen", ["bogen", "kreuz"])` daraus eine Auswahlliste.
""", '''
type Kachel = "bogen" | "kreuz";

function zeichne(art: Kachel, s: number): void {
  if (art === "bogen") arc(0, 0, s * 2, s * 2, 0, HALF_PI);
}

function setup() {
  createCanvas(600, 600);
  background("#264653");
  noFill();
  stroke("#e9c46a");
  strokeWeight(4);
  zeichne("bogen", 200);
}
''', "Ergänze die Kachelart „punkt“, zeichne alle drei Arten und fülle die Leinwand mit einem zufälligen Raster.",
"type Kachel = \"bogen\" | \"kreuz\" | \"punkt\"; Mit push(); translate(x, y); zeichne(random(arten), 60); pop(); im Raster.", '''
type Kachel = "bogen" | "kreuz" | "punkt";

function zeichne(art: Kachel, s: number): void {
  switch (art) {
    case "bogen": arc(0, 0, s * 2, s * 2, 0, HALF_PI); break;
    case "kreuz": line(0, 0, s, s); line(s, 0, 0, s); break;
    case "punkt": circle(s / 2, s / 2, s / 2); break;
  }
}

function setup() {
  createCanvas(600, 600);
  background("#264653");
  noFill();
  stroke("#e9c46a");
  strokeWeight(4);
  const arten: Kachel[] = ["bogen", "kreuz", "punkt"], s = 60;
  for (let y = 0; y < height; y += s) {
    for (let x = 0; x < width; x += s) {
      push();
      translate(x, y);
      zeichne(random(arten), s);
      pop();
    }
  }
}
''', [("Drei Arten im Typ", lambda k: k.code(r"type\s+\w+\s*=[^;]*\|[^;]*\|")), ("Ein Raster aus Kacheln", lambda k: k.nested_loop() and k.ran("translate") >= 50), ("Bögen, Linien und Punkte", lambda k: min(k.ran("arc"), k.ran("line"), k.ran("circle", "ellipse")) >= 1)])
