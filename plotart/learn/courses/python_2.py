"""Kurs: Python, Aufbau. Listen, Kurven, Rekursion, Noise-Felder, Klassen, Bewegung."""
import ast

from ..model import Course

COURSE = Course("python-aufbau", "Python: Aufbau", "python", 2,
                "Die Werkzeuge, aus denen die meisten generativen Werke bestehen: Listen, Kurven, Rekursion, Noise und Simulation.",
                goal="Du baust Muster und kleine Simulationen, die nach dir aussehen und nicht nach einer Vorlage.",
                order=20, after="python-profi")

COURSE.lesson("listen", "Listen merken sich etwas", "append, for … in", """
Eine Liste sammelt Werte: `punkte = []` ist leer, `punkte.append((x, y))` hängt einen Punkt an.
Danach kannst du die Punkte mehrmals verwenden, zum Beispiel jeden mit jedem verbinden:
```
for x1, y1 in punkte:
    for x2, y2 in punkte:
        line(x1, y1, x2, y2)
```
Mit `dist(x1, y1, x2, y2)` misst du den Abstand. So verbindest du nur Punkte, die nah beieinander liegen.
""", '''
size(800, 800)
background("#101418")
fill("#ffcf33")
no_stroke()

for i in range(90):
    x = random(60, 740)
    y = random(60, 740)
    circle(x, y, 8)
''', "Merk dir alle Punkte in einer Liste und verbinde Punkte, die weniger als etwa 120 Pixel voneinander entfernt sind.",
"Zuerst in der Schleife punkte.append((x, y)). Danach zwei Schleifen über punkte und darin: if dist(x1, y1, x2, y2) < 120:", '''
size(800, 800)
background("#101418")

punkte = []
for i in range(90):
    punkte.append((random(60, 740), random(60, 740)))

stroke("#5f7fa8")
for x1, y1 in punkte:
    for x2, y2 in punkte:
        if dist(x1, y1, x2, y2) < 120:
            line(x1, y1, x2, y2)

no_stroke()
fill("#ffcf33")
for x, y in punkte:
    circle(x, y, 8)
''', [("Die Punkte stehen in einer Liste", lambda k: k.calls("append") >= 1 or k.has(ast.ListComp)),
     ("dist() misst den Abstand", lambda k: k.calls("dist") >= 1),
     ("Mindestens 40 Verbindungen", lambda k: len(k.shapes("path")) >= 40)])

COURSE.lesson("kurven", "Eigene Formen aus Punkten", "begin_shape, curve", """
Zwischen `begin_shape()` und `end_shape()` setzt du Punkte mit `vertex(x, y)`. plotart verbindet sie der Reihe nach, `end_shape(close=True)` schließt die Form.
Liegen die Punkte auf einem Kreis und schwankt der Radius ein wenig, entsteht ein Kieselstein:
```
r = 200 + noise(cos(a) + 5, sin(a) + 5) * 120
```
Weil `cos(a)` und `sin(a)` nach einer Runde wieder am Anfang sind, schließt sich die Form ohne Knick.
""", '''
size(800, 800)
background("#e9e4d8")
no_fill()
stroke("#1f2226")
stroke_weight(2)

begin_shape()
for i in range(120):
    a = TAU * i / 120
    r = 250
    vertex(400 + cos(a) * r, 400 + sin(a) * r)
end_shape(close=True)
''', "Lass den Radius mit noise schwanken und zeichne mindestens zehn Formen ineinander, wie die Jahresringe eines Baumes.",
"Eine Schleife for ring in range(20): außen herum. Der Grundradius wächst mit ring, und ring * 0.1 kommt als dritte Angabe in noise.", '''
size(800, 800)
background("#e9e4d8")
no_fill()
stroke("#1f2226")
stroke_weight(2)

for ring in range(22):
    begin_shape()
    for i in range(120):
        a = TAU * i / 120
        r = 10 + ring * 14 + noise(cos(a) + 5, sin(a) + 5, ring * 0.08) * ring * 7
        vertex(400 + cos(a) * r, 400 + sin(a) * r)
    end_shape(close=True)
''', [("noise() verändert den Radius", lambda k: k.in_loop("noise")), ("Mindestens zehn Formen", lambda k: len(k.shapes("path")) >= 10)])

