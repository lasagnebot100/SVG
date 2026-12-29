"""Kurs: Python, Profi. Regelsysteme, Differentialgleichungen, Reaktion-Diffusion, Schwärme, 3D."""
import ast

from ..model import Course

COURSE = Course("python-profi", "Python: Profi", "python", 3,
                "Eigene Algorithmen: Regelsysteme, Attraktoren, Reaktion-Diffusion, Schwärme, Höhenlinien und 3D.",
                goal="Du setzt Verfahren aus Mathematik und Biologie selbst um und steuerst sie gestalterisch.", order=30)

COURSE.lesson("lsystem", "Pflanzen aus Textregeln", "L-Systeme", """
Ein L-System ersetzt Buchstaben nach festen Regeln, immer wieder. Aus `F` wird zum Beispiel `F[+F]F[-F]F`, und im nächsten Schritt wird jedes neue `F` wieder ersetzt.
Danach liest eine Schildkröte den Text: `F` geht vor und zeichnet, `+` und `-` drehen, `[` merkt sich die Stelle, `]` kehrt zurück. Der Biologe Aristid Lindenmayer beschrieb so 1968 das Wachstum von Pflanzen ([The Algorithmic Beauty of Plants](http://algorithmicbotany.org/papers/#abop)).
""", '''
size(800, 800)
background("#f4f1ea")
no_fill()
stroke("#2f5d3a")
stroke_weight(1.5)

regeln = {"F": "FF"}
text_regel = lsystem("F", regeln, iterations=4)
for linie in turtle(text_regel, x=400, y=780, step=8, angle=25):
    polyline(linie)
''', "Schreib eine Regel mit Verzweigungen, sodass eine Pflanze mit mindestens 100 Ästen wächst.",
"Verzweigungen brauchen eckige Klammern. Probier {\"X\": \"F[+X][-X]FX\", \"F\": \"FF\"} mit dem Start \"X\" und 6 Schritten.", '''
size(800, 800)
background("#f4f1ea")
no_fill()
stroke("#2f5d3a")
stroke_weight(1.5)

regeln = {"X": "F[+X][-X]FX", "F": "FF"}
text_regel = lsystem("X", regeln, iterations=6)
for linie in turtle(text_regel, x=400, y=780, step=5.5, angle=24, jitter=3):
    polyline(linie)
''', [("Die Regel verzweigt sich", lambda k: k.code(r"\[[+-]") or k.code(r"\[\w*[+-]")), ("Mindestens 100 Äste", lambda k: len(k.shapes("path")) >= 100)])

COURSE.lesson("attraktor", "Seltsame Attraktoren", "Iteration", """
Setz einen Punkt in eine Formel ein, und das Ergebnis wieder in dieselbe Formel. Bei manchen Formeln springt der Punkt scheinbar wild umher und zeichnet trotzdem eine feste Gestalt. Beim [Clifford-Attraktor](https://paulbourke.net/fractals/clifford/) lautet sie:
```
x_neu = sin(a * y) + c * cos(a * x)
y_neu = sin(b * x) + d * cos(b * y)
```
`a` bis `d` sind frei wählbar, etwa zwischen -2 und 2. Beide neuen Werte brauchen die alten, deshalb berechnest du sie in einer Zeile: `x, y = …, …`.
""", '''
size(800, 800)
background("#0d1117")
no_stroke()
fill(255, 255, 255, 60)
a, b, c, d = -1.4, 1.6, 1.0, 0.7

x, y = 0.1, 0.1
for i in range(20000):
    x = random(-2, 2)
    y = random(-2, 2)
    circle(400 + x * 170, 400 + y * 170, 1.4)
''', "Ersetze den Zufall durch die Formel und mach mindestens zwei der vier Werte zu Reglern.",
"x, y = sin(a * y) + c * cos(a * x), sin(b * x) + d * cos(b * y). Regler: a = param(\"a\", -1.4, -2.0, 2.0).", '''
size(800, 800)
background("#0d1117")
no_stroke()
fill(255, 255, 255, 60)
a = param("a", -1.4, -2.0, 2.0)
b = param("b", 1.6, -2.0, 2.0)
c = param("c", 1.0, -2.0, 2.0)
d = param("d", 0.7, -2.0, 2.0)

x, y = 0.1, 0.1
for i in range(20000):
    x, y = sin(a * y) + c * cos(a * x), sin(b * x) + d * cos(b * y)
    circle(400 + x * 170, 400 + y * 170, 1.4)
''', [("Die Formel ersetzt den Zufall", lambda k: k.calls("random") == 0 and k.calls("sin") >= 2 and k.calls("cos") >= 2),
     ("Mindestens zwei Regler", lambda k: len(k.sk.param_specs) >= 2), ("Mindestens 5.000 Punkte", lambda k: len(k.shapes()) >= 5000)])

