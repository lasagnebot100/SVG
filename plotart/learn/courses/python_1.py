"""Kurs: Python, Grundlagen. Von der ersten Form bis zum eigenen Werk."""
import ast

from ..look import PyLook
from ..model import Course

COURSE = Course("python-grundlagen", "Python: Grundlagen", "python", 1,
                "Von der ersten Form bis zum eigenen Werk. Du brauchst keine Vorkenntnisse.",
                goal="Du schreibst eigene Skizzen mit Schleifen, Zufall, Reglern und Bewegung.",
                order=10, after="python-aufbau")


def _on_circle(k: PyLook) -> bool:
    pts = [(i.data["cx"], i.data["cy"]) for i in k.shapes("ellipse")]
    if len(pts) < 8:
        return False
    d = sorted(((x - k.sk.width / 2) ** 2 + (y - k.sk.height / 2) ** 2) ** .5 for x, y in pts)
    return d[0] > 20 and d[-1] - d[0] < max(2, d[-1] * .03)


COURSE.lesson("leinwand", "Leinwand und erste Form", "size, background, circle", """
Eine Skizze ist eine Liste von Anweisungen, die von oben nach unten ausgeführt werden. `size(800, 800)` legt die Leinwand fest: 800 breit, 800 hoch.
Der Punkt (0, 0) liegt links oben. x wächst nach rechts, y nach **unten**. 
```
circle(400, 400, 300)
```
zeichnet einen Kreis mit Mittelpunkt (400, 400) und Durchmesser 300.
""", '''
"""Leinwand"""
size(800, 800)
background("#f4f1ea")

circle(400, 400, 300)
''', "Zeichne einen zweiten Kreis in die rechte obere Ecke, also mit großem x und kleinem y.",
"Kopiere die Zeile mit circle und ändere die ersten beiden Zahlen, zum Beispiel auf 650 und 150.", '''
"""Leinwand"""
size(800, 800)
background("#f4f1ea")

circle(400, 400, 300)
circle(650, 150, 120)
''', [("Es gibt mindestens zwei Kreise", lambda k: len(k.shapes("ellipse")) >= 2),
     ("Einer davon liegt rechts oben", lambda k: any(i.data["cx"] > k.sk.width * .55 and i.data["cy"] < k.sk.height * .45
                                                     for i in k.shapes("ellipse")))])

COURSE.lesson("farben", "Füllung und Kontur", "fill, stroke, no_stroke", """
`fill` bestimmt die Füllung, `stroke` die Konturlinie, `stroke_weight` ihre Dicke. Beides gilt **ab dieser Zeile** für alles, was danach kommt.
Farben schreibst du als Namen (`"tomato"`) oder als Hex-Wert (`"#1f5fbf"`). `no_stroke()` schaltet die Kontur ab, `no_fill()` die Füllung.
""", '''
"""Farben"""
size(800, 800)
background("#f4f1ea")

fill("#1f5fbf")
stroke("#1f2226")
stroke_weight(6)
circle(300, 400, 300)
circle(500, 400, 300)
''', "Gib dem zweiten Kreis eine andere Füllfarbe und schalte für beide die Kontur ab.",
"Eine weitere fill-Zeile zwischen den beiden Kreisen gilt nur für den zweiten. no_stroke() muss vor dem ersten Kreis stehen.", '''
"""Farben"""
size(800, 800)
background("#f4f1ea")

no_stroke()
fill("#1f5fbf")
circle(300, 400, 300)
fill("#ff6b4a")
circle(500, 400, 300)
''', [("Zwei verschiedene Füllfarben", lambda k: len(k.fills()) >= 2),
     ("Keine Form hat eine Kontur", lambda k: bool(k.shapes()) and all(i.style.stroke is None for i in k.shapes()))])

COURSE.lesson("variablen", "Variablen und width", "Namen für Werte", """
Eine Variable ist ein Name für einen Wert: `d = 200`. Änderst du die eine Zeile, ändert sich alles, was `d` benutzt.
`width` und `height` kennt plotart schon: die Größe der Leinwand. `width / 2` ist immer die Mitte, egal wie groß das Bild ist.
""", '''
"""Variablen"""
size(800, 800)
background("#101418")
no_stroke()

fill("#ffcf33")
circle(400, 400, 200)
''', "Lege eine Variable d für den Durchmesser an und setze den Kreis mit width und height in die Mitte.",
"Schreibe d = 200 in eine eigene Zeile vor den Kreis. In den Kreis kommen dann width / 2, height / 2 und d.", '''
"""Variablen"""
size(800, 800)
background("#101418")
no_stroke()

d = 200
fill("#ffcf33")
circle(width / 2, height / 2, d)
''', [("Es gibt eine Variable d", lambda k: k.assigns("d")),
     ("width und height kommen vor", lambda k: {"width", "height"} <= {n.id for n in ast.walk(k.tree) if isinstance(n, ast.Name)}),
     ("Der Kreis sitzt in der Mitte", lambda k: any(abs(i.data["cx"] - k.sk.width / 2) < 1 and abs(i.data["cy"] - k.sk.height / 2) < 1
                                                    for i in k.shapes("ellipse")))])