COURSE.lesson("verlaufen", "Werte umrechnen", "map_range, lerp_color", """
`map_range(wert, a, b, c, d)` rechnet einen Bereich in einen anderen um. Aus x zwischen 0 und 800 wird zum Beispiel eine Größe zwischen 5 und 60:
```
d = map_range(x, 0, 800, 5, 60)
```
`lerp_color(farbe1, farbe2, t)` mischt zwei Farben: Bei `t = 0` ist es die erste, bei `t = 1` die zweite. So hängt eine Farbe von der Lage ab.
""", '''
size(800, 800)
background("#fbf7ef")
no_stroke()
fill("#1f5fbf")

for y in range(20, 800, 40):
    for x in range(20, 800, 40):
        circle(x, y, 26)
''', "Lass die Kreise von links nach rechts größer werden und die Farbe von oben nach unten von Blau nach Orange wechseln.",
"In der inneren Schleife: d = map_range(x, 0, 800, 4, 40) und fill(lerp_color(\"#1f5fbf\", \"#ff8a3d\", y / height)).", '''
size(800, 800)
background("#fbf7ef")
no_stroke()

for y in range(20, 800, 40):
    for x in range(20, 800, 40):
        d = map_range(x, 0, 800, 4, 40)
        fill(lerp_color("#1f5fbf", "#ff8a3d", y / height))
        circle(x, y, d)
''', [("Mindestens zehn verschiedene Größen", lambda k: len({round(i.data["rx"], 1) for i in k.shapes("ellipse")}) >= 10),
     ("Mindestens zehn Farbtöne", lambda k: len({c.hex for c in k.fills()}) >= 10)])

COURSE.lesson("kacheln", "Kacheln, die zusammenpassen", "Truchet-Muster", """
Eine Kachel mit zwei Viertelbögen trifft den Rand immer genau in der Mitte der Seiten. Dreht man jede Kachel zufällig, passen die Bögen trotzdem aneinander und es entstehen lange, verschlungene Wege.
```
arc(x, y, s, s, 0, HALF_PI)
arc(x + s, y + s, s, s, PI, PI + HALF_PI)
```
Das ist die eine Lage. Bei der anderen sitzen die Bögen in den Ecken rechts oben und links unten. Solche Muster heißen [Truchet-Kacheln](https://en.wikipedia.org/wiki/Truchet_tile): Sébastien Truchet untersuchte 1704 Kacheln aus zwei Dreiecken, die Fassung mit Bögen stammt von Cyril Stanley Smith (1987).
""", '''
size(800, 800)
background("#1d3557")
no_fill()
stroke("#f1faee")
stroke_weight(8)
s = 50

for y in range(0, 800, s):
    for x in range(0, 800, s):
        arc(x, y, s, s, 0, HALF_PI)
        arc(x + s, y + s, s, s, PI, PI + HALF_PI)
''', "Lass jede Kachel zufällig eine der beiden Lagen wählen.",
"if chance(0.5): die beiden vorhandenen Bögen, else: arc(x + s, y, s, s, HALF_PI, PI) und arc(x, y + s, s, s, PI + HALF_PI, TAU).", '''
size(800, 800)
background("#1d3557")
no_fill()
stroke("#f1faee")
stroke_weight(8)
s = 50

for y in range(0, 800, s):
    for x in range(0, 800, s):
        if chance(0.5):
            arc(x, y, s, s, 0, HALF_PI)
            arc(x + s, y + s, s, s, PI, PI + HALF_PI)
        else:
            arc(x + s, y, s, s, HALF_PI, PI)
            arc(x, y + s, s, s, PI + HALF_PI, TAU)
''', [("Der Zufall entscheidet", lambda k: k.has(ast.If, ast.IfExp) and k.calls("chance", "random", "random_choice", "random_int") >= 1),
     ("Beide Lagen kommen vor", lambda k: k.calls("arc") >= 3 or k.calls("rotate", "scale") >= 1),
     ("Mindestens 200 Bögen", lambda k: len(k.shapes()) >= 200)])

