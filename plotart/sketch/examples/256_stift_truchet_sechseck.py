"""Stift: Truchet-Bögen im Sechseck"""
# Kacheln in drei Größen, aber überall derselbe Linienabstand: Große Fächer gehen ohne Bruch in kleine Knäuel über.
# clip_lines() schneidet das Muster auf ein Sechseck zu. Die Bögen sind so lang wie möglich verbunden.
size("A5")
kachel = param("Größte Kachel (mm)", 32, 16, 64)
stufen = param("Größen", 4, 1, 5)
linien = param("Linien je kleinster Kachel", 4, 2, 8, step=2)
teilen = param("Teilen", 0.55, 0.0, 1.0)
rund = param("Ecken", 6, 3, 12)
farbe = param("Stift", "#8a2467")

background("#faf7f1")
no_fill()
stroke(farbe)
stroke_weight(0.3)
stroke_cap(ROUND)
radius = 62
spalten = ceil(2 * radius / kachel) + 1
x0, y0 = width / 2 - spalten * kachel / 2, height / 2 - spalten * kachel / 2
form = [(width / 2 + sin(TWO_PI * i / rund) * radius, height / 2 - cos(TWO_PI * i / rund) * radius) for i in range(rund)]


def dichte(x, y):
    """Kleine Kacheln sammeln sich in Nestern."""
    return constrain(teilen + 1.6 * (noise(x * 0.035, y * 0.035) - 0.5), 0, 1)


muster = multi_truchet(spalten, spalten, kachel, stufen, linien, dichte, x0=x0, y0=y0)
for linie in clip_lines(muster, form):
    polyline(linie)
