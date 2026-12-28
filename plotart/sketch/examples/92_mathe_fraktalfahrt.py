"""Mathe: Fraktal-Fahrt mit wandernder Palette"""
# Ein Julia-Fraktal, dessen Parameter c einer weichen Bewegungskurve folgt, während die Farben durch das Bild
# wandern. Die Kurve ist geschlossen, deshalb läuft die Animation nahtlos.
size(800, 800)
animation(frames=360, fps=30)

fahrt = param("Fahrt", "wirbel", options=[("wirbel", "Wirbel"), ("blitze", "Blitze"), ("rand", "Am Rand der Mandelbrot-Menge")])
zoom = param("Zoom", 1.1, 0.5, 6.0)
baender = param("Farbbänder", 5, 1, 20)
farbtempo = param("Farbdurchläufe", 2, 0, 8)
tiefe = param("Iterationen", 160, 40, 600)
aufloesung = param("Auflösung", 400, 100, 1000)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))

wege = {"wirbel": [(-0.80, 0.156), (-0.74, 0.18), (-0.70, 0.27), (-0.75, 0.11)],
        "blitze": [(-0.40, 0.60), (-0.16, 0.80), (0.0, 0.70), (-0.20, 0.68)],
        # knapp außerhalb der großen Herzform
        "rand": [(1.04 * (0.5 * cos(w) - 0.25 * cos(2 * w)), 1.04 * (0.5 * sin(w) - 0.25 * sin(2 * w)))
                 for w in (0.35 + i * (TWO_PI - 0.7) / 11 for i in range(12))]}


def draw():
    c = motion_curve(wege[fahrt], t)
    feld = julia(aufloesung, aufloesung, c, zoom=zoom * motion_curve([1, 1.35, 1.1, 1.5], t), max_iter=tiefe)
    if hasattr(feld, "shape"):             # Bänder außen und innen gleichmäßiger verteilen
        feld = feld ** 0.5
    image(colorize(feld, pal, cycles=baender, inside=pal[0], mode="oklab", shift=farbtempo * t), 0, 0, width, height)
