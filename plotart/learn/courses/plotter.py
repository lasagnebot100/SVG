"""Kurs: Zeichnen für den Plotter. Vom ersten Rand bis zum fertigen, zweifarbigen Blatt."""
from ..model import Course

COURSE = Course("plotter", "Zeichnen für den Plotter", "python", 1,
                "Papier, Stift und Linie: Was ein Plotter kann, was er nicht mag, und wie daraus gute Blätter werden.",
                goal="Du planst Blätter in Millimetern, füllst Flächen mit Strichen, trennst Stifte und sparst Leerfahrten.",
                order=20, after="python-aufbau", plotter=True)


def travel(lines) -> float:
    """Way with the pen up, lines in the order they are drawn."""
    return sum(((b[0][0] - a[-1][0]) ** 2 + (b[0][1] - a[-1][1]) ** 2) ** .5 for a, b in zip(lines, lines[1:]))


COURSE.lesson("millimeter", "Millimeter und Rand", 'size("A4")', """
Auf dem Bildschirm zählen Pixel, auf Papier Millimeter. `size("A4")` legt ein Blatt mit 210 × 297 mm an, ab dann ist jede Zahl ein Millimeter. `line(20, 20, 120, 20)` ist also genau 10 cm lang.
Ein Stift braucht einen **Rand**: Das Papier wird festgeklebt oder geklemmt, und viele Plotter kommen nicht bis an die Kante. 15 bis 20 mm sind ein guter Anfang.
""", '''
size("A4")
background("#fdfcf8")
no_fill()
stroke("#1d2b4f")
stroke_weight(0.4)

for i in range(30):
    y = i * 10
    line(0, y, width, y)
''', "Halte ringsum mindestens 15 mm Rand ein und zeichne trotzdem mindestens 20 Linien.",
"Leg rand = 18 an. Die Linien gehen von rand bis width - rand, und y beginnt bei rand.", '''
size("A4")
background("#fdfcf8")
no_fill()
stroke("#1d2b4f")
stroke_weight(0.4)
rand = 18

for i in range(27):
    y = rand + i * 10
    line(rand, y, width - rand, y)
''', [("Das Blatt ist in Millimetern angelegt", lambda k: k.sk.unit == "mm"), ("Mindestens 20 Linien", lambda k: len(k.shapes()) >= 20),
     ("Ringsum 15 mm Rand", lambda k: k.inside(15))])

COURSE.lesson("nur-linien", "Linien statt Flächen", "fill_lines", """
Ein Plotter kennt keine Füllung. `fill("red")` sieht am Bildschirm gut aus, auf dem Papier bleibt nur der Umriss. Dunkelheit entsteht durch viele Striche nebeneinander:
```
fill_lines(circle_shape(105, 100, 80), "schraffur", 1.5, PI / 4)
```
Das heißt: Form, Art, Abstand in mm, Winkel. Arten sind `"schraffur"`, `"kreuz"`, `"spirale"` und `"punkte"`.
""", '''
size("A4")
background("#fdfcf8")
no_stroke()

fill("#1d2b4f")
circle(75, 110, 90)
fill("#c8452f")
circle(135, 180, 90)
''', "Ersetze beide gefüllten Kreise durch Schraffuren mit verschiedenen Winkeln. Es darf keine gefüllte Fläche übrig bleiben.",
"no_fill() und stroke(\"#1d2b4f\"), dann fill_lines(circle_shape(75, 110, 90), \"schraffur\", 1.5, PI / 4). Für den zweiten Kreis stroke(…) und ein anderer Winkel.", '''
size("A4")
background("#fdfcf8")
no_fill()
stroke_weight(0.4)

stroke("#1d2b4f")
fill_lines(circle_shape(75, 110, 90), "schraffur", 1.4, PI / 4)
stroke("#c8452f")
fill_lines(circle_shape(135, 180, 90), "schraffur", 1.4, -PI / 4)
''', [("Keine gefüllten Flächen", lambda k: bool(k.shapes()) and not k.fills()), ("Mindestens zwei Schraffuren", lambda k: k.calls("fill_lines", "hatch") >= 2),
     ("Zwei Farben", lambda k: len({c.hex for c in k.strokes()}) >= 2)])

