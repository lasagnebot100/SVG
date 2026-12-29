"""Live: Rückkopplung zwischen zwei Programmen
Das Bild wandert im Kreis: plotart zeichnet, cables oder TouchDesigner verändert es und schickt es zurück, und plotart zeichnet darüber. Jede Runde macht es ein Stück größer und dreht es weiter, bis aus wenigen Strichen ein Tunnel wird.

Ohne Verbindung macht die Skizze die Rückkopplung selbst.
"""
# Das Gegenüber muss das Bild von plotart zeigen und wieder an plotart schicken:
# cables: „Texture“ von PlotartLive direkt in PlotartSendTexture. TouchDesigner: Ausgang „Bild“ in den Eingang „Bild“.
size(700, 700)
animation(frames=240, fps=20)

zoom = param("Zoom je Runde", 1.05, 1.0, 1.2, step=0.005)
dreh = param("Drehung je Runde", 2.0, -10.0, 10.0)
striche = param("Striche", 5, 1, 12)
tiefe = param("Runden ohne Verbindung", 40, 5, 80)
pal = palette(param("Palette", "neon", options=palettes()))


def figur(zeit, deckung=1.0):
    """Die wenigen Striche, aus denen alles entsteht."""
    no_fill()
    for i in range(striche):
        a = TAU * (i / striche + zeit)
        stroke(color(pal[1 + i % (len(pal) - 1)], 255 * deckung))
        stroke_weight(5)
        r = 46 + 14 * sin(TAU * zeit * 3 + i)
        arc(0, 0, 2 * r, 2 * r, a, a + TAU / striche * 0.6)


def draw():
    background(pal[0])
    zurueck = live_image(fallback=None)
    translate(width / 2, height / 2)
    if zurueck is None:
        for n in range(tiefe, 0, -1):                         # dieselben Runden, selbst gerechnet
            with push():
                rotate(radians(dreh * n))
                scale(zoom ** n)
                figur(t - n / 240, 1 - n / (tiefe + 1))
    else:
        with push():
            rotate(radians(dreh))
            scale(zoom)
            image(zurueck, -width / 2, -height / 2, width, height)
        no_stroke()
        fill(color(pal[0], 14))                               # alte Runden verblassen langsam
        rect(-width / 2, -height / 2, width, height)
    figur(t)
