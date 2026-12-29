"""Plotter: Testblatt"""
# Das erste Blatt für einen neuen Plotter, 150 × 100 mm. Mit dem Lineal nachmessen: Das Quadrat hat 50 mm.
# Schließen sich Kreis und Quadrat? Wo beginnen und enden die Striche? Ab welchem Abstand wird die Schraffur dicht?
# Probelauf ohne Gerät: python -m plotart plot 180 --anschluss simulation
size(150, 100, "mm")
background("#fdfcf8")
no_fill()
stroke("#1d2b4f")
stroke_weight(0.4)

rect(5, 5, 140, 90)
stroke_text("Testblatt", 10, 16, 8)
stroke_text("Größe: 50 mm, Kreis und Diagonalen treffen sich in der Mitte", 10, 22, 2.6)

rect(10, 27, 50, 50)                               # Maß und rechte Winkel
circle(35, 52, 50)
line(10, 27, 60, 77)
line(60, 27, 10, 77)

for i in range(51):                                # Lineal
    line(10 + i, 82, 10 + i, 82 + (4 if i % 10 == 0 else 3 if i % 5 == 0 else 1.8))
    if i % 10 == 0:
        stroke_text(str(i), 10 + i, 90.5, 3, align=CENTER)

for i, abstand in enumerate([0.2, 0.3, 0.4, 0.5, 0.7, 1.0]):          # Stiftbreite ablesen
    x = 68 + i * 12.2
    fill_lines(rect_shape(x, 27, 10, 14), "schraffur", abstand, 0)
    stroke_text(f"{abstand}".replace(".", ","), x + 5, 45.5, 3, align=CENTER)

for i in range(12):                                # Heben und Senken: Punkte und kurze Striche
    point_x = 69 + i * 6
    line(point_x, 52, point_x + 0.1, 52)
    line(point_x, 55, point_x + 3, 55)
    line(point_x, 58, point_x, 61)

for i in range(9):                                 # Ecken und enge Kurven, von groß nach klein
    s = 9 - i
    x = 69 + i * 8.1
    polyline([(x, 73), (x + s * 0.35, 73 - s), (x + s * 0.7, 73)])
    circle(x + 3, 81, s * 0.75)
stroke_text("ÄÖÜ äöü ß € 0123456789", 69, 90.5, 4)
