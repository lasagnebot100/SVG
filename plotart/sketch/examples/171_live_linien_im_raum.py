"""Live: Linien für den Raum
Schwebende Bänder aus dünnen Linien. In plotart bleiben sie flach; cables und TouchDesigner bekommen jede Linie als Geometrie und ziehen sie in die Tiefe, sodass man um sie herumgehen kann.
"""
# cables: Patch „3-linien“, dort „Z Spread“ verstellen. TouchDesigner: Schalter „Linien“ einschalten.
# Weiter hinten im Raum liegt, was in der Skizze zuerst gezeichnet wird.
size(900, 900)
animation(frames=300, fps=30)

linien = param("Linien", 90, 10, 220)
hub = param("Ausschlag", 120, 10, 300)
zoom = param("Noise-Zoom", 1.6, 0.3, 5.0)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))


def draw():
    background("#f5f2ea")
    no_fill()
    stroke_weight(1.4)
    for i in range(linien):
        k = i / max(1, linien - 1)
        stroke(color_ramp(pal[1:], k, "oklab"))
        punkte = []
        for j in range(121):
            u = j / 120
            huelle = sin(PI * u) ** 1.5                      # an den Enden laufen alle Linien zusammen
            n = noise(u * zoom + 0.6 * cos(TAU * t), k * zoom * 0.8, 0.6 * sin(TAU * t)) - 0.5
            y = height / 2 + (k - 0.5) * 420 * huelle + n * 2 * hub * huelle
            punkte.append((60 + u * (width - 120), y))
        polyline(punkte)
