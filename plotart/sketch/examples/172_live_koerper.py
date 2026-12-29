"""Live: Körper für cables und TouchDesigner
Ein Schwarm aus Ringen und Kugeln auf einer Schraube. Die verbundenen Programme bekommen keine Aufnahme davon, sondern die Körper selbst, mit Farben und Flächenrichtungen: Dort lassen sie sich frei umkreisen, beleuchten und mit eigenen Formen mischen.
"""
# cables: Patch „4-koerper“. TouchDesigner: Schalter „Körper“ einschalten.
# Feine Körper kosten Tempo: „Feinheit“ bestimmt, wie viele Flächen jede Form hat.
size(900, 900)
animation(frames=240, fps=24)

anzahl = param("Körper", 28, 4, 60)
windung = param("Windungen", 2.0, 0.5, 5.0)
radius = param("Radius", 210, 60, 320)
fein = param("Feinheit", 14, 6, 32)
pal = palette(param("Palette", "candy", options=palettes()))


def draw():
    background(pal[0])
    ambient_light(110)
    directional_light(color(255), 0.4, 0.7, -0.8)
    no_stroke()
    translate(width / 2, height / 2)
    rotate_x(-0.35)
    rotate_y(TAU * t)
    for i in range(anzahl):
        k = i / max(1, anzahl - 1)
        a = TAU * windung * k
        r = radius * (0.45 + 0.55 * sin(PI * k))
        with push():
            translate(cos(a) * r, (k - 0.5) * 620, sin(a) * r)
            rotate_y(-a)
            rotate_x(TAU * (t + k))
            fill(color_ramp(pal[1:], k, "oklab"))
            if i % 2:
                sphere(30, fein)
            else:
                torus(44, 13, fein, max(5, fein // 2))