COURSE.lesson("schleife", "Wiederholen mit for", "for, range", """
Hundert Kreise von Hand wären mühsam. Eine Schleife wiederholt die eingerückten Zeilen:
```
for i in range(5):
    circle(100 + i * 150, 400, 100)
```
`i` ist der Reihe nach 0, 1, 2, 3, 4. Deshalb rückt jeder Kreis um 150 weiter. Die Einrückung (vier Leerzeichen) zeigt, was zur Schleife gehört.
""", '''
"""Schleife"""
size(800, 800)
background("#f4f1ea")
no_fill()
stroke("#1f2226")
stroke_weight(3)

circle(400, 400, 60)
''', "Zeichne mit einer Schleife mindestens zehn Kreise mit derselben Mitte, die nach außen größer werden, wie eine Zielscheibe.",
"Der Durchmesser soll von i abhängen, zum Beispiel 60 + i * 60. Vergiss die Einrückung nicht.", '''
"""Schleife"""
size(800, 800)
background("#f4f1ea")
no_fill()
stroke("#1f2226")
stroke_weight(3)

for i in range(12):
    circle(400, 400, 60 + i * 60)
''', [("Die Kreise entstehen in einer Schleife", lambda k: k.in_loop("circle", "ellipse")),
     ("Mindestens zehn verschieden große Kreise", lambda k: len({round(i.data["rx"], 2) for i in k.shapes("ellipse")}) >= 10)])

COURSE.lesson("raster", "Schleife in der Schleife", "Raster", """
Eine Schleife macht eine Reihe. Eine zweite Schleife darin macht aus Reihen ein Raster:
```
for y in range(8):
    for x in range(8):
        circle(50 + x * 100, 50 + y * 100, 60)
```
Die innere Schleife läuft für jede Zeile einmal ganz durch.
""", '''
"""Raster"""
size(800, 800)
background("#1d3557")
no_stroke()
fill("#f1faee")

for x in range(8):
    circle(50 + x * 100, 400, 60)
''', "Mach aus der Reihe ein Raster aus 8 mal 8 Kreisen, das die ganze Leinwand füllt.",
"Setze for y in range(8): davor, rücke die alten Zeilen ein und ersetze 400 durch 50 + y * 100.", '''
"""Raster"""
size(800, 800)
background("#1d3557")
no_stroke()
fill("#f1faee")

for y in range(8):
    for x in range(8):
        circle(50 + x * 100, 50 + y * 100, 60)
''', [("Zwei Schleifen stecken ineinander", lambda k: k.nested_loop()),
     ("Mindestens 64 Formen", lambda k: len(k.shapes()) >= 64),
     ("Sie füllen Breite und Höhe", lambda k: len({round(i.data.get("cy", i.data.get("y", 0))) for i in k.shapes("ellipse", "rect")}) >= 8)])

COURSE.lesson("zufall", "Zufall und Seed", "random, Seed", """
`random(20, 90)` liefert eine Zahl zwischen 20 und 90, jedes Mal eine andere. Trotzdem ergibt derselbe **Seed** immer dasselbe Bild: Er ist der Startwert des Zufalls.
Mit „Würfeln“ unter dem Bild bekommst du einen neuen Seed und damit eine neue Variante.
""", '''
"""Zufall"""
size(800, 800)
background("#f4f1ea")
no_stroke()
fill("#e63946")

for y in range(8):
    for x in range(8):
        circle(50 + x * 100, 50 + y * 100, 60)
''', "Gib jedem Kreis eine zufällige Größe. Würfle danach ein paar Seeds durch.",
"Ersetze die 60 durch random(10, 95).", '''
"""Zufall"""
size(800, 800)
background("#f4f1ea")
no_stroke()
fill("#e63946")

for y in range(8):
    for x in range(8):
        circle(50 + x * 100, 50 + y * 100, random(10, 95))
''', [("random() kommt in der Schleife vor", lambda k: k.in_loop("random")),
     ("Die Kreise sind verschieden groß", lambda k: len({round(i.data["rx"], 2) for i in k.shapes("ellipse")}) >= 20)])

