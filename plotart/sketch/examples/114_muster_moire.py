"""Muster: Moiré"""
# Zwei fast gleiche Linienscharen, leicht gegeneinander verschoben: Die großen Formen stehen in keiner von beiden.
# Angeregt von den Moiré-Blättern auf adamfuhrer.com, eigener Code. Nahtlose Schleife, gut für zwei Stifte.
size(800, 800)
animation(frames=240, fps=30)

schar = param("Schar", "ringe", options=[("ringe", "Ringe"), ("strahlen", "Strahlen"), ("wellen", "Wellen")])
anzahl = param("Linien", 60, 15, 140)
abstand = param("Versatz", 26, 0, 120)
staerke = param("Strichstärke", 2.4, 0.4, 6.0)
erste = param("Farbe 1", "#e4352b")
zweite = param("Farbe 2", "#1f4fbf")
papier = param("Papier", "#f6f1e4")


def lage(farbe, dx, dy, dreh):
    stroke(farbe)
    with push():
        translate(400 + dx, 400 + dy)
        rotate(dreh)
        if schar == "ringe":
            for k in range(1, anzahl + 1):
                circle(0, 0, 720 * k / anzahl)
        elif schar == "strahlen":
            for k in range(anzahl * 2):
                a = PI * k / anzahl
                line(20 * cos(a), 20 * sin(a), 360 * cos(a), 360 * sin(a))
        else:
            for k in range(anzahl + 1):
                y = -340 + 680 * k / anzahl
                polyline([(x, y + 26 * sin(x / 62)) for x in range(-340, 341, 8)])


def draw():
    background(papier)
    no_fill()
    blend_mode(MULTIPLY)
    stroke_weight(staerke)
    a = TWO_PI * t
    dreh = 0.07 * sin(a) if schar != "ringe" else 0
    lage(erste, -abstand / 2 * cos(a), -abstand / 2 * sin(a), -dreh)
    lage(zweite, abstand / 2 * cos(a), abstand / 2 * sin(a), dreh)
