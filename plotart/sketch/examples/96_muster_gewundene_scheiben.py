"""Muster: Gewundene Scheiben"""
# Scheiben werden nach außen immer größer und drehen sich jeweils ein Stück weiter. „Spirale“ legt sie auf
# eine Spirale, „Verschachtelt“ steckt sie wie Matrjoschkas ineinander. Kleine Winkel, große Wirkung.
# Angeregt von „Spiral“ und „Circles“ in Maksim Vasilyevs p5-experiments. Reine Vektoren, nahtlose Schleife.
size(800, 800)
animation(frames=300, fps=30)

art = param("Art", "spirale", options=[("spirale", "Spirale"), ("innen", "Verschachtelt")])
ecken = param("Ecken (2 = Kreis)", 2, 2, 8)
anzahl = param("Scheiben", 260, 20, 500)
winkel = param("Winkel je Scheibe", 89.4, 0.0, 180.0)
windung = param("Atmen", 1.2, 0.0, 6.0)
wellen = param("Farbwellen", 4, 1, 10)
pal = palette(param("Palette", "neon", options=palettes()))


def scheibe(x, y, r, dreh):
    if ecken == 2:
        circle(x, y, 2 * r)
    else:
        polygon([(x + r * cos(dreh + TWO_PI * k / ecken), y + r * sin(dreh + TWO_PI * k / ecken)) for k in range(ecken)])


def draw():
    background(pal[0])
    stroke(pal[0])
    stroke_weight(1.2)
    translate(width / 2, height / 2)
    schritt = winkel + windung * sin(TWO_PI * t)
    if art == "spirale":
        for i in range(anzahl):            # außen liegt oben
            s = (i + 1) / anzahl
            w = radians(i * schritt)
            fill(color_ramp(pal[1:], 0.5 + 0.5 * sin(TWO_PI * (s * wellen - t)), "oklab"))
            scheibe(cos(w) * s * 520, sin(w) * s * 520, s * 62, w)
        return
    n, x, y = min(anzahl, 90), 0, 0
    for i in range(n):                     # jede Scheibe berührt die nächstgrößere von innen
        r = 380 * (1 - i / n)
        fill(color_ramp(pal[1:], 0.5 + 0.5 * sin(TWO_PI * (i / n * wellen - t)), "oklab"))
        scheibe(x, y, r, radians(i * schritt))
        w = radians(i * schritt * 0.13)
        x, y = x + cos(w) * 380 / n, y + sin(w) * 380 / n
