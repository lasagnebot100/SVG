"""Kurs: Ohne Code. Bilder nur mit Reglern gestalten, am Ende die erste Zahl im Code ändern."""
from ..model import Course

COURSE = Course("ohne-code", "Bilder gestalten ohne Code", "python", 0,
                "Du ziehst Regler und siehst sofort, was passiert. Erst ganz am Schluss änderst du eine Zahl im Code.",
                goal="Du verstehst Anzahl, Zufall, Seed, Farbe und Rhythmus und hast dein erstes Plotter-Blatt vorbereitet.",
                order=1, after="python-grundlagen")


def near(k, name, lo, hi):
    v = k.value(name)
    return v is not None and lo <= v <= hi


COURSE.lesson("erste-regler", "Die ersten Regler", "Anzahl und Größe", """
Dieses Bild besteht aus Kreisen in einem Raster. Unter dem Bild siehst du **Regler**. Jeder verändert eine Eigenschaft, das Bild wird sofort neu gezeichnet.
Generative Kunst heißt: Du zeichnest nicht jede Form selbst, sondern legst Regeln fest. Der Computer führt sie aus.
""", '''
size(800, 800)
background("#f4f1ea")
no_stroke()
fill("#1f5fbf")
n = param("Anzahl", 4, 2, 24)
groesse = param("Größe", 0.4, 0.1, 1.4)
s = width / n
for y in range(n):
    for x in range(n):
        circle((x + 0.5) * s, (y + 0.5) * s, s * groesse)
''', "Mach daraus ein dichtes Muster: mindestens 12 Kreise je Reihe, und so groß, dass sie einander berühren.",
"Zwei Kreise berühren einander, sobald die Größe 1 erreicht.", {"Anzahl": 14, "Größe": 1.05},
[("Mindestens 12 Kreise je Reihe", lambda k: near(k, "Anzahl", 12, 99)),
 ("Die Kreise berühren einander", lambda k: near(k, "Größe", 0.999, 9))], nocode=True)

COURSE.lesson("ordnung-chaos", "Ordnung und Chaos", "Zufall dosieren", """
Hier drehen und verschieben sich Quadrate zufällig. Der Regler „Unordnung“ bestimmt, wie stark.
Dieses Bild geht auf eine Idee von Georg Nees zurück: Sein Werk [„Schotter“](https://collections.vam.ac.uk/item/O221321/schotter-print-nees-georg/) (um 1968) lässt eine Ordnung von oben nach unten zerfallen. Es wurde mit einem Plotter gezeichnet.
""", '''
size(700, 1000)
background("#fbfaf6")
no_fill()
stroke("#1f2226")
stroke_weight(2)
spalten = param("Spalten", 12, 4, 20)
chaos = param("Unordnung", 0.0, 0.0, 2.0)
verlauf = param("Nach unten mehr", False)
s = (width - 120) / spalten
zeilen = int((height - 120) / s)
for y in range(zeilen):
    for x in range(spalten):
        k = chaos * (y / zeilen if verlauf else 0.5)
        with push():
            translate(60 + (x + 0.5) * s + random(-s, s) * k * 0.4, 60 + (y + 0.5) * s + random(-s, s) * k * 0.4)
            rotate(random(-1, 1) * k)
            rect(-s / 2, -s / 2, s, s)
''', "Bau „Schotter“ nach: oben ordentlich, nach unten immer mehr Durcheinander.",
"Schalte „Nach unten mehr“ ein und erhöhe dann die Unordnung.", {"Unordnung": 1.3, "Nach unten mehr": True},
[("Die Unordnung wächst nach unten", lambda k: k.value("Nach unten mehr") is True),
 ("Man sieht sie deutlich (mindestens 0,8)", lambda k: near(k, "Unordnung", 0.8, 9))], nocode=True)

