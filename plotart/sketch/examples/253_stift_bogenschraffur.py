"""Stift: Figur in Bogenschraffur"""
# Eine gehende Figur, nur aus gebogenen Linien. Schmale Stellen werden von selbst zum Zickzack, weil bow_hatch()
# die Enden verbindet. Drei Fineliner zeichnen dasselbe leicht versetzt, von hell nach dunkel.
size("A5")
eng, weit = param("Abstand oben (mm)", 0.6, 0.4, 3.0), param("Abstand unten (mm)", 2.6, 0.8, 6.0)
bogen = param("Wölbung", 0.32, -1.0, 1.0)
versatz = param("Versatz der Farben (mm)", 1.2, 0.0, 4.0)
schritt = param("Schrittweite", 1.0, 0.0, 1.8)
stifte = ["#f9c80e", "#f58a1f", "#e0312f"]

background("#fbf7ec")
no_fill()
stroke_weight(0.45)
stroke_join(ROUND)
blend_mode(MULTIPLY)

mx = 72
s = schritt * random(0.85, 1.15)
arm = random(0.8, 1.2)
# Gliedmaßen als Strecken mit einem Radius an jedem Ende: (x1, y1, r1, x2, y2, r2)
teile = [(mx + 1, 35, 9.5, mx + 2, 41, 8.5), (mx + 3, 48, 5, mx + 4, 58, 8),                          # Kopf, Hals
         (mx - 11, 64, 8, mx + 19, 66, 8), (mx + 3, 66, 17, mx + 5, 96, 14), (mx + 5, 96, 14, mx + 6, 112, 15),   # Rumpf
         (mx - 13, 66, 6.5, mx - 17 - 3 * arm, 92, 4.5), (mx - 17 - 3 * arm, 92, 4.5, mx - 15 - 5 * arm, 116, 3.4),
         (mx + 21, 68, 6.5, mx + 31 + 3 * arm, 90, 4.5), (mx + 31 + 3 * arm, 90, 4.5, mx + 41 + 7 * arm, 110, 3.4),
         (mx - 1, 114, 9, mx - 3 - 4 * s, 148, 6), (mx - 3 - 4 * s, 148, 6, mx + 1 - 8 * s, 184, 4),
         (mx + 13, 114, 9, mx + 17 + 5 * s, 148, 6), (mx + 17 + 5 * s, 148, 6, mx + 18 + 11 * s, 183, 4),
         (mx + 1 - 8 * s, 186, 3.4, mx - 8 - 8 * s, 188, 2.6), (mx + 18 + 11 * s, 185, 3.4, mx + 9 + 11 * s, 188, 2.6)]


def innen(x, y):
    """Liegt der Punkt in einem der Teile?"""
    for x1, y1, r1, x2, y2, r2 in teile:
        dx, dy = x2 - x1, y2 - y1
        u = constrain(((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy), 0, 1)
        if dist(x, y, x1 + dx * u, y1 + dy * u) < lerp(r1, r2, u):
            return True
    return False


linien = bow_hatch(innen, (eng, weit), bogen, angle=-0.5, ragged=2.2, box=(10, 15, width - 8, height - 10))
for i, farbe in enumerate(stifte):
    stroke(farbe)
    for linie in linien:
        polyline([(x + (i - 1) * versatz, y - (i - 1) * versatz * 0.25) for x, y in linie])
