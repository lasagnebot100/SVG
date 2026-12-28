"""Ornament: Die 17 Wandmuster"""
# Genau 17 Arten gibt es, ein Muster in zwei Richtungen zu wiederholen. Das Motiv ist nur ein kleines
# Blatt; Drehungen und Spiegelungen der Gruppe machen daraus den Stoff.
size(800, 800)

gruppe = param("Gruppe", "p6m", options=["p1", "p2", "pm", "pg", "cm", "pmm", "pmg", "pgg", "cmm", "p4", "p4m", "p4g",
                                         "p3", "p3m1", "p31m", "p6", "p6m"])
zelle = param("Zellgröße", 200, 80, 400)
pal = palette(param("Palette", "kobalt", options=palettes()))

# Zufällige Blätter in der Grundzelle, für jede Kopie gleich
blaetter = [(random(0.05, 0.6) * zelle, random(0.03, 0.4) * zelle, random(TWO_PI), random(0.12, 0.26) * zelle, i)
            for i in range(param("Blätter", 6, 1, 12))]


def motiv():
    for x, y, richtung, laenge, i in blaetter:
        with push():
            translate(x, y)
            rotate(richtung)
            fill(pal[1 + i % (len(pal) - 1)])
            breite = laenge * 0.32
            begin_shape()
            vertex(0, 0)
            bezier_vertex(laenge * 0.3, -breite, laenge * 0.7, -breite, laenge, 0)
            bezier_vertex(laenge * 0.7, breite, laenge * 0.3, breite, 0, 0)
            end_shape(CLOSE)
            fill(pal[0])
            circle(laenge * 0.45, 0, breite * 0.35)


background(pal[0])
no_stroke()
wallpaper(motiv, gruppe, zelle)