COURSE.lesson("rekursion", "Eine Funktion ruft sich selbst auf", "Rekursion, Baum", """
Ein Ast trägt zwei kleinere Äste, und jeder davon wieder zwei. Genau so schreibt man es:
```
def ast(laenge, tiefe):
    if tiefe == 0:
        return
    line(0, 0, 0, -laenge)
    translate(0, -laenge)
    with push():
        rotate(0.4)
        ast(laenge * 0.75, tiefe - 1)
```
`tiefe` zählt herunter. Bei 0 hört die Funktion auf, sonst liefe sie endlos (Fehler P501).
""", '''
size(800, 800)
background("#f4f1ea")
stroke("#2b2118")


def ast(laenge, tiefe):
    if tiefe == 0:
        return
    stroke_weight(tiefe)
    line(0, 0, 0, -laenge)
    translate(0, -laenge)
    with push():
        rotate(0.4)
        ast(laenge * 0.75, tiefe - 1)


translate(400, 760)
ast(180, 9)
''', "Gib jedem Ast einen zweiten Zweig nach links und bring ein wenig Zufall in Winkel oder Länge.",
"Kopiere den with-Block und verwende rotate(-0.4). Aus 0.4 wird zum Beispiel random(0.2, 0.6).", '''
size(800, 800)
background("#f4f1ea")
stroke("#2b2118")


def ast(laenge, tiefe):
    if tiefe == 0:
        return
    stroke_weight(tiefe)
    line(0, 0, 0, -laenge)
    translate(0, -laenge)
    with push():
        rotate(random(0.2, 0.6))
        ast(laenge * random(0.65, 0.82), tiefe - 1)
    with push():
        rotate(-random(0.2, 0.6))
        ast(laenge * random(0.65, 0.82), tiefe - 1)


translate(400, 760)
ast(180, 9)
''', [("Die Funktion ruft sich selbst auf", lambda k: k.recursive()), ("Der Baum hat mindestens 200 Äste", lambda k: len(k.shapes("path")) >= 200),
     ("Der Zufall spielt mit", lambda k: k.calls("random", "random_gaussian", "noise") >= 1)])

COURSE.lesson("packen", "Kreise ohne Überschneidung", "Kreispackung", """
Die Regel ist einfach: Würfle einen Punkt. Passt dort ein Kreis hin, ohne einen anderen zu berühren? Dann behalte ihn, sonst verwirf ihn.
```
frei = min([dist(x, y, a, b) - r for a, b, r in kreise], default=100)
```
`frei` ist der Platz bis zum nächsten Kreis. Ist er groß genug, wird daraus der neue Radius. So füllen sich die Lücken von selbst mit immer kleineren Kreisen.
""", '''
size(800, 800)
background("#0f1a14")
no_stroke()
kreise = []

for versuch in range(3000):
    x, y = random(800), random(800)
    r = random(4, 60)
    if versuch < 150:
        kreise.append((x, y, r))

for x, y, r in kreise:
    fill("#8fd694")
    circle(x, y, r * 2)
''', "Sorge dafür, dass kein Kreis einen anderen überschneidet, und fülle das Bild mit mindestens 200 Kreisen.",
"Berechne frei wie oben, dazu r = min(frei, 60). Nur wenn r > 4 ist, kommt der Kreis in die Liste.", '''
size(800, 800)
background("#0f1a14")
no_stroke()
kreise = []

for versuch in range(6000):
    x, y = random(800), random(800)
    frei = min([dist(x, y, a, b) - r for a, b, r in kreise], default=60)
    r = min(frei - 1, 60)
    if r > 3:
        kreise.append((x, y, r))

for x, y, r in kreise:
    fill(lerp_color("#8fd694", "#ffcf33", r / 60))
    circle(x, y, r * 2)
''', [("Mindestens 200 Kreise", lambda k: len(k.shapes("ellipse")) >= 200), ("Keiner überschneidet einen anderen", lambda k: _free(k))])


