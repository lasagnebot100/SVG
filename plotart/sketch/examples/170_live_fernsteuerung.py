"""Live: Fernsteuerung aus cables und TouchDesigner
Eine Blüte aus Linien, deren Regler von außen bewegt werden. Verbundene Programme sehen jeden Regler dieser Skizze und können ihn verschieben; dazu schicken sie eigene Werte, hier die Lage der Maus.

Ohne Verbindung atmet das Bild von selbst.
"""
# cables: Patch „2-regler“ öffnen. TouchDesigner: im Baustein „plotart“ die Seite „Skizze“.
# osc(name, standard) liest einen Wert von außen. Solange keiner kommt, gilt der Standard.
size(800, 800)
animation(frames=360, fps=30)

blaetter = param("Blätter", 7, 2, 16)
oeffnung = param("Öffnung", 0.55, 0.05, 1.0)
drehung = param("Drehung", 0.0, 0.0, 1.0)
ringe = param("Ringe", 34, 6, 70)
pal = palette(param("Palette", "eis", options=palettes()))


def draw():
    background(pal[0])
    zug_x = osc("/cables/maus_x", osc("/td/maus_x", 0.5 + 0.35 * sin(TAU * t)))
    zug_y = osc("/cables/maus_y", osc("/td/maus_y", 0.5 + 0.35 * cos(TAU * t)))
    translate(width / 2, height / 2)
    rotate(drehung * TAU + TAU * t / blaetter)
    no_fill()
    for i in range(ringe):
        k = (i + 1) / ringe
        stroke(color_ramp(pal[1:], k, "oklab"))
        stroke_weight(0.8 + 1.6 * (1 - k))
        punkte = []
        for j in range(241):
            a = TAU * j / 240
            welle = abs(cos(a * blaetter / 2)) ** (0.4 + 2.5 * (1 - oeffnung))
            r = 340 * k * (1 - oeffnung + oeffnung * welle)
            r *= 1 + 0.25 * (zug_x - 0.5) * sin(a * 2 + k * 5) + 0.25 * (zug_y - 0.5) * cos(a * 3 - k * 4)
            punkte.append((cos(a) * r, sin(a) * r))
        polyline(punkte)
