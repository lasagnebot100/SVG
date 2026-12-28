"""Leben: Lenia"""
# Das „Game of Life“ ohne Kästchen: Raum, Zeit und Zustände sind stufenlos. Bei „Wesen“ gleitet ein
# Schwarm über das Feld, die anderen Stile wachsen aus Zufallsflecken.
# 🎮 Interaktiv: gedrückte Maus = Leben aufmalen. Modell: Bert Wang-Chak Chan, arxiv.org/abs/1812.05433
size(800, 800)
animation(frames=300, fps=30)

stil = param("Stil", "wesen", options=[("wesen", "Wesen"), ("zellen", "Zellen"), ("labyrinth", "Labyrinth"),
                                       ("koralle", "Koralle")])
radius = param("Größe", 13, 9, 20)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))

N = 256
feld = Lenia(N, N, style=stil, radius=radius)
feld.step(60)


def draw():
    if mouse_is_pressed:
        feld.paint(mouse_x / width * N, mouse_y / height * N, radius)
    feld.step(param("Schritte je Bild", 2, 1, 8))
    image(colorize(feld.field(), pal), 0, 0, width, height)