COURSE.lesson("regler", "Regler bauen", "param", """
Statt Zahlen im Code zu ändern, baust du dir Regler:
```
n = param("Anzahl", 8, 2, 30)
```
Das heißt: Name, Startwert, kleinster Wert, größter Wert. Der Regler erscheint unter dem Bild.
""", '''
"""Regler"""
size(800, 800)
background("#f4f1ea")
no_stroke()
fill("#2a9d8f")

n = 8
schritt = width / n
for y in range(n):
    for x in range(n):
        circle((x + 0.5) * schritt, (y + 0.5) * schritt, schritt * 0.8)
''', "Mach aus n einen Regler und baue einen zweiten, der die Größe der Kreise bestimmt.",
"n = param(\"Anzahl\", 8, 2, 30) und groesse = param(\"Größe\", 0.8, 0.1, 1.5). Danach im Kreis schritt * groesse.", '''
"""Regler"""
size(800, 800)
background("#f4f1ea")
no_stroke()
fill("#2a9d8f")

n = param("Anzahl", 8, 2, 30)
groesse = param("Größe", 0.8, 0.1, 1.5)
schritt = width / n
for y in range(n):
    for x in range(n):
        circle((x + 0.5) * schritt, (y + 0.5) * schritt, schritt * groesse)
''', [("Es gibt mindestens zwei Regler", lambda k: len(k.sk.param_specs) >= 2)])

COURSE.lesson("entscheiden", "Entscheiden mit if", "if, else, chance", """
`if` führt Zeilen nur aus, wenn eine Bedingung stimmt, `else` sonst:
```
if random(1) < 0.5:
    circle(x, y, 80)
else:
    square(x, y, 80)
```
`random(1)` liegt zwischen 0 und 1. Kleiner als 0.5 ist es in der Hälfte der Fälle, also entscheidet hier eine Münze.
""", '''
"""Entscheiden"""
size(800, 800)
background("#ffcf33")
no_stroke()
fill("#1f2226")

for y in range(0, 800, 100):
    for x in range(0, 800, 100):
        square(x + 10, y + 10, 80)
''', "Lass bei jedem Feld den Zufall entscheiden, ob ein Quadrat oder ein Kreis erscheint.",
"square misst von der linken oberen Ecke, circle von der Mitte. Der passende Kreis ist circle(x + 50, y + 50, 80).", '''
"""Entscheiden"""
size(800, 800)
background("#ffcf33")
no_stroke()
fill("#1f2226")

for y in range(0, 800, 100):
    for x in range(0, 800, 100):
        if random(1) < 0.5:
            square(x + 10, y + 10, 80)
        else:
            circle(x + 50, y + 50, 80)
''', [("Es gibt eine Entscheidung mit if", lambda k: k.has(ast.If, ast.IfExp)),
     ("Quadrate und Kreise kommen beide vor", lambda k: bool(k.shapes("rect")) and bool(k.shapes("ellipse")))])

COURSE.lesson("palette", "Farbpaletten", "palette, random_choice", """
Eine gute Palette macht viel aus. `palette("…")` liefert eine Liste von Farben, `random_choice(liste)` greift eine heraus:
```
farben = palette("bauhaus")
fill(random_choice(farben))
```
Es gibt viele Paletten, zum Beispiel `"sonnenuntergang"` oder `"ozean"`. Im Studio kannst du auch eigene anlegen oder Farben aus einem Foto holen.
""", '''
"""Palette"""
size(800, 800)
background("#f4f1ea")
no_stroke()
fill("#1f2226")

for y in range(0, 800, 100):
    for x in range(0, 800, 100):
        square(x + 5, y + 5, 90)
''', "Gib jedem Quadrat eine zufällige Farbe aus einer Palette.",
"Die Palette holst du einmal vor der Schleife. fill(random_choice(farben)) gehört in die innere Schleife, direkt vor square.", '''
"""Palette"""
size(800, 800)
background("#f4f1ea")
no_stroke()
farben = palette("bauhaus")

for y in range(0, 800, 100):
    for x in range(0, 800, 100):
        fill(random_choice(farben))
        square(x + 5, y + 5, 90)
''', [("palette() liefert die Farben", lambda k: k.calls("palette") >= 1),
     ("Mindestens drei Farben im Bild", lambda k: len(k.fills()) >= 3)])

