"""Kunstdruck: Linienfeld – feine Linien, die im Druck halten

Dünne Linien wirken im Druck edel, brechen aber unter etwa 0,09 mm aus. Hier ist jede Linie in Millimetern angelegt und
bleibt darüber. Im Fenster „Kunstdruck“ mit dem Ziel „Druckerei“ kommen sie als Vektoren ins PDF, scharf in jeder Größe.
Stell den Regler „Dünnste Linie“ auf 0,05 und sieh dir an, was die Prüfung dazu sagt.
"""
size("A3")

linien = param("Linien", 120, 40, 260)
duenn = param("Dünnste Linie (mm)", 0.12, 0.05, 0.5, 0.01)
dick = param("Dickste Linie (mm)", 0.9, 0.2, 2.5, 0.05)
wirbel = param("Wirbel", 1.0, 0.0, 2.5)

background("#f6f2e8")
no_fill()
rand = 32
mitten = [(random(0.25, 0.75) * width, random(0.2, 0.8) * height, random([-1, 1])) for _ in range(3)]

for i in range(linien):
    y0 = lerp(rand, height - rand, i / (linien - 1))
    staerke = noise(i * 0.09, 3)
    stroke(lerp_color("#1b2a3a", "#b4472e", max(0, staerke - 0.5) * 5))
    stroke_weight(lerp(duenn, dick, constrain((staerke - 0.35) * 3, 0, 1)))
    punkte = []
    for x in range(rand, int(width) - rand + 1, 1):
        y = y0
        for mx, my, r in mitten:
            d = dist(x, y0, mx, my)
            y += r * wirbel * 24 * exp(-(d / 62) ** 2) * sin((x - mx) * 0.045)
        punkte.append((x, constrain(y, rand * 0.7, height - rand * 0.7)))
    polyline(punkte)