COURSE.lesson("strichbreite", "Wie eng ist zu eng?", "Strichbreite und Abstand", """
Ein Fineliner mit 0,4 mm zieht eine 0,4 mm breite Linie. Liegen zwei Linien 0,4 mm auseinander, ist die Fläche voll. Noch enger bringt nichts, nur nasses Papier.
Grautöne entstehen, wenn der Abstand wächst: 0,8 mm wirkt mittelgrau, 2 mm hellgrau. `stroke_weight(0.4)` zeigt dir am Bildschirm, wie breit der Stift wirklich ist.
""", '''
size("A5")
background("#fdfcf8")
no_fill()
stroke("#1f2226")
stroke_weight(0.4)
stift = 0.4

for feld in range(6):
    abstand = 0.1
    form = rect_shape(24, 20 + feld * 29, 100, 25)
    fill_lines(form, "schraffur", abstand, 0)
''', "Mach daraus einen Graukeil: sechs Felder von dunkel bis hell, der engste Abstand mindestens so groß wie die Stiftbreite.",
"abstand = stift * (1 + feld * 0.8) ergibt 0,4 mm im ersten und 2 mm im letzten Feld.", '''
size("A5")
background("#fdfcf8")
no_fill()
stroke("#1f2226")
stroke_weight(0.4)
stift = 0.4

for feld in range(6):
    abstand = stift * (1 + feld * 0.8)
    form = rect_shape(24, 20 + feld * 29, 100, 25)
    fill_lines(form, "schraffur", abstand, 0)
''', [("Sechs verschiedene Dichten", lambda k: len(set(_rows(k))) >= 6), ("Nirgends enger als der Stift", lambda k: bool(_rows(k)) and max(_rows(k)) <= 25 / .4 + 2)])


def _rows(k) -> list[int]:
    """Number of horizontal strokes of each filled field, joined at the ends or not."""
    return [len({round(c[-1], 2) for sub in i.data["subpaths"] for c in sub if len(c) > 2}) for i in k.shapes("path")]


COURSE.lesson("stifte", "Ein Durchgang je Stift", "stroke und Ebenen", """
Jede Strichfarbe wird beim Plotten zu einer eigenen **Ebene**: Der Plotter zeichnet alles in der ersten Farbe, hält an, du wechselst den Stift, dann geht es weiter.
Schön wird es, wenn sich zwei Farben überlagern. Ein leichter Versatz ergibt ein Flimmern, das Auge mischt die Farben selbst. Fang mit der hellsten Farbe an, damit ein dunkler Stift die helle Spitze nicht verschmutzt.
""", '''
size("A4")
background("#fdfcf8")
no_fill()
stroke_weight(0.4)

stroke("#2a6fdb")
for i in range(80):
    circle(105, 148, 4 + i * 2)
''', "Zeichne dieselben Ringe noch einmal mit einem zweiten Stift und einem kleinen Versatz.",
"Wiederhole die Schleife mit stroke(\"#e4572e\") und verschieb die Mitte um 3 bis 8 mm, z. B. circle(110, 148, …).", '''
size("A4")
background("#fdfcf8")
no_fill()
stroke_weight(0.4)

stroke("#f2a541")
for i in range(80):
    circle(108, 148, 4 + i * 2)
stroke("#2a6fdb")
for i in range(80):
    circle(102, 148, 4 + i * 2)
''', [("Genau zwei bis vier Stifte", lambda k: 2 <= len({c.hex for c in k.strokes()}) <= 4), ("Die Farben sind versetzt", lambda k: len({(round(i.data["cx"], 1), round(i.data["cy"], 1)) for i in k.shapes("ellipse")}) >= 2),
     ("Mindestens 100 Ringe", lambda k: len(k.shapes("ellipse")) >= 100)])

COURSE.lesson("linienband", "Stoff aus Linien", "Linienbänder", """
Zieh viele Linien nebeneinander und lass sie gemeinsam schwingen. Wo sie zusammenrücken, wird es dunkel, wo sie auseinandergehen, hell. So entsteht der Eindruck von gefaltetem Stoff, ganz ohne Schattierung.
Der Trick ist eine kleine **Verschiebung** von Linie zu Linie: Jede folgt fast derselben Kurve wie ihre Nachbarin, aber ein Stück weiter.
""", '''
size("A4")
background("#fdfcf8")
no_fill()
stroke("#1d2b4f")
stroke_weight(0.35)

for i in range(90):
    x = 25 + i * 160 / 89
    punkte = [(x, y) for y in range(25, 273, 3)]
    polyline(punkte)
''', "Lass die Linien wie ein Vorhang schwingen: Verschieb jeden Punkt seitlich mit sin oder noise, abhängig von y und von i.",
"versatz = sin(y * 0.03 + i * 0.08) * 12 * noise(i * 0.05, y * 0.01). Dann (x + versatz, y). Achte auf den Rand.", '''
size("A4")
background("#fdfcf8")
no_fill()
stroke("#1d2b4f")
stroke_weight(0.35)

for i in range(110):
    x = 40 + i * 130 / 109
    punkte = []
    for y in range(25, 273, 3):
        falte = sin(y * 0.022 + i * 0.09) * 14 + sin(y * 0.05 - i * 0.05) * 5
        punkte.append((x + falte * noise(i * 0.03, y * 0.006) * 1.3, y))
    polyline(punkte)
''', [("Die Linien schwingen", lambda k: k.in_loop("sin", "cos", "noise")), ("Mindestens 60 Linien", lambda k: len(k.shapes("path")) >= 60),
     ("Mindestens 15 mm Rand", lambda k: k.inside(15))])

