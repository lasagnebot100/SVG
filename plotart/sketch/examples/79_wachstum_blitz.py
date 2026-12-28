"""Wachstum: Blitz und Lichtenberg-Figur"""
# Ein Funke frisst sich durch ein Material und springt dorthin, wo die elektrische Spannung am größten
# ist. So entstehen Blitze und die Adern in Acrylglas (Lichtenberg-Figuren).
# Rechenweg nach Kim, Sewall, Sud und Lin (2007). Reine Linien, daher auch für den Plotter geeignet.
size(800, 800)

form = param("Form", "scheibe", options=[("scheibe", "Scheibe (Lichtenberg)"), ("blitz", "Blitz von oben"),
                                         ("rand", "vom Rand nach innen")])
schritte = param("Schritte", 5000, 200, 8000)
eta = param("Verzweigung (klein = buschig)", 1.4, 0.3, 6.0)
zelle = param("Feinheit", 6, 3, 14)
staerke = param("Strichstärke", 1.0, 0.3, 3.0)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))


def helligkeit(c):
    c = color(c)
    return 0.3 * c.r + 0.59 * c.g + 0.11 * c.b


def scheibe(x, y):
    return dist(x, y, 400, 400) < 370


grund = min(pal, key=helligkeit)
hell = max(pal, key=helligkeit)
mitte = pal[len(pal) // 2]

if form == "blitz":
    blitz = Lightning(width, height, (random(250, 550), 0), eta=eta * 3.2, cell=zelle, pull=(0, 1.5))
    blitz.grow(schritte, until=lambda x, y: y > height - zelle)
elif form == "rand":
    start = [(400 + 366 * cos(w), 400 + 366 * sin(w)) for w in [TWO_PI * i / 7 for i in range(7)]]
    blitz = Lightning(width, height, start, eta=eta, cell=zelle, inside=scheibe)
    blitz.grow(schritte)
else:
    blitz = Lightning(width, height, (400, 400), eta=eta, cell=zelle, inside=scheibe)
    blitz.grow(schritte)

background(grund)
stroke_cap(ROUND)
stroke_join(ROUND)
zweige = blitz.branches
dickster = max(w for *_, w in zweige)
for x1, y1, x2, y2, w in zweige:
    t = log(w + 1) / log(dickster + 1)
    stroke(lerp_color(mitte, hell, t, "oklab"))
    stroke_weight(staerke * (0.7 + 5 * t ** 2.5))
    line(x1, y1, x2, y2)
if form == "blitz":                        # Hauptkanal mit Lichthof
    no_fill()
    for breite, deckkraft in ((26, 0.08), (14, 0.14), (5, 1)):
        stroke(color(hell).alpha(deckkraft))
        stroke_weight(breite * staerke)
        polyline(blitz.main)
