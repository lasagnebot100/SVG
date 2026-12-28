"""Mathe: Blattspirale im goldenen Winkel"""
# Sonnenblumen setzen jeden neuen Kern um 137,5° weiter. Dadurch ist überall gleich viel Platz, und das
# Auge sieht Spiralen, deren Zahl immer eine Fibonacci-Zahl ist. Ein kleiner Winkelfehler zerstört das Bild.
# Formel: Helmut Vogel (1979). Reine Vektoren.
size(800, 800)

form = param("Form", "blatt", options=[("blatt", "Blätter"), ("kern", "Kerne"), ("spirale", "Spiralen")])
anzahl = param("Anzahl", 620, 50, 2000)
abweichung = param("Abweichung vom goldenen Winkel (Grad)", 0.0, -1.0, 1.0)
wachstum = param("Wachstum nach außen", 0.5, 0.0, 1.5)
pal = palette(param("Palette", "herbst", options=palettes()))

background(pal[0])
translate(width / 2, height / 2)
abstand = 345 / sqrt(anzahl)
punkte = phyllotaxis(anzahl, abstand, 137.50776 + abweichung)

if form == "spirale":                      # Nachbarn im Abstand von Fibonacci-Zahlen verbinden
    no_fill()
    for schritt, farbe, breite in ((13, pal[1], 1.6), (21, pal[2], 1.6), (34, pal[-1], 2.4)):
        stroke(farbe)
        stroke_weight(breite)
        for s in range(schritt):
            polyline(punkte[s + schritt::schritt])
else:
    no_stroke()
    for i in range(anzahl - 1, 0, -1):     # außen beginnen, innere Blätter liegen oben
        x, y = punkte[i]
        aussen = sqrt(i / anzahl)
        g = abstand * (0.75 + wachstum * aussen)
        fill(color_ramp(pal[1:], aussen, "oklab"))
        if form == "kern":
            circle(x, y, g * 1.25)
            continue
        with push():
            translate(x, y)
            rotate(atan2(y, x))
            stroke(pal[0])
            stroke_weight(1)
            begin_shape()                  # spitzes Blatt, zeigt nach außen
            vertex(-g * 1.4, 0)
            bezier_vertex(-g * 0.6, -g * 1.2, g * 0.7, -g * 0.9, g * 1.7, 0)
            bezier_vertex(g * 0.7, g * 0.9, -g * 0.6, g * 1.2, -g * 1.4, 0)
            end_shape(CLOSE)