COURSE.lesson("dgl", "Bewegung aus einer Gleichung", "rk4, Phasenbild", """
Viele Bewegungen beschreibt man über ihre **Änderung**: Ein Pendel wird umso stärker zurückgezogen, je weiter es ausschlägt.
```
def pendel(t, z):
    winkel, tempo = z
    return tempo, -sin(winkel) - 0.1 * tempo
```
Die Funktion sagt, wie sich Winkel und Tempo gerade ändern. `rk4(pendel, (2.0, 0.0), 0, 40, 0.05)` rechnet daraus den ganzen Verlauf (Runge-Kutta-Verfahren). Trägst du Winkel gegen Tempo auf, entsteht ein Phasenbild.
""", '''
size(900, 700)
background("#fbf7ef")
no_fill()
stroke("#1f5fbf")
stroke_weight(1.5)


def pendel(t, z):
    winkel, tempo = z
    return tempo, -sin(winkel) - 0.1 * tempo


verlauf = rk4(pendel, (2.0, 0.0), 0, 40, 0.05)
polyline([(450 + z[0] * 90, 350 + z[1] * 90) for t, z in verlauf])
''', "Zeichne mindestens 20 Verläufe mit verschiedenen Startwerten, sodass das ganze Phasenbild sichtbar wird.",
"Eine Schleife über Startwinkel und Starttempo, zum Beispiel for i in range(30): start = (random(-4, 4), random(-3, 3)).", '''
size(900, 700)
background("#fbf7ef")
no_fill()
stroke_weight(1.2)


def pendel(t, z):
    winkel, tempo = z
    return tempo, -sin(winkel) - 0.1 * tempo


for i in range(46):
    start = (random(-4.6, 4.6), random(-3.4, 3.4))
    verlauf = rk4(pendel, start, 0, 40, 0.05)
    stroke(lerp_color("#1f5fbf", "#e63946", (start[1] + 3.4) / 6.8))
    polyline([(450 + z[0] * 90, 350 + z[1] * 90) for t, z in verlauf])
''', [("rk4() rechnet in einer Schleife", lambda k: k.in_loop("rk4")), ("Mindestens 20 Verläufe", lambda k: len(k.shapes("path")) >= 20)])

COURSE.lesson("reaktion", "Muster, die von selbst entstehen", "Reaktion-Diffusion", """
Zwei gedachte Stoffe breiten sich aus und reagieren miteinander. Je nach Zufuhr und Abbau entstehen Punkte, Streifen oder Korallen. Alan Turing vermutete 1952, dass Tierfelle ihre Zeichnung auf ähnliche Weise bekommen. Eine gute Einführung mit Bildern gibt es bei [Karl Sims](https://karlsims.com/rd.html).
`reaction_diffusion(cols, rows, steps, feed, kill)` liefert ein Feld mit Werten von 0 bis 1. `contour_lines(feld, [0.3, 0.5], cell=8)` macht daraus Linien.
Kleine Änderungen haben große Wirkung: 0,055 und 0,062 ergeben Korallen, 0,035 und 0,065 Punkte.
""", '''
size(800, 800)
background("#fbf7ef")

feld = reaction_diffusion(100, 100, steps=1500, feed=0.055, kill=0.062, spots=12)
image(feld, 0, 0, 800, 800)
''', "Zeichne das Muster als Höhenlinien statt als Bild und wähl andere Werte für feed und kill.",
"for linie in contour_lines(feld, [0.2, 0.35, 0.5], cell=8): polyline(linie). Die image-Zeile kommt weg. Versuch feed=0.035 und kill=0.065.", '''
size(800, 800)
background("#fbf7ef")
no_fill()
stroke("#1d3557")
stroke_weight(2)

feld = reaction_diffusion(100, 100, steps=2500, feed=0.035, kill=0.0625, spots=14)
for linie in contour_lines(feld, [0.15, 0.25, 0.35], cell=8):
    polyline(linie)
''', [("Linien statt Bild", lambda k: k.images() == 0 and len(k.shapes("path")) >= 5), ("Andere Werte als 0,055 und 0,062", lambda k: not k.code(r"feed\s*=\s*0?\.055\b.*kill\s*=\s*0?\.062\b"))])

