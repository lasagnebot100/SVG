"""Automaten: Gewachsene Körper in 3D"""
# Dieselbe Idee im Raum: 26 Nachbarn statt 8. Aus einem zufälligen Kern wachsen Kristalle, Korallen und Tempel.
size(800, 800)
animation(frames=180, fps=24)

regel = param("Regel", "kristall", options=[("kristall", "Kristall"), ("koralle", "Koralle"), ("architekt", "Architekt"), ("pyro", "Pyro"),
                                            ("amoebe", "Amöbe"), ("wolken", "Wolken")])
runden = param("Generationen", 15, 1, 60)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))
koerper = Automaton3D(param("Würfel je Seite", 33, 11, 61, 2), regel)
koerper.step(runden)
netz = koerper.mesh(520, colors=pal)


def draw():
    background("#12131c")
    lights()
    no_stroke()
    translate(width / 2, height / 2)
    rotate_x(-0.5)
    rotate_y(TAU * t + 0.4)
    mesh(*netz)
