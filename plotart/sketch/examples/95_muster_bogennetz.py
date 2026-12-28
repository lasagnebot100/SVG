"""Muster: Bogennetz"""
# Punkte am Rand eines Quadrats werden durch Bögen verbunden, die sich gemeinsam wölben und wieder strecken.
# Angeregt von den „Arcs“ in Maksim Vasilyevs p5-experiments. Reine Vektoren, nahtlose Schleife.
size(800, 800)
animation(frames=240, fps=30)

boegen = param("Bögen je Seite", 36, 4, 100)
sprung = param("Sprung", 1.0, 0.25, 2.0)
bauch = param("Wölbung", 0.75, 0.0, 1.5)
pal = palette(param("Palette", "ozean", options=palettes()))
R = 600


def rand(s):
    """Punkt auf dem Rand des Quadrats, s = 0 … 4."""
    seite, u = int(s % 4), (s % 1) * R
    return [(u, 0), (R, u), (R - u, R), (0, R - u)][seite]


def draw():
    background(pal[0])
    no_fill()
    stroke_weight(1.6)
    translate(100, 100)
    woelbung = bauch * sin(TWO_PI * t + 0.9)
    for seite in range(4):
        for i in range(boegen):
            u = (i + 0.5) / boegen
            (x1, y1), (x2, y2) = rand(seite + u), rand(seite + 1 + u * sprung)
            stroke(color_ramp(pal[1:], u, "oklab"))
            q = woelbung * (1 - u)                  # senkrecht zur Verbindung ausbeulen
            mx, my = (x1 + x2) / 2 - (y2 - y1) * q, (y1 + y2) / 2 + (x2 - x1) * q
            bezier(x1, y1, lerp(x1, mx, 0.67), lerp(y1, my, 0.67), lerp(x2, mx, 0.67), lerp(y2, my, 0.67), x2, y2)