COURSE.lesson("schwarm", "Schwarmverhalten", "drei Regeln", """
Ein Vogelschwarm hat keinen Anführer. Craig Reynolds zeigte 1987 mit seinen [Boids](https://www.red3d.com/cwr/boids/), dass drei Regeln genügen, die jedes Tier nur auf seine Nachbarn anwendet:
**Abstand** halten, in dieselbe **Richtung** fliegen, zur **Mitte** der Nachbarn streben.
Im Startcode fehlt die dritte Regel. `self.nachbarn` enthält alle Vögel in der Nähe.
""", '''
size(700, 700)
animation(frames=120, fps=30)


class Vogel:
    def __init__(self):
        self.x, self.y = random(width), random(height)
        a = random(TAU)
        self.vx, self.vy = cos(a) * 3, sin(a) * 3

    def denken(self, alle):
        nahe = [b for b in alle if b is not self and dist(self.x, self.y, b.x, b.y) < 70]
        if not nahe:
            return
        for b in nahe:
            if dist(self.x, self.y, b.x, b.y) < 18:          # Abstand
                self.vx += (self.x - b.x) * 0.05
                self.vy += (self.y - b.y) * 0.05
        self.vx += (sum(b.vx for b in nahe) / len(nahe) - self.vx) * 0.05    # Richtung
        self.vy += (sum(b.vy for b in nahe) / len(nahe) - self.vy) * 0.05

    def fliegen(self):
        v = max(0.1, sqrt(self.vx ** 2 + self.vy ** 2))
        self.x = (self.x + self.vx / v * 3) % width
        self.y = (self.y + self.vy / v * 3) % height


schwarm = [Vogel() for i in range(70)]


def draw():
    background("#dfe9ee")
    stroke("#1f2226")
    stroke_weight(3)
    for v in schwarm:
        v.denken(schwarm)
    for v in schwarm:
        v.fliegen()
        line(v.x, v.y, v.x - v.vx * 3, v.y - v.vy * 3)
''', "Ergänze die dritte Regel: Berechne die Mitte der Nachbarn (mx, my) und lenke den Vogel ein wenig dorthin.",
"mx = sum(b.x for b in nahe) / len(nahe), ebenso my. Danach self.vx += (mx - self.x) * 0.004.", '''
size(700, 700)
animation(frames=120, fps=30)


class Vogel:
    def __init__(self):
        self.x, self.y = random(width), random(height)
        a = random(TAU)
        self.vx, self.vy = cos(a) * 3, sin(a) * 3

    def denken(self, alle):
        nahe = [b for b in alle if b is not self and dist(self.x, self.y, b.x, b.y) < 70]
        if not nahe:
            return
        for b in nahe:
            if dist(self.x, self.y, b.x, b.y) < 18:          # Abstand
                self.vx += (self.x - b.x) * 0.05
                self.vy += (self.y - b.y) * 0.05
        self.vx += (sum(b.vx for b in nahe) / len(nahe) - self.vx) * 0.05    # Richtung
        self.vy += (sum(b.vy for b in nahe) / len(nahe) - self.vy) * 0.05
        mx = sum(b.x for b in nahe) / len(nahe)                              # Mitte
        my = sum(b.y for b in nahe) / len(nahe)
        self.vx += (mx - self.x) * 0.004
        self.vy += (my - self.y) * 0.004

    def fliegen(self):
        v = max(0.1, sqrt(self.vx ** 2 + self.vy ** 2))
        self.x = (self.x + self.vx / v * 3) % width
        self.y = (self.y + self.vy / v * 3) % height


schwarm = [Vogel() for i in range(70)]


def draw():
    background("#dfe9ee")
    stroke("#1f2226")
    stroke_weight(3)
    for v in schwarm:
        v.denken(schwarm)
    for v in schwarm:
        v.fliegen()
        line(v.x, v.y, v.x - v.vx * 3, v.y - v.vy * 3)
''', [("Die Mitte der Nachbarn wird berechnet", lambda k: k.code(r"sum\(\s*\w+\.x\s+for") and k.code(r"sum\(\s*\w+\.y\s+for")),
     ("Sie lenkt den Vogel", lambda k: sum(isinstance(n, ast.AugAssign) and getattr(n.target, "attr", "") == "vx" for n in ast.walk(k.tree)) >= 3)])