COURSE.lesson("verdeckt", "Was vorne liegt, verdeckt", "Verdeckte Linien", """
Am Bildschirm übermalt eine gefüllte Form, was dahinter liegt. Der Stift kann nichts übermalen: Er zeichnet auch die Linien, die verdeckt sein sollten.
Bei Landschaften aus Linien hilft ein einfacher Trick. Zeichne von **vorne nach hinten** und merk dir für jede Stelle x die höchste schon gezeichnete Linie. Was darunter liegt, lässt du weg.
```
if y < horizont[x]:
    horizont[x] = y
```
Beim Exportieren gibt es dafür auch den Schalter „Verdeckte Linien entfernen“. Selbst gemacht hast du mehr Einfluss.
""", '''
size("A4")
background("#fdfcf8")
no_fill()
stroke("#1f2226")
stroke_weight(0.4)

for reihe in range(45):
    basis = 260 - reihe * 4.5
    punkte = []
    for x in range(20, 191):
        berg = noise(x * 0.035, reihe * 0.15) ** 2 * 60
        punkte.append((x, basis - berg))
    polyline(punkte)
''', "Entferne die verdeckten Linien: Zeichne nur die Teile, die über allen vorderen Bergen liegen.",
"Vor der Schleife horizont = {x: 999 for x in range(20, 191)}. Liegt y über dem Horizont, kommt der Punkt in die Liste. Sonst zeichnest du die bisherigen Punkte und beginnst eine neue Liste.", '''
size("A4")
background("#fdfcf8")
no_fill()
stroke("#1f2226")
stroke_weight(0.4)
horizont = {x: 999 for x in range(20, 191)}

for reihe in range(45):
    basis = 260 - reihe * 4.5
    punkte = []
    for x in range(20, 191):
        y = basis - noise(x * 0.035, reihe * 0.15) ** 2 * 60
        if y < horizont[x]:
            horizont[x] = y
            punkte.append((x, y))
        else:
            if len(punkte) > 1:
                polyline(punkte)
            punkte = []
    if len(punkte) > 1:
        polyline(punkte)
''', [("Keine Linie läuft durch einen vorderen Berg", lambda k: _hidden_ok(k)), ("Mindestens 40 Linienstücke", lambda k: len(k.shapes("path")) >= 40)])


def _hidden_ok(k) -> bool:
    top, bad = {}, 0
    for line in k.lines():
        for x, y in line:
            x = round(x)
            bad += y > top.get(x, 9e9) + .3
            top[x] = min(y, top.get(x, 9e9))
    return bool(top) and bad == 0


COURSE.lesson("wege", "Kurze Wege", "Reihenfolge und Leerfahrten", """
Zwischen zwei Linien hebt der Plotter den Stift und fährt zum nächsten Anfang. Diese **Leerfahrten** kosten Zeit und sind oft länger als die Zeichnung selbst.
Bei Zeilen hilft es, jede zweite umzudrehen: hin und zurück wie beim Rasenmähen. plotart sortiert beim Plotten auch selbst. Wenn du es im Code mitdenkst, behältst du aber die Reihenfolge, in der Schichten übereinanderliegen.
""", '''
size("A4")
background("#fdfcf8")
no_fill()
stroke("#2f5d3a")
stroke_weight(0.4)

for i in range(80):
    y = 25 + i * 3.1
    punkte = []
    for x in range(20, 191, 2):
        punkte.append((x, y + sin(x * 0.08 + i * 0.2) * 4))
    polyline(punkte)
''', "Dreh jede zweite Linie um, damit der Stift hin und zurück fährt.",
"if i % 2 == 1: punkte.reverse() steht vor polyline. i % 2 ist der Rest beim Teilen durch 2, also abwechselnd 0 und 1.", '''
size("A4")
background("#fdfcf8")
no_fill()
stroke("#2f5d3a")
stroke_weight(0.4)

for i in range(80):
    y = 25 + i * 3.1
    punkte = []
    for x in range(20, 191, 2):
        punkte.append((x, y + sin(x * 0.08 + i * 0.2) * 4))
    if i % 2 == 1:
        punkte.reverse()
    polyline(punkte)
''', [("Mindestens 60 Linien", lambda k: len(k.shapes("path")) >= 60), ("Leerfahrten im Schnitt unter 20 mm", lambda k: travel(k.lines()) / max(1, len(k.lines()) - 1) < 20)])