COURSE.lesson("noise", "Weicher Zufall", "noise", """
`random` springt wild. `noise(x)` ändert sich **sanft**: Benachbarte Werte liegen nah beieinander, das Ergebnis bleibt zwischen 0 und 1. So entstehen Hügel, Wolken und Wasser.
Wie sanft, bestimmt der Abstand der Eingaben: `noise(x * 0.005)` ergibt weite Hügel, `noise(x * 0.05)` kleine Zacken.
""", '''
"""Noise"""
size(800, 800)
background("#f4f1ea")
stroke("#1f2226")
stroke_weight(3)

for x in range(0, 800, 8):
    line(x, 800, x, random(300, 600))
''', "Ersetze den wilden Zufall durch noise, sodass eine Hügellandschaft entsteht.",
"Die Höhe wird zum Beispiel 300 + noise(x * 0.005) * 300.", '''
"""Noise"""
size(800, 800)
background("#f4f1ea")
stroke("#1f2226")
stroke_weight(3)

for x in range(0, 800, 8):
    line(x, 800, x, 300 + noise(x * 0.005) * 300)
''', [("noise() kommt in der Schleife vor", lambda k: k.in_loop("noise")),
     ("random() wird nicht mehr gebraucht", lambda k: k.calls("random") == 0),
     ("Mindestens 50 Linien", lambda k: len(k.shapes("path")) >= 50)])

COURSE.lesson("drehen", "Verschieben und drehen", "push, translate, rotate", """
`translate(x, y)` verschiebt den Nullpunkt, `rotate(winkel)` dreht alles, was danach kommt. Winkel gibst du mit `radians(45)` in Grad an.
`push()` merkt sich den Zustand, `pop()` holt ihn zurück. Kürzer geht es so:
```
with push():
    translate(400, 400)
    rotate(radians(30))
    rect(-50, -50, 100, 100)
```
""", '''
"""Drehen"""
size(800, 800)
background("#101418")
no_fill()
stroke("#ffcf33")
stroke_weight(2)

with push():
    translate(width / 2, height / 2)
    rect(-200, -200, 400, 400)
''', "Zeichne mindestens zwölf Quadrate übereinander, jedes ein Stück weiter gedreht.",
"Eine Schleife um den with-Block, darin nach translate ein rotate(radians(i * 7.5)).", '''
"""Drehen"""
size(800, 800)
background("#101418")
no_fill()
stroke("#ffcf33")
stroke_weight(2)

for i in range(12):
    with push():
        translate(width / 2, height / 2)
        rotate(radians(i * 7.5))
        rect(-200, -200, 400, 400)
''', [("rotate() kommt in der Schleife vor", lambda k: k.in_loop("rotate")),
     ("Mindestens zwölf Formen", lambda k: len(k.shapes()) >= 12)])

COURSE.lesson("kreisbahn", "Im Kreis anordnen", "sin, cos, TAU", """
Mit `cos` und `sin` wandert ein Punkt auf einem Kreis:
```
x = width / 2 + cos(a) * radius
y = height / 2 + sin(a) * radius
```
`a` ist der Winkel. Eine ganze Runde ist `TAU`. Für 12 gleichmäßig verteilte Punkte ist `a = TAU * i / 12`.
""", '''
"""Kreisbahn"""
size(800, 800)
background("#f4f1ea")
no_stroke()
fill("#6a4c93")

for i in range(12):
    circle(100 + i * 50, 400, 40)
''', "Ordne die Punkte auf einem Kreis um die Mitte an.",
"Berechne in der Schleife zuerst a, dann x und y wie oben. Der Radius kann 300 sein.", '''
"""Kreisbahn"""
size(800, 800)
background("#f4f1ea")
no_stroke()
fill("#6a4c93")

for i in range(12):
    a = TAU * i / 12
    circle(width / 2 + cos(a) * 300, height / 2 + sin(a) * 300, 40)
''', [("sin() und cos() kommen vor", lambda k: k.calls("sin") >= 1 and k.calls("cos") >= 1),
     ("Mindestens acht Punkte, alle gleich weit von der Mitte", lambda k: _on_circle(k))])