COURSE.lesson("hoehenlinien", "Karten von erfundenen Ländern", "contours", """
`contours(funktion, stufen, breite, höhe)` findet alle Stellen, an denen eine Funktion denselben Wert hat, wie die Höhenlinien einer Wanderkarte.
Die Landschaft beschreibst du selbst: Mehrere Schichten Noise übereinander, jede feiner und schwächer, ergeben natürliches Gelände. Man nennt das fraktalen Noise.
""", '''
size(800, 1000)
background("#f3ead7")
no_fill()
stroke("#7a5230")


def gelaende(x, y):
    return noise(x * 0.004, y * 0.004)


for linie in contours(gelaende, 8, width, height, resolution=8):
    polyline(linie)
''', "Mische mindestens drei Schichten Noise und erhöhe auf mindestens 20 Höhenstufen.",
"return noise(x * 0.004, y * 0.004) * 0.6 + noise(x * 0.012, y * 0.012) * 0.3 + noise(x * 0.04, y * 0.04) * 0.1", '''
size(800, 1000)
background("#f3ead7")
no_fill()
stroke("#7a5230")


def gelaende(x, y):
    return (noise(x * 0.003, y * 0.003) * 0.72 + noise(x * 0.011, y * 0.011) * 0.22
            + noise(x * 0.04, y * 0.04) * 0.06)


for nummer, linie in enumerate(contours(gelaende, 36, width, height, resolution=6)):
    stroke_weight(1)
    polyline(linie)
''', [("Mindestens drei Schichten Noise", lambda k: k.calls("noise") >= 3 or k.in_loop("noise")),
     ("Mindestens 20 Höhenstufen", lambda k: any(isinstance(n, ast.Call) and getattr(n.func, "id", "") == "contours" and len(n.args) > 1
                                               and isinstance(n.args[1], ast.Constant) and n.args[1].value >= 20 for n in ast.walk(k.tree)) or len(k.shapes("path")) >= 60)])

COURSE.lesson("raum", "Der dritte Raum", "box, lights, rotate_x", """
In 3D kommt z dazu: positive Werte liegen näher bei dir. `lights()` macht Licht, und mit `translate(width / 2, height / 2)` rückst du den Nullpunkt zuerst in die Mitte des Bildes.
```
with push():
    translate(100, 0, -50)
    box(40, 120, 40)
```
stellt einen Quader an eine Stelle. Mit `rotate_x` und `rotate_y` drehst du die ganze Szene.
""", '''
size(800, 800)
background("#1b1f2a")
lights()
translate(width / 2, height / 2)
no_stroke()
fill("#ffcf33")
rotate_x(-0.6)
rotate_y(0.7)

box(80, 80, 80)
''', "Bau eine Stadt: ein Raster aus mindestens 40 Quadern, deren Höhe von noise oder random abhängt.",
"Zwei Schleifen von -4 bis 4, darin h = 40 + noise(x * 0.4, z * 0.4) * 300 und translate(x * 60, -h / 2, z * 60), dann box(48, h, 48).", '''
size(800, 800)
background("#1b1f2a")
lights()
translate(width / 2, height / 2)
no_stroke()
rotate_x(-0.6)
rotate_y(0.7)

for x in range(-4, 5):
    for z in range(-4, 5):
        h = 20 + noise(x * 0.4 + 9, z * 0.4 + 9) ** 2 * 520
        fill(lerp_color("#4a6fa5", "#ffcf33", h / 300))
        with push():
            translate(x * 60, 120 - h / 2, z * 60)
            box(48, h, 48)
''', [("Quader in einer Schleife", lambda k: k.in_loop("box")), ("Die Höhe ist verschieden", lambda k: k.in_loop("noise") or k.in_loop("random")),
     ("Mindestens 40 Quader", lambda k: len(k.sk.meshes3d) >= 40)])

