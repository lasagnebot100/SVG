"""Muster: Lichtbalken"""
# Halbtransparente Balken in Spektralfarben überlagern sich und leuchten, wo viele zusammentreffen.
# Angeregt von „Light bars“ auf linjal.app, eigener Code. Nahtlose Schleife.
size(800, 800)
animation(frames=240, fps=30)

balken = param("Balken", 22, 4, 48)
hoehe = param("Höhe", 330, 60, 700)
neigung = param("Neigung", 0.45, -1.0, 1.0)
wogen = param("Wogen", 60, 0, 200)
leuchten = param("Leuchten", 0.55, 0.1, 1.0)
spektrum = param("Spektrum", 1.0, 0.1, 2.0)
b = 700 / balken


def draw():
    background("#0c0a14")
    no_stroke()
    blend_mode(SCREEN)
    for k in range(balken):
        u = (k + 0.5) / balken - 0.5
        x = 50 + k * b
        for lage in range(3):                     # drei gegeneinander verschobene Farblagen
            y = 400 - u * 500 * neigung + wogen * sin(TWO_PI * (t + u * 1.3 + lage / 3)) + (lage - 1) * hoehe * 0.22
            h = hoehe * (0.75 + 0.25 * cos(TWO_PI * (t - 2 * u + lage / 3))) * (1 - 1.1 * u * u)
            farbe = hsb((200 * spektrum * (u + 0.5) + lage * 95 + 190) % 360, 85, 100)
            fill(linear_gradient(0, y - h / 2, 0, y + h / 2,
                                 [(0, farbe.alpha(0)), (0.5, farbe.alpha(leuchten)), (1, farbe.alpha(0))]))
            rect(x - b * 0.35, y - h / 2, b * 1.7, h, b * 0.3)
