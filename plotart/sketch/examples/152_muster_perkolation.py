"""Muster: Perkolation – der Moment, in dem alles zusammenhängt"""
# Zufällige Felder öffnen sich, bis zu einem bestimmten Anteil. Erst sind es kleine Inseln, bei rund 59,3 %
# schließt sich plötzlich ein Weg von oben bis unten. Der Loop fährt über diesen Umschlag hin und zurück.
size(800, 800)
animation(frames=240, fps=30)

n = param("Zellen", 80, 20, 140)
mitte = param("Mitte", 0.59, 0.3, 0.8)
weite = param("Ausschlag", 0.06, 0.0, 0.3)
form = param("Form", "kreis", options=[("kreis", "Punkte und Wege"), ("quadrat", "Quadrate")])
pal = palette(param("Palette", "bauhaus", options=palettes()))
werte = [[random() for _ in range(n)] for _ in range(n)]
rand = width * 0.05
s = (width - 2 * rand) / n


def draw():
    p = mitte - weite * cos(TWO_PI * t)
    inseln, bruecke = percolation(werte, p=p)
    background(pal[0])
    leise = lerp_color(pal[0], "#808080", 0.35)
    for y in range(n):
        for x in range(n):
            k = inseln[y][x]
            if not k:
                continue
            farbe = pal[1] if k == bruecke else pal[1 + k % (len(pal) - 1)] if k < 9 else leise
            if bruecke and k != bruecke:
                farbe = leise
            px, py = rand + (x + 0.5) * s, rand + (y + 0.5) * s
            if form == "quadrat":
                no_stroke()
                fill(farbe)
                square(px - s / 2, py - s / 2, s * 1.02)
                continue
            stroke(farbe)
            stroke_weight(s * 0.5)
            if x + 1 < n and inseln[y][x + 1]:
                line(px, py, px + s, py)
            if y + 1 < n and inseln[y + 1][x]:
                line(px, py, px, py + s)
            point(px, py)