COURSE.lesson("numpy", "Eine Million Werte auf einmal", "numpy", """
Schleifen in Python sind langsam, wenn es um Millionen Punkte geht. `numpy` rechnet mit ganzen Feldern in einem Schritt:
```
y, x = np.mgrid[-2:2:600j, -2:2:600j]
r = np.sqrt(x**2 + y**2)
```
`x` und `y` sind jetzt Felder mit 600 × 600 Werten, und `np.sin(r * 20)` berechnet alle 360.000 Sinuswerte auf einmal. `colorize(feld, farben)` macht ein Bild daraus.
""", '''
import numpy as np

size(800, 800)
y, x = np.mgrid[-2:2:600j, -2:2:600j]
r = np.sqrt(x**2 + y**2)
feld = r / r.max()

image(colorize(feld, ["#101418", "#1f5fbf", "#f4f1ea"]), 0, 0, 800, 800)
''', "Überlagere mindestens drei Wellen mit verschiedenen Mittelpunkten, sodass ein Interferenzmuster entsteht.",
"Eine Schleife über Mittelpunkte: feld = feld + np.sin(np.sqrt((x - a)**2 + (y - b)**2) * 25). Am Ende auf 0 bis 1 bringen: (feld - feld.min()) / (feld.max() - feld.min()).", '''
import numpy as np

size(800, 800)
y, x = np.mgrid[-2:2:600j, -2:2:600j]
feld = np.zeros_like(x)
for i in range(4):
    a, b = random(-1.5, 1.5), random(-1.5, 1.5)
    feld = feld + np.sin(np.sqrt((x - a)**2 + (y - b)**2) * 22)
feld = (feld - feld.min()) / (feld.max() - feld.min())

image(colorize(feld, ["#101418", "#1f5fbf", "#ff8a3d", "#f4f1ea"]), 0, 0, 800, 800)
''', [("np.sin oder np.cos rechnet Wellen", lambda k: k.code(r"np\.(sin|cos)")), ("Mindestens drei Mittelpunkte", lambda k: k.has(ast.For) or k.count(r"np\.(sin|cos)\(") >= 3),
     ("Ein Bild entsteht", lambda k: k.images() >= 1)])

COURSE.lesson("eigener-algorithmus", "Werkstück: dein eigenes Verfahren", "Substrate", """
Zum Schluss ein Verfahren von Grund auf: Linien wachsen, bis sie an eine andere stoßen. Dann entsteht im rechten Winkel eine neue. Die Idee ist von [Substrate](http://www.complexification.net/gallery/machines/substrate/) von Jared Tarbell (2003) bekannt.
Du brauchst ein Gedächtnis: `besetzt` ist eine Menge (set) aller Felder, durch die schon eine Linie läuft. `(3, 5) in besetzt` ist sofort beantwortet, egal wie groß die Menge ist.
""", '''
size(800, 800)
background("#f7f2e8")
stroke("#26221c")
no_fill()
besetzt = set()


def risse(x, y, winkel):
    """Wächst, bis ein Hindernis kommt. Gibt den Endpunkt zurück."""
    start = (x, y)
    for schritt in range(800):
        x += cos(winkel)
        y += sin(winkel)
        if not (0 <= x < width and 0 <= y < height):
            break
    line(*start, x, y)


for i in range(3):
    risse(random(800), random(800), random(TAU))
''', "Lass Linien an besetzten Feldern enden und neue Linien im rechten Winkel aus bestehenden wachsen. Ziel: mindestens 150 Linien.",
"In der Schleife: feld = (int(x), int(y)); if feld in besetzt: break. Merk dir die eigenen Felder zuerst in einer Liste und trag sie erst am Ende ein. Speichere fertige Linien, um zufällige Startpunkte darauf zu wählen.", '''
size(800, 800)
background("#f7f2e8")
stroke("#26221c")
no_fill()
besetzt = set()
linien = []


def risse(x, y, winkel):
    """Wächst, bis ein Hindernis kommt."""
    spur = []
    for schritt in range(1200):
        x += cos(winkel)
        y += sin(winkel)
        feld = (int(x), int(y))
        if not (0 <= x < width and 0 <= y < height) or schritt > 3 and feld in besetzt:
            break
        spur.append((x, y))
    if len(spur) > 6:
        besetzt.update((int(a), int(b)) for a, b in spur)
        linien.append((spur, winkel))
        line(*spur[0], *spur[-1])


for i in range(3):
    risse(random(800), random(800), random(TAU))
for i in range(700):
    spur, winkel = random_choice(linien)
    x, y = random_choice(spur)
    seite = random_choice([-1, 1]) * HALF_PI
    risse(x, y, winkel + seite + random(-0.05, 0.05))
''', [("Ein Gedächtnis für besetzte Felder", lambda k: k.code(r"\bin besetzt|not in \w+|\bin \w+:") and (k.calls("add", "update") >= 1)),
     ("Mindestens 150 Linien", lambda k: len(k.shapes("path")) >= 150)])
