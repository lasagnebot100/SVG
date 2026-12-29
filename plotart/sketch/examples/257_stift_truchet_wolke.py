"""Stift: Truchet-Wolke"""
# Dieselben Bögen wie im Sechseck, hier schließt caps=True den Rand mit Halbkreisen: Keine Linie endet am Blattrand.
# Zwei Stifte teilen sich die langen Linienzüge.
size("A5")
kachel = param("Größte Kachel (mm)", 24, 12, 48)
stufen = param("Größen", 3, 1, 5)
linien = param("Linien je kleinster Kachel", 4, 2, 8, step=2)
teilen = param("Teilen", 0.6, 0.0, 1.0)
zweiter = param("Anteil zweiter Stift", 0.12, 0.0, 1.0)

background("#faf7f1")
no_fill()
stroke_weight(0.3)
stroke_cap(ROUND)
spalten, zeilen = int(108 // kachel), int(168 // kachel)
muster = multi_truchet(spalten, zeilen, kachel, stufen, linien, teilen, caps=True,
                       x0=(width - spalten * kachel) / 2, y0=(height - zeilen * kachel) / 2)
for linie in muster:
    stroke("#c2452d" if chance(zweiter) else "#24565a")
    polyline(linie)
