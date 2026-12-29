"""Zwei Strömungen, sauber beschnitten – Linien laufen über das Blatt hinaus, trim() schneidet am Rand

Die Linien beginnen und enden außerhalb des Blatts. So entstehen keine sichtbaren Anfänge.
trim(RAND) schneidet danach alles am Rand ab: echte, kürzere Linien statt einer weißen Fläche darüber.
Zwei Stifte liegen fast gleich übereinander und bilden ein Moiré.
"""
size("A4")
background("#fbf8f1")
no_fill()

RAND = param("Rand (mm)", 18, 5, 50)
LINIEN = param("Linien je Stift", 95, 20, 180)
SCHWUNG = param("Schwung (mm)", 46, 0, 90)
VERSATZ = param("Versatz der Stifte", 0.22, 0.0, 1.0)

for stift, farbe in enumerate(["#1d3fae", "#e2513c"]):
    layer(f"Stift {stift + 1}")
    stroke(farbe)
    stroke_weight(0.3)
    for i in range(LINIEN):
        y0 = map_range(i, 0, LINIEN - 1, -SCHWUNG, height + SCHWUNG)
        punkte = []
        for x in range(-6, int(width) + 8, 2):
            n = noise(x / 85 + stift * VERSATZ, y0 / 120, stift * VERSATZ)
            punkte.append((x, y0 + SCHWUNG * (n - 0.5) * 2.6))
        polyline(punkte)

trim(RAND)
