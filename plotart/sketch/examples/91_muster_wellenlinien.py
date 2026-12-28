"""Muster: Wellenlinien aus zwei Bildern"""
# Ein Bild steuert, wie hoch die Wellen ausschlagen, ein zweites, wie dicht sie liegen.
# Damit die Wellen dabei nie springen, wird die Frequenz entlang der Zeile aufsummiert (Mittelpunktsregel).
# Idee: exsstas (r/generative, dort als GLSL-Shader in TouchDesigner). Reine Vektoren, nahtlose Schleife.
size(800, 800)
animation(frames=180, fps=30)

motiv = param("Motiv", "strahlen", options=[("strahlen", "Strahlen und Ringe"), ("portrait", "Porträt")])
zeilen = param("Zeilen", 46, 10, 120)
dicht = param("Dichteste Wellen", 75, 10, 160)
hoch = param("Höhe", 1.5, 0.2, 3.0)
strahlen = param("Strahlen", 5, 1, 12)
pal = palette(param("Palette", "nacht", options=palettes()))
bild = load_image("beispiel:portrait") if motiv == "portrait" else None


def helligkeit(c):
    c = color(c)
    return 0.3 * c.r + 0.59 * c.g + 0.11 * c.b


farbe = max(pal[1:], key=lambda c: abs(helligkeit(c) - helligkeit(pal[0])))


def faecher(x, y):                         # Bild 1: rotierende Strahlen
    return 0.5 + 0.5 * cos(strahlen * atan2(y - 0.5, x - 0.5) - TWO_PI * t)


def ringe(x, y):                           # Bild 2: Ringe, die nach außen laufen
    return 0.5 + 0.5 * cos(14 * dist(x, y, 0.5, 0.5) - TWO_PI * t)


def draw():
    background(pal[0])
    no_fill()
    stroke(farbe)
    stroke_weight(1.4)
    translate(50, 50)
    if motiv == "portrait":
        def dunkel(x, y):
            return 1 - bild.brightness(int(x * (bild.width - 1)), int(y * (bild.height - 1)))
        linien = wave_lines(dunkel, dunkel, 700, 700, zeilen, (dicht / 2, dicht), hoch * 0.75, phase=-t)
    else:
        linien = wave_lines(faecher, ringe, 700, 700, zeilen, (4, dicht), hoch, phase=-t)
    for linie in linien:
        polyline(linie)