COURSE.lesson("funktion", "Eigene Funktionen", "def", """
Was du öfter brauchst, bekommt einen Namen. Eine Funktion ist ein eigener Befehl:
```
def blume(x, y, d):
    circle(x, y, d)
```
Danach zeichnet `blume(200, 300, 80)` eine Blume an dieser Stelle. Die Werte in Klammern heißen Parameter.
""", '''
"""Funktionen"""
size(800, 800)
background("#dfeee3")
no_stroke()

fill("#ff6b9a")
for i in range(6):
    a = TAU * i / 6
    circle(400 + cos(a) * 60, 400 + sin(a) * 60, 80)
fill("#ffcf33")
circle(400, 400, 70)
''', "Pack die Blume in eine Funktion mit x und y und zeichne mindestens fünf davon.",
"def blume(x, y): kommt nach oben, die Zeilen der Blume werden eingerückt, aus 400 wird x und y. Darunter rufst du blume(…) mehrmals oder in einer Schleife auf.", '''
"""Funktionen"""
size(800, 800)
background("#dfeee3")
no_stroke()


def blume(x, y):
    fill("#ff6b9a")
    for i in range(6):
        a = TAU * i / 6
        circle(x + cos(a) * 60, y + sin(a) * 60, 80)
    fill("#ffcf33")
    circle(x, y, 70)


for i in range(7):
    blume(random(100, 700), random(100, 700))
''', [("Es gibt eine eigene Funktion mit Parametern", lambda k: any(isinstance(n, ast.FunctionDef) and len(n.args.args) >= 2 for n in ast.walk(k.tree))),
     ("Mindestens fünf Blumen (35 Kreise)", lambda k: len(k.shapes("ellipse")) >= 35)])

COURSE.lesson("bewegung", "Bewegung", "setup, draw, t", """
Für eine Animation zeichnet `draw()` jedes Bild neu. `animation(frames=120, fps=30)` legt die Länge fest: 120 Bilder, 30 pro Sekunde, also 4 Sekunden.
`t` läuft dabei von 0 bis 1. Benutzt du `t` als Winkel (`TAU * t`), endet die Bewegung genau dort, wo sie begonnen hat: eine Schleife ohne sichtbaren Schnitt.
""", '''
"""Bewegung"""
size(800, 800)
animation(frames=120, fps=30)


def draw():
    background("#101418")
    no_stroke()
    fill("#ffcf33")
    circle(400, 400, 100)
''', "Lass den Kreis eine Runde um die Mitte drehen.",
"a = TAU * t in draw(), danach die Position wie in der Lektion „Im Kreis anordnen“.", '''
"""Bewegung"""
size(800, 800)
animation(frames=120, fps=30)


def draw():
    background("#101418")
    no_stroke()
    fill("#ffcf33")
    a = TAU * t
    circle(400 + cos(a) * 250, 400 + sin(a) * 250, 100)
''', [("draw() benutzt die Zeit (t oder frame_count)", lambda k: k.function("draw") is not None and any(
          isinstance(n, ast.Name) and n.id in ("t", "frame_count", "frameCount") for n in ast.walk(k.function("draw")))),
     ("sin() oder cos() bewegt den Kreis", lambda k: k.calls("sin", "cos") >= 1)])

COURSE.lesson("werk", "Dein erstes Werk", "alles zusammen", """
Du kennst jetzt die wichtigsten Werkzeuge: Formen, Schleifen, Zufall, Regler, Paletten, Drehen und Funktionen. Aus genau diesen Teilen bestehen auch die großen Beispiele.
Wenn dir dein Bild gefällt, mach mit „Eigenes Projekt daraus machen“ im Studio weiter. Dort speicherst du es, exportierst es als PNG oder Video oder schickst es an den Plotter.
""", '''
"""Mein erstes Werk

Hier steht, worum es in dem Bild geht.
"""
size(1000, 1000)
farben = palette("bauhaus")
background("#f4f1ea")
no_stroke()

# Ab hier gehört das Bild dir.
''', "Baue ein eigenes Bild mit einer Schleife, Zufall, einem Regler und einer Palette. Mindestens 30 Formen.",
"Nimm eine Lektion, die dir gefallen hat, und verbinde sie mit einer zweiten. Raster mit gedrehten Formen ist ein guter Anfang.", '''
"""Mein erstes Werk

Quadrate, die nach unten hin immer mehr aus der Ordnung geraten.
"""
size(1000, 1000)
farben = palette("bauhaus")
background("#f4f1ea")
no_stroke()

n = param("Anzahl", 10, 4, 24)
chaos = param("Unordnung", 1.0, 0.0, 3.0)
s = width / (n + 2)

for y in range(n):
    for x in range(n):
        k = y / n * chaos
        with push():
            translate((x + 1.5) * s + random(-s, s) * k * 0.3, (y + 1.5) * s + random(-s, s) * k * 0.3)
            rotate(random(-1, 1) * k)
            fill(random_choice(farben))
            rect(-s * 0.45, -s * 0.45, s * 0.9, s * 0.9)
''', [("Es gibt eine Schleife", lambda k: k.has(ast.For, ast.While)),
     ("Der Zufall spielt mit", lambda k: any("random" in n or "noise" in n or n in ("chance", "gauss", "shuffle") for n in k.names)),
     ("Es gibt einen Regler", lambda k: len(k.sk.param_specs) >= 1),
     ("Mindestens 30 Formen", lambda k: len(k.shapes()) >= 30)])
