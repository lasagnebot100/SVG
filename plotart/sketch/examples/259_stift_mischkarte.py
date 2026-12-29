"""Stift: Mischkarte für deine Stifte"""
# Probeblatt vor einer großen Zeichnung: Jeder Stift liegt einmal waagrecht über jedem anderen senkrechten. So siehst du,
# welche Farben sich mischen, welche decken und was dein Papier aushält. pen_colors() kennt die Farben einiger Sets.
size("A5")
satz = param("Stifte", "stabilo-88", options=pen_sets())
anzahl = param("Zahl der Stifte", 6, 2, 10)
abstand = param("Linienabstand (mm)", 0.7, 0.3, 2.0)

farben = pen_colors(satz, anzahl)
background("#fdfcf8")
no_fill()
stroke_weight(0.4)
blend_mode(MULTIPLY)
n = len(farben)
feld = 118 / n
x0, y0 = 20, 40
for i, farbe in enumerate(farben):
    stroke(farbe)
    stroke_text(str(i + 1), x0 + (i + 0.5) * feld, y0 - 4, 5, align=CENTER)
    stroke_text(str(i + 1), x0 - 6, y0 + (i + 0.5) * feld + 2, 5, align=CENTER)
    for j in range(n):                             # Spalte: senkrechte Striche, Zeile: waagrechte
        fill_lines(rect_shape(x0 + i * feld + 1, y0 + j * feld + 1, feld - 2, feld - 2), "schraffur", abstand, HALF_PI)
        fill_lines(rect_shape(x0 + j * feld + 1, y0 + i * feld + 1, feld - 2, feld - 2), "schraffur", abstand, 0)
    for k in range(3):                             # Dichte: einfach, doppelt, dreifach so eng
        fill_lines(rect_shape(x0 + i * feld + 1, y0 + 118 + 8 + k * 10, feld - 2, 8), "schraffur", abstand * 1.8 / (k + 1), 0)
