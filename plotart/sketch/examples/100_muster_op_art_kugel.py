"""Muster: Op-Art-Kugel"""
# Ein flaches Muster wölbt sich über einer wandernden Linse. bulge() verschiebt jeden Punkt der Kacheln.
# Im Geist der Op-Art der 1960er; angeregt von „Op art“ auf linjal.app, eigener Code. Nahtlose Schleife.
size(800, 800)
animation(frames=240, fps=30)

muster = param("Muster", "schach", options=[("schach", "Schachbrett"), ("wuerfel", "Würfel"), ("streifen", "Streifen")])
felder = param("Felder", 20, 6, 40)
staerke = param("Wölbung", 1.0, -1.0, 1.0)
radius = param("Radius", 300, 80, 400)
wandern = param("Bewegung", 90, 0, 200)
pal = palette(param("Palette", "neon", options=palettes()))
s = 800 / felder


def draw():
    background(pal[0])
    no_stroke()
    mx, my = 400 + wandern * cos(TWO_PI * t), 400 + wandern * sin(TWO_PI * t)

    def flaeche(ecken, farbe):
        weg = []
        for (x0, y0), (x1, y1) in zip(ecken, ecken[1:] + ecken[:1]):
            weg += [bulge(lerp(x0, x1, k / 4), lerp(y0, y1, k / 4), mx, my, radius, staerke) for k in range(4)]
        fill(farbe)
        polygon(weg)

    if muster == "schach":
        for i in range(felder):
            for j in range(felder):
                if (i + j) % 2:
                    nah = max(0, 1 - dist((i + 0.5) * s, (j + 0.5) * s, mx, my) / radius)
                    flaeche([(i * s, j * s), (i * s + s, j * s), (i * s + s, j * s + s), (i * s, j * s + s)],
                            color_ramp(pal[1:], nah, "oklab"))
    elif muster == "streifen":
        for i in range(0, felder * 2, 2):
            x = i * s / 2
            weg = [(x, y) for y in range(-20, 821, 10)] + [(x + s / 2, y) for y in range(820, -21, -10)]
            fill(pal[1 + i // 2 % (len(pal) - 1)])
            polygon([bulge(a, b, mx, my, radius, staerke) for a, b in weg])
    else:
        h = s * 0.866                             # Würfel aus je drei Rauten
        for j in range(-1, int(800 / h) + 2):
            for i in range(-1, felder + 2):
                x, y = (i + j % 2 / 2) * s, j * h
                a = s / sqrt(3)
                p = [(x + a * sin(k * PI / 3), y - a * cos(k * PI / 3)) for k in range(6)]
                for k in range(3):
                    farbe = pal[1 + k % (len(pal) - 1)]
                    flaeche([(x, y), p[(2 * k + 5) % 6], p[(2 * k) % 6], p[(2 * k + 1) % 6]], farbe)
