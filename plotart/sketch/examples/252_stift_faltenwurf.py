"""Stift: Faltenwurf in drei Farben"""
# Drei Stifte zeichnen denselben Stoff, jeder um eine Spur verschoben. In den Falten decken sich die Linien,
# auf den Flächen laufen sie auseinander: Der Stoff schillert. Lange Zeichnung, am besten auf glattem Papier.
size("A4")
linien = param("Linien je Stift", 150, 60, 260)
tiefe = param("Tiefe der Falten", 1.25, 0.2, 2.5)
breite = param("Breite der Falten", 0.2, 0.08, 0.6)
schiller = param("Verschiebung der Farben", 0.035, 0.0, 0.2)
farben = param("Farben", "nacht", options=[("nacht", "Violett, Türkis, Blau"), ("glut", "Gelb, Orange, Rot"),
                                           ("wald", "Hellgrün, Ocker, Tanne")])
stifte = {"nacht": ["#33bfc9", "#a04cc0", "#2f2aa0"], "glut": ["#f7c21a", "#f28a1e", "#d3222f"],
          "wald": ["#8cc63f", "#d19a2a", "#12463c"]}[farben]

background("#fbf8ee")
no_fill()
stroke_weight(0.35)
blend_mode(MULTIPLY)
translate(16, 16)
stoff = random_int(1, 10 ** 6)                     # gleicher seed = gleicher Stoff für alle Stifte
for i, farbe in enumerate(stifte):
    stroke(farbe)
    for linie in cloth_lines(width - 32, height - 32, linien, tiefe, breite, angle=-0.7, stretch=5,
                             drift=i * schiller, seed=stoff):
        polyline(linie)
