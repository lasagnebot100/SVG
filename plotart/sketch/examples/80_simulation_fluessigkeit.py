"""Simulation: Tinte im Wasser"""
# Farbige Strahlen mischen sich in einer Flüssigkeit und rollen sich zu Wirbeln ein.
# 🎮 Interaktiv: Maus ziehen = umrühren und Farbe zugeben. Verfahren: Jos Stam, Stable Fluids (1999)
size(800, 800)
animation(frames=360, fps=30)

strahlen = param("Strahlen", 4, 1, 6)
kraft = param("Kraft", 0.5, 0.1, 2.0)
wirbel = param("Wirbel", 0.25, 0.0, 0.8)
verblassen = param("Verblassen", 0.002, 0.0, 0.03)
vorlauf = param("Vorlauf", 140, 0, 300)
pal = palette(param("Palette", "risograph", options=palettes()))

N = 180                                    # Feldgröße: mehr = feiner, aber langsamer
wasser = Fluid(N, N, swirl=wirbel, fade=verblassen)


def schritt(zeit):
    """Düsen am Rand, die langsam hin und her schwenken."""
    for i in range(strahlen):
        w = TWO_PI * i / strahlen + 0.4
        x, y = N / 2 + cos(w) * N * 0.38, N / 2 + sin(w) * N * 0.38
        richtung = w + PI + 0.7 * sin(zeit * 0.05 + i * 2)
        wasser.paint(x, y, cos(richtung) * kraft, sin(richtung) * kraft, pal[1 + i % (len(pal) - 1)], radius=7)
    wasser.step()


for vorher in range(vorlauf):
    schritt(vorher - vorlauf)


def draw():
    if mouse_is_pressed:
        k = N / width
        wasser.paint(mouse_x * k, mouse_y * k, (mouse_x - pmouse_x) * k * 0.5, (mouse_y - pmouse_y) * k * 0.5,
                     pal[-1], radius=8)
    schritt(frame_count)
    image(wasser.image(pal[0]), 0, 0, width, height)