COURSE.lesson("farbklang", "Farben zusammenstellen", "Palette und Verteilung", """
Eine **Palette** ist eine Gruppe von Farben, die gut zusammenpassen. Meist wirkt ein Bild ruhiger, wenn eine Farbe überwiegt und eine andere nur selten als Akzent vorkommt.
Mit „Würfeln“ bekommst du dieselbe Regel mit neuem Zufall. Die Zahl daneben heißt **Seed**: Derselbe Seed ergibt immer dasselbe Bild.
""", '''
size(800, 800)
name = param("Palette", "mono", options=["mono", "bauhaus", "ozean", "sonnenuntergang", "wald", "risograph"])
akzent = param("Akzent", 0.0, 0.0, 1.0)
n = param("Streifen", 8, 4, 40)
farben = palette(name)
background(farben[0])
no_stroke()
h = height / n
for i in range(n):
    x = 0
    while x < width:
        b = random(20, 220)
        fill(random_choice(farben[1:]) if chance(akzent) else farben[1])
        rect(x, i * h, b, h + 1)
        x += b + (random(10, 60) if chance(0.4) else 0)
''', "Wähl eine bunte Palette und lass den Akzent zwischen 10 und 40 Prozent der Flächen erscheinen. Würfle ein paarmal.",
"Der Regler „Akzent“ geht von 0 bis 1, also sind 25 Prozent 0,25.", {"Palette": "ozean", "Akzent": 0.25, "Streifen": 16},
[("Eine bunte Palette", lambda k: k.value("Palette") not in (None, "mono")),
 ("Akzent zwischen 0,1 und 0,4", lambda k: near(k, "Akzent", 0.0999, 0.4001))], nocode=True)

COURSE.lesson("wellen", "Aus Linien wird Landschaft", "Noise", """
Alle Linien folgen einem sanften Zufall, dem **Noise**. Er springt nicht, sondern steigt und fällt wie Hügel.
„Weite“ bestimmt, wie breit die Hügel sind. „Höhe“ bestimmt, wie weit sie ausschlagen.
""", '''
size(800, 1000)
background("#101418")
stroke("#f4f1ea")
stroke_weight(2)
fill("#101418")
linien = param("Linien", 12, 5, 90)
hoehe = param("Höhe", 10, 0, 220)
weite = param("Weite", 0.03, 0.002, 0.03)
for i in range(linien):
    y = 200 + i * (height - 280) / linien
    begin_shape()
    for x in range(80, width - 79, 5):
        mitte = 1 - abs(x - width / 2) / (width / 2 - 80)
        vertex(x, y - noise(x * weite, i * 0.18) * hoehe * smoothstep(0, 0.6, mitte))
    end_shape()
''', "Forme eine Berglandschaft aus mindestens 40 Linien mit weiten, hohen Hügeln.",
"Weite Hügel bekommst du, wenn „Weite“ klein ist, etwa 0,01. Die Höhe soll über 100 liegen.", {"Linien": 60, "Höhe": 160, "Weite": 0.011},
[("Mindestens 40 Linien", lambda k: near(k, "Linien", 40, 999)), ("Hügel höher als 100", lambda k: near(k, "Höhe", 100, 999)),
 ("Weite unter 0,015", lambda k: near(k, "Weite", 0, 0.015))], nocode=True)

COURSE.lesson("bewegung", "Ein Bild, das atmet", "Animation und Rhythmus", """
Dieses Bild bewegt sich. Jeder Punkt schwingt gleich, aber ein wenig **versetzt**. Aus vielen kleinen Verzögerungen entsteht eine Welle.
Ist der Versatz 0, bewegen sich alle gleichzeitig. Die Animation läuft im Kreis: Das letzte Bild passt genau zum ersten.
""", '''
size(700, 700)
animation(frames=90, fps=30)


def draw():
    n = param("Punkte", 13, 5, 25)
    versatz = param("Versatz", 0.0, 0.0, 3.0)
    hub = param("Ausschlag", 0.3, 0.0, 1.0)
    background("#16213e")
    no_stroke()
    fill("#ffcf33")
    s = width / (n + 1)
    for y in range(n):
        for x in range(n):
            d = dist(x, y, (n - 1) / 2, (n - 1) / 2) / n
            circle((x + 1) * s, (y + 1) * s, s * (0.45 + hub * 0.5 * sin(TAU * (t - d * versatz))))
''', "Stell die Regler so ein, dass eine Welle von der Mitte nach außen läuft.",
"Die Welle entsteht durch den Versatz. Ab etwa 1 sieht man sie gut.", {"Versatz": 1.4, "Ausschlag": 0.8},
[("Die Punkte schwingen versetzt", lambda k: near(k, "Versatz", 0.7, 9)), ("Der Ausschlag ist gut sichtbar", lambda k: near(k, "Ausschlag", 0.4, 9))], nocode=True)