COURSE.lesson("foto", "Ein Foto in Linien", "Helligkeit wird Welle", """
Ein Plotter kann kein Foto drucken, aber er kann es nachzeichnen. Lass eine Linie quer über das Bild laufen und stärker zittern, wo es dunkel ist. Aus der Nähe siehst du Wellen, aus der Ferne das Bild.
```
dunkel = 1 - img.brightness_at(x / width, y / height)
```
Wichtig ist, dass die Welle rasch schwingt und der Ausschlag von `dunkel` abhängt.
""", '''
size("A4")
background("#fdfcf8")
no_fill()
stroke("#1f2226")
stroke_weight(0.35)
img = load_image("beispiel:kugeln")

for zeile in range(70):
    y = 25 + zeile * 3.5
    punkte = []
    for i in range(700):
        x = 20 + i * 170 / 699
        punkte.append((x, y))
    polyline(punkte)
''', "Lass jede Linie umso stärker schwingen, je dunkler das Bild an dieser Stelle ist.",
"dunkel wie oben berechnen, dann (x, y + sin(i * 1.2) * dunkel * 1.7).", '''
size("A4")
background("#fdfcf8")
no_fill()
stroke("#1f2226")
stroke_weight(0.35)
img = load_image("beispiel:kugeln")

for zeile in range(70):
    y = 25 + zeile * 3.5
    punkte = []
    for i in range(700):
        x = 20 + i * 170 / 699
        dunkel = 1 - img.brightness_at((x - 20) / 170, zeile / 70)
        punkte.append((x, y + sin(i * 1.2) * dunkel * 1.7))
    polyline(punkte)
''', [("Die Helligkeit wird gelesen", lambda k: k.calls("brightness_at", "brightness", "sample", "get") >= 1), ("Die Linien schwingen", lambda k: _wiggle(k)),
     ("Alles bleibt im Rand", lambda k: k.inside(15))])


def _wiggle(k) -> bool:
    spans = [max(p[1] for p in x) - min(p[1] for p in x) for x in k.lines()]
    return bool(spans) and max(spans) > .8


COURSE.lesson("blatt", "Werkstück: ein signiertes Blatt", "alles zusammen", """
Jetzt entsteht ein Blatt, das du plotten kannst: in Millimetern, mit Rand, zwei bis vier Stiften und ohne Füllflächen. Dazu eine kleine Beschriftung in **Einstrich-Schrift**, denn normale Schriften bestehen aus Umrissen und sehen gezeichnet hohl aus.
```
stroke_text("1/25", 20, 285, 3.5)
```
Danach mach mit „Plotter-Projekt daraus machen“ weiter. Dort siehst du, wie lange der Plotter braucht, und kannst eine Probefahrt ansehen, auch ohne Gerät.
""", '''
size("A4")
background("#fdfcf8")
no_fill()
stroke_weight(0.4)
rand = 20

# Hier entsteht dein Blatt.
stroke("#1d2b4f")
rect(rand, rand, width - 2 * rand, height - 2 * rand - 10)
''', "Gestalte ein eigenes Blatt mit mindestens 50 Linien, zwei bis vier Stiften, 15 mm Rand und einer Beschriftung mit stroke_text.",
"Nimm eine Lektion, die dir gefallen hat, und ergänze sie: zweite Farbe, Rand, Beschriftung unten.", '''
size("A4")
background("#fdfcf8")
no_fill()
stroke_weight(0.4)
rand = 20
dichte = param("Linien", 90, 30, 140)

for farbe, versatz in [("#e4572e", 0.0), ("#1d2b4f", 0.55)]:
    stroke(farbe)
    for i in range(dichte):
        a = i / (dichte - 1)
        punkte = []
        for schritt in range(121):
            u = schritt / 120
            x = lerp(rand + 12, width - rand - 12, u)
            y = lerp(50, height - 60, a) + sin(u * TAU + a * 5 + versatz) * 20 * noise(u * 2 + 3, a * 2 + versatz)
            punkte.append((x, y))
        if i % 2:
            punkte.reverse()
        polyline(punkte)

stroke("#1d2b4f")
stroke_text(f"Falten, Seed {seed}", rand, height - 17, 3.5)
''', [("In Millimetern, ohne Füllflächen", lambda k: k.sk.unit == "mm" and not k.fills()), ("Mindestens 50 Linien", lambda k: len(k.shapes("path")) >= 50),
     ("Zwei bis vier Stifte", lambda k: 2 <= len({c.hex for c in k.strokes()}) <= 4), ("Mindestens 15 mm Rand", lambda k: k.inside(15)),
     ("Beschriftung in Einstrich-Schrift", lambda k: k.calls("stroke_text", "line_text") >= 1)])
