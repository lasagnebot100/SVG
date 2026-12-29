"""Verbinden: Blätter in Ebenen, für Inkscape, Illustrator, Affinity und Figma
Eine Wiese aus klaren Flächen in wenigen Farben. In einem Zeichenprogramm liegt jede Farbe in einer eigenen Ebene. Was du dort verschiebst, umfärbst, löschst oder dazuzeichnest, kommt nach dem Speichern hierher zurück, und die Regler funktionieren weiter.
"""
# Rechts „Verbinden“ > „Inkscape, Illustrator, Affinity“ öffnen und die Zeichnung im Programm öffnen.
# Dort ein Blatt verschieben und speichern: plotart hängt unten apply_edits(...) an.
size(900, 1200)
pal = palette(param("Palette", "bauhaus", options=palettes()))
stiele = param("Stiele", 7, 2, 14)
blaetter = param("Blätter je Stiel", 9, 3, 16)
breite = param("Breite der Blätter", 0.34, 0.12, 0.6)
schwung = param("Schwung", 70, 0, 180)

papier, farben = pal[0], pal[1:]
background(papier)
no_stroke()


def blatt(x, y, winkel, lang, dicke):
    """Ein Blatt aus zwei Bögen, die Spitze zeigt in Richtung winkel."""
    dx, dy = cos(winkel) * lang, sin(winkel) * lang
    nx, ny = -sin(winkel) * lang * dicke, cos(winkel) * lang * dicke
    begin_shape()
    vertex(x, y)
    bezier_vertex(x + dx * 0.25 + nx, y + dy * 0.25 + ny, x + dx * 0.75 + nx, y + dy * 0.75 + ny, x + dx, y + dy)
    bezier_vertex(x + dx * 0.75 - nx, y + dy * 0.75 - ny, x + dx * 0.25 - nx, y + dy * 0.25 - ny, x, y)
    end_shape(CLOSE)


fill(farben[0])
circle(width * random(0.3, 0.7), height * 0.3, 430)

for s in range(stiele):
    x0 = width * (s + 0.5) / stiele + random(-25, 25)
    hoch = random(0.55, 0.88) * height
    bogen = random(-schwung, schwung)
    farbe = farben[1 + s % max(1, len(farben) - 1)]

    def ort(k):
        return x0 + bogen * sin(k * PI * 0.8), height + 20 - hoch * k

    no_fill()
    stroke(farbe)
    stroke_weight(5)
    polyline([ort(k / 40) for k in range(41)])
    no_stroke()
    fill(farbe)
    for i in range(blaetter):
        k = 0.22 + 0.72 * i / blaetter
        x, y = ort(k)
        lang = 165 * (1.12 - k) + 25
        seite = 1 if i % 2 else -1
        blatt(x, y, -HALF_PI + seite * (0.95 - 0.35 * k), lang, breite)
    x, y = ort(1)
    blatt(x, y + 30, -HALF_PI, 110, breite)
