"""3D: Polyeder-Familie aus Kurzschrift"""
# John Conways Schreibweise: hinten der Ausgangskörper, davor die Umformungen. „t“ schneidet Ecken ab,
# „s“ verdreht, „w“ wirbelt, „k“ setzt Pyramiden auf. Aus fünf Körpern werden so beliebig viele.
size(900, 900)
animation(frames=240, fps=30)

grund = param("Ausgangskörper", "D", options=[("T", "Tetraeder"), ("C", "Würfel"), ("O", "Oktaeder"),
                                              ("D", "Dodekaeder"), ("I", "Ikosaeder")])
spalten = param("Spalten", 3, 1, 4)
pal = palette(param("Palette", "bauhaus", options=palettes()))
rezepte = ["", "t", "a", "k", "e", "s", "g", "w", "c", "b", "m", "dw", "tk", "ca", "ag", "ww"][:spalten ** 2]
if spalten == 1:
    rezepte = ["w"]
feld = width / spalten
koerper = [conway(r + grund, feld * 0.36) for r in rezepte]


def farben(flaechen):
    """Jede Eckenzahl bekommt ihre eigene Farbe."""
    ecken = sorted({len(f) for f in flaechen})
    return [color(pal[1 + ecken.index(len(f)) % (len(pal) - 1)]) for f in flaechen]


bunt = [farben(f) for _, f in koerper]


def draw():
    background(pal[0])
    ortho()
    ambient_light(120)
    directional_light(color(190), 0.4, 0.8, -0.7)
    stroke(pal[0])
    stroke_weight(1.2)
    for i, (punkte, flaechen) in enumerate(koerper):
        with push():
            translate(feld * (i % spalten + 0.5), feld * (i // spalten + 0.5) - 8)
            rotate_x(0.45)
            rotate_y(TWO_PI * t + i * 0.4)
            mesh(punkte, flaechen, True, bunt[i])
    no_stroke()
    fill(lerp_color(pal[0], "#808080", 0.75))
    text_size(feld * 0.055)
    text_align(CENTER)
    for i, r in enumerate(rezepte):
        text(r + grund, feld * (i % spalten + 0.5), feld * (i // spalten + 1) - feld * 0.035)
