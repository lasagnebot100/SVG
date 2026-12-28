"""Typografie: Wachsende Schrift"""
# Aus den Umrissen der Buchstaben treiben Ranken, die sich an der Spitze einrollen (angeregt von
# „Caligraft“ von Ricard Marxer). Der Text ist in gleichmäßige Punkte zerlegt, wie mit Geomerative.
# Reine Linien, daher auch für den Plotter geeignet.
size(1000, 700)

wort = param("Text", "Garten")
schrift = param("Schrift", "sans-bold", options=[("sans-bold", "Fette Schrift"), ("linie", "Linienschrift")])
groesse = param("Schriftgröße", 250, 80, 420)
dichte = param("Abstand der Triebe", 13, 5, 40)
laenge = param("Länge der Ranken", 85, 15, 200)
einrollen = param("Einrollen", 1.0, 0.0, 2.5)
stufen = param("Verzweigungen", 2, 0, 3)
pal = palette(param("Palette", "wald", options=palettes()))

background(pal[0])
no_fill()
stroke_cap(ROUND)
punkte = text_points(wort, width / 2, height / 2 + groesse * 0.36, groesse, dichte, font=schrift, align=CENTER)
ranken = tendrils(punkte, laenge, einrollen, stufen)
for linie, stufe in reversed(ranken):      # feine Triebe zuerst, damit die kräftigen oben liegen
    farbe = vary_color(lerp_color(pal[1], pal[2], min(stufe / 2, 1)), 14, 0.2, 0.05)
    n = len(linie)
    for a, b, dick in ((0, n // 2, 2.6), (n // 2 - 1, n, 1.5)):       # zur Spitze hin dünner
        stroke(farbe)
        stroke_weight(max(0.4, dick / (1 + 0.8 * stufe)))
        polyline(linie[a:b])
    if chance(0.12):                       # Blüten an den Spitzen
        x, y = linie[-1]
        no_stroke()
        fill(vary_color(pal[4], 20, 0.2, 0.08))
        circle(x, y, random(4, 9))
        no_fill()
no_stroke()                                # der Text selbst als ruhiger Kern
fill(pal[1])
if schrift == "linie":
    no_fill()
    stroke(pal[1])
    stroke_weight(groesse * 0.05)
    for linie in line_text(wort, width / 2, height / 2 + groesse * 0.36, groesse, CENTER):
        polyline(linie)
else:
    text_font(schrift)
    text_size(groesse)
    text_align(CENTER)
    text(wort, width / 2, height / 2 + groesse * 0.36)
