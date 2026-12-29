"""Stift: Linienstoff"""
# Senkrechte Linien schieben sich zu weichen Falten zusammen, dort wird die Farbe dunkel. Ein einziger Stift genügt.
# cloth_lines() liefert waagrechte Linien; hier sind x und y vertauscht, die Seiten bleiben wellig.
size("A5")
linien = param("Linien", 95, 40, 180)
tiefe = param("Tiefe der Falten", 0.7, 0.0, 1.6)
breite = param("Breite der Falten", 0.3, 0.1, 0.8)
farbe = param("Stift", "#1f5a5e")

background("#faf7f1")
no_fill()
stroke(farbe)
stroke_weight(0.3)
blend_mode(MULTIPLY)

hoch, quer = 166, 96
for linie in cloth_lines(hoch, quer, linien, tiefe, breite, angle=0.75, stretch=3.2, cut=False):
    polyline([((width - quer) / 2 + y, (height - hoch) / 2 + x) for x, y in linie])
