"""Simulation: Entmischung"""
# Zwei Flüssigkeiten sind verrührt und trennen sich wie Öl und Wasser. Aus feinem Rauschen werden Labyrinthe
# oder Tropfen, die immer größer werden. „Anhalten“ friert die Breite ein, wie bei Mustern aus Kunststoffketten.
# Das Bild ist nahtlos kachelbar. 🎮 Maus = Tropfen zugeben. Gleichung: Cahn und Hilliard (1958)
size(800, 800)
animation(frames=300, fps=30)

anteil = param("Anteil", 0.5, 0.25, 0.75)
anhalten = param("Anhalten", 0.0, 0.0, 0.06)
breite = param("Weichheit", 2.0, 1.0, 5.0)
vorlauf = param("Vorlauf", 120, 0, 2000)
stil = param("Stil", "linien", options=[("linien", "Höhenlinien (Vektoren)"), ("flaeche", "Fläche")])
pal = palette(param("Palette", "kobalt", options=palettes()))

N = 160 if stil == "linien" else 256
gemisch = PhaseSeparation(N, N, mix=anteil, width=breite, stop=anhalten)
gemisch.step(vorlauf)


def draw():
    if mouse_is_pressed:
        gemisch.paint(mouse_x / width * N, mouse_y / height * N, 9)
    gemisch.step(param("Schritte je Bild", 3, 1, 20))
    if stil == "flaeche":
        image(colorize(gemisch.field(), pal, mode="oklab"), 0, 0, width, height)
        return
    background(pal[0])
    no_fill()
    k = width / (N - 1)
    stufen = [0.12, 0.3, 0.5, 0.7, 0.88]
    for i, stufe in enumerate(stufen):
        stroke(color_ramp(pal[1:], i / (len(stufen) - 1), "oklab"))
        stroke_weight(1.2 + 1.4 * (i == 2))
        for linie in contour_lines(gemisch.field().tolist(), [stufe], 0, 0, k):
            polyline(linie)