def _free(k) -> bool:
    c = [(i.data["cx"], i.data["cy"], i.data["rx"]) for i in k.shapes("ellipse")]
    return len(c) > 1 and all((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 >= (a[2] + b[2] - .5) ** 2 for i, a in enumerate(c) for b in c[:i])


COURSE.lesson("schrift", "Schrift als Material", "text_points", """
`text_points("Hallo", 400, 500, size=260, align=CENTER)` liefert Punkte entlang der Buchstaben, jeweils mit x, y und Richtung der Kante. Damit wird Schrift zu Formen, die du verändern kannst.
Jeden Punkt kannst du verschieben, vergrößern oder als Ausgangspunkt für eine Linie nehmen.
""", '''
size(1000, 600)
background("#ff6b4a")
no_stroke()
fill("#1f2226")

for x, y, richtung in text_points("ART", 500, 440, size=420, align=CENTER, spacing=9):
    circle(x, y, 5)
''', "Setz dein eigenes Wort ein und lass von jedem Punkt eine kurze Linie weggehen, deren Richtung aus noise kommt.",
"In der Schleife: a = noise(x * 0.01, y * 0.01) * TAU * 2, dann line(x, y, x + cos(a) * 40, y + sin(a) * 40). Davor stroke(…).", '''
size(1000, 600)
background("#ff6b4a")
stroke("#1f2226")
stroke_weight(1.5)

for x, y, richtung in text_points("LINZ", 500, 420, size=340, align=CENTER, spacing=5):
    a = noise(x * 0.008, y * 0.008) * TAU * 2
    line(x, y, x + cos(a) * 45, y + sin(a) * 45)
''', [("Ein eigenes Wort", lambda k: k.calls("text_points") >= 1 and '"ART"' not in k.source and "'ART'" not in k.source),
     ("Mindestens 200 Linien", lambda k: len(k.shapes("path")) >= 200), ("noise() gibt die Richtung vor", lambda k: k.in_loop("noise"))])

COURSE.lesson("teilchen", "Viele Teilchen", "Klassen", """
Eine **Klasse** fasst zusammen, was zu einem Ding gehört: seine Werte und was es kann.
```
class Teilchen:
    def __init__(self):
        self.x = random(width)
        self.y = random(height)

    def bewegen(self):
        self.y += 2
```
`__init__` läuft beim Anlegen, `self` ist das Teilchen selbst. Mit `[Teilchen() for i in range(100)]` entstehen hundert davon, jedes mit eigenen Werten.
""", '''
size(700, 700)
animation(frames=150, fps=30)


class Teilchen:
    def __init__(self):
        self.x = random(width)
        self.y = random(height)
        self.tempo = random(1, 4)

    def zeichnen(self):
        circle(self.x, self.y, self.tempo * 3)


schnee = [Teilchen() for i in range(150)]


def draw():
    background("#16213e")
    no_stroke()
    fill(255)
    for s in schnee:
        s.zeichnen()
''', "Bring den Schnee zum Fallen: Schreib eine Methode bewegen und ruf sie in draw() auf. Unten angekommen, beginnt eine Flocke wieder oben.",
"def bewegen(self): self.y += self.tempo, danach if self.y > height: self.y = 0. In draw() kommt s.bewegen() vor s.zeichnen().", '''
size(700, 700)
animation(frames=150, fps=30)


class Teilchen:
    def __init__(self):
        self.x = random(width)
        self.y = random(height)
        self.tempo = random(1, 4)

    def bewegen(self):
        self.y += self.tempo
        self.x += sin(self.y * 0.02) * 0.6
        if self.y > height:
            self.y = 0

    def zeichnen(self):
        circle(self.x, self.y, self.tempo * 3)


schnee = [Teilchen() for i in range(150)]


def draw():
    background("#16213e")
    no_stroke()
    fill(255)
    for s in schnee:
        s.bewegen()
        s.zeichnen()
''', [("Die Klasse hat eine weitere Methode", lambda k: any(len([m for m in c.body if isinstance(m, ast.FunctionDef)]) >= 3
                                                        for c in ast.walk(k.tree) if isinstance(c, ast.ClassDef))),
     ("Sie verändert die Lage", lambda k: any(isinstance(n, (ast.AugAssign, ast.Assign)) and isinstance(getattr(n, "target", None) or n.targets[0], ast.Attribute)
                                              for f in k.functions() if f.name != "__init__" for n in ast.walk(f))),
     ("draw() ruft mindestens zwei Methoden auf", lambda k: k.function("draw") is not None and len({
         n.func.attr for n in ast.walk(k.function("draw")) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}) >= 2)])

COURSE.lesson("stroemung", "Strömungsbilder", "Noise als Richtung", """
Nimm `noise(x, y)` als **Winkel**, und jeder Ort bekommt eine Richtung, wie Wind auf einer Wetterkarte. Setz einen Punkt aus und lass ihn viele kleine Schritte in diese Richtung gehen:
```
a = noise(x * 0.003, y * 0.003) * TAU * 2
x += cos(a) * 4
y += sin(a) * 4
```
Die Spur wird eine Linie. Hunderte Spuren ergeben ein Strömungsbild (Flow Field), eines der bekanntesten Verfahren der generativen Kunst.
""", '''
size(800, 800)
background("#f4f1ea")
no_fill()
stroke("#1f2226")

for i in range(400):
    x, y = random(800), random(800)
    spur = [(x, y)]
    for schritt in range(60):
        x += 4
        spur.append((x, y))
    polyline(spur)
''', "Lass die Linien der Strömung folgen und gib ihnen mindestens drei Farben.",
"Ersetze x += 4 durch die drei Zeilen von oben. Für die Farbe: farben = palette(\"ozean\") und vor polyline stroke(random_choice(farben)).", '''
size(800, 800)
background("#f4f1ea")
no_fill()
farben = palette("ozean")

for i in range(700):
    x, y = random(800), random(800)
    spur = [(x, y)]
    for schritt in range(60):
        a = noise(x * 0.003, y * 0.003) * TAU * 2
        x += cos(a) * 4
        y += sin(a) * 4
        spur.append((x, y))
    stroke(random_choice(farben))
    stroke_weight(random(0.5, 2.5))
    polyline(spur)
''', [("noise() bestimmt die Richtung", lambda k: k.in_loop("noise") and k.calls("cos", "sin") >= 2), ("Mindestens 200 Linien", lambda k: len(k.shapes("path")) >= 200),
     ("Mindestens drei Farben", lambda k: len({c.hex for c in k.strokes()}) >= 3)])

COURSE.lesson("bild-lesen", "Ein Foto als Ausgangspunkt", "load_image, brightness_at", """
`img = load_image("beispiel:kugeln")` lädt ein Bild, das mitgeliefert ist. Eigene Bilder ziehst du später einfach ins Studio.
`img.brightness_at(u, v)` sagt, wie hell es an einer Stelle ist: 0 ist Schwarz, 1 Weiß. `u` und `v` gehen von 0 bis 1, egal wie groß das Foto ist. Aus Helligkeit wird Größe, und schon hast du ein Raster wie im Zeitungsdruck.
""", '''
size(800, 800)
background("#fbf7ef")
no_stroke()
fill("#1f2226")
img = load_image("beispiel:kugeln")

for y in range(5, 800, 10):
    for x in range(5, 800, 10):
        circle(x, y, 5)
''', "Mach die Punkte dort groß, wo das Bild dunkel ist, und klein, wo es hell ist.",
"h = img.brightness_at(x / width, y / height) in der inneren Schleife. Der Durchmesser ist dann (1 - h) * 12.", '''
size(800, 800)
background("#fbf7ef")
no_stroke()
fill("#1f2226")
img = load_image("beispiel:kugeln")

for y in range(5, 800, 10):
    for x in range(5, 800, 10):
        h = img.brightness_at(x / width, y / height)
        circle(x, y, (1 - h) * 12)
''', [("Die Helligkeit wird gelesen", lambda k: k.calls("brightness_at", "brightness", "get", "sample", "grid") >= 1),
     ("Die Punkte sind verschieden groß", lambda k: len({round(i.data["rx"], 1) for i in k.shapes("ellipse")}) >= 12)])

COURSE.lesson("projekt", "Werkstück: eine Serie", "feature, Seed", """
Eine **Serie** besteht aus vielen Bildern mit derselben Regel, aber verschiedenem Zufall. Gute Serien haben Merkmale, die mal so, mal so ausfallen:
```
form = random_choice(["Kreis", "Quadrat"], weights=[8, 2])
feature("Form", form)
```
Hier ist jedes fünfte Bild eines mit Quadraten. `feature()` schreibt das Merkmal dazu. Im Studio kannst du später viele Seeds auf einmal exportieren.
""", '''
size(900, 900)
farben = palette("bauhaus")
background("#f4f1ea")
no_stroke()

for i in range(40):
    fill(random_choice(farben))
    circle(random(900), random(900), random(20, 200))
''', "Gib deiner Serie mindestens zwei Merkmale mit feature() und baue das Bild daraus auf. Würfle danach ein paar Seeds durch.",
"Merkmale können Form, Palette, Dichte oder Richtung sein. Wähl sie am Anfang mit random_choice und verwende sie weiter unten in if-Abfragen.", '''
size(900, 900)
name = random_choice(["bauhaus", "ozean", "wald"])
form = random_choice(["Kreis", "Quadrat"], weights=[7, 3])
dichte = random_choice(["locker", "dicht"])
feature("Palette", name)
feature("Form", form)
feature("Dichte", dichte)

farben = palette(name)
background("#f4f1ea")
no_stroke()
n = 6 if dichte == "locker" else 14
s = width / (n + 1)

for y in range(n):
    for x in range(n):
        d = s * random(0.3, 1.1)
        fill(random_choice(farben))
        if form == "Kreis":
            circle((x + 1) * s, (y + 1) * s, d)
        else:
            square((x + 1) * s - d / 2, (y + 1) * s - d / 2, d)
''', [("Mindestens zwei Merkmale", lambda k: len(k.sk.features) >= 2), ("Eine Entscheidung im Code", lambda k: k.has(ast.If, ast.IfExp)),
     ("Mindestens 20 Formen", lambda k: len(k.shapes()) >= 20)])