COURSE.lesson("plotterblatt", "Ein Blatt für den Plotter", "Millimeter, Rand, Dichte", """
Ein Plotter führt einen echten Stift über Papier. Deshalb zählen hier **Millimeter** statt Pixel, und es gibt nur Linien, keine Flächen.
Wichtig ist der Rand, damit der Stift nicht über das Papier hinausfährt. Und die Dichte: Liegen Linien enger als die Strichbreite, läuft die Tinte zusammen und das Papier wellt sich.
""", '''
size("A4")
background("#fdfcf8")
no_fill()
stroke("#1d2b4f")
stroke_weight(0.4)
rand = param("Rand (mm)", 0, 0, 40)
abstand = param("Abstand (mm)", 0.2, 0.2, 5.0)
welle = param("Welle (mm)", 8, 0, 25)
y = rand + welle
while y < height - rand - welle + 0.001:
    punkte = []
    for i in range(121):
        x = lerp(rand, width - rand, i / 120)
        punkte.append((x, y + sin(i / 120 * TAU * 2 + y * 0.03) * welle * noise(x * 0.02, y * 0.01)))
    polyline(punkte)
    y += abstand
''', "Bereite das Blatt vor: mindestens 15 mm Rand und zwischen 1 und 3 mm Abstand.",
"Schieb zuerst den Rand auf 15 oder mehr, dann den Abstand auf etwa 1,5.", {"Rand (mm)": 18, "Abstand (mm)": 1.5, "Welle (mm)": 14},
[("Rand mindestens 15 mm", lambda k: near(k, "Rand (mm)", 15, 99)), ("Abstand zwischen 1 und 3 mm", lambda k: near(k, "Abstand (mm)", 0.999, 3.001)),
 ("Alle Linien bleiben auf dem Blatt", lambda k: k.inside(10))], nocode=True)

COURSE.lesson("erste-zahl", "Die erste Zahl im Code", "Vom Regler zum Code", """
Hinter jedem Bild steht Text, der **Code**. Er wird von oben nach unten gelesen. Zeilen mit `#` am Anfang sind Notizen für Menschen.
Du musst noch nichts auswendig können. Such eine Zahl oder eine Farbe, ändere sie und schau, was passiert. Kaputtmachen kannst du nichts: „Neu beginnen“ stellt alles wieder her.
""", '''
size(800, 800)
background("#f4f1ea")
no_fill()
stroke_weight(3)

# So viele Ringe
ringe = 6

# Farbe der Ringe
stroke("#1f2226")

for i in range(ringe):
    circle(400, 400, 60 + i * 640 / ringe)
''', "Ändere im Code die Anzahl der Ringe auf mindestens 20 und die Farbe auf eine andere.",
"Ersetze die 6 hinter „ringe =“ durch 24. Als Farbe geht zum Beispiel stroke(\"tomato\").", '''
size(800, 800)
background("#f4f1ea")
no_fill()
stroke_weight(3)

# So viele Ringe
ringe = 24

# Farbe der Ringe
stroke("tomato")

for i in range(ringe):
    circle(400, 400, 60 + i * 640 / ringe)
''', [("Mindestens 20 Ringe", lambda k: len(k.shapes("ellipse")) >= 20),
     ("Eine andere Farbe", lambda k: bool(k.strokes()) and all(c.hex.lower() != "#1f2226" for c in k.strokes()))])
