"""Live: Werte an cables und TouchDesigner
Kugeln springen im Takt, und jeder Aufprall wird gemeldet. osc_send() schickt Höhe, Farbe und Schläge an alle verbundenen Programme: So steuert die Skizze Licht, Kamera oder Ton in cables und TouchDesigner.
"""
# cables: Baustein „PlotartReceiveValue“, Name z. B. /plotart/schlag.
# TouchDesigner: Die Werte stehen im Baustein „plotart“ als Kanäle bereit (Ausgang „Werte“).
size(800, 800)
animation(frames=240, fps=30)

baelle = param("Bälle", 6, 1, 14)
schwere = param("Schwere", 1.0, 0.3, 2.0)
pal = palette(param("Palette", "bauhaus", options=palettes()))


def draw():
    background(pal[0])
    boden = height * 0.82
    stroke(pal[1])
    stroke_weight(3)
    line(60, boden, width - 60, boden)
    schlag = 0.0
    for i in range(baelle):
        spruenge = 2 + i % 4                                  # ganze Zahlen, damit die Schleife nahtlos bleibt
        p = (t * spruenge + i / baelle) % 1
        hoehe = (4 * p * (1 - p)) ** schwere
        naehe = 1 - min(p, 1 - p) * 2                         # 1 = gerade am Boden
        kraft = max(0, naehe - 0.88) / 0.12
        schlag = max(schlag, kraft)
        x = 60 + (width - 120) * (i + 0.5) / baelle
        farbe = pal[2 + i % (len(pal) - 2)]
        no_fill()
        stroke(farbe)
        stroke_weight(2)
        if kraft > 0:
            ellipse(x, boden, 60 + 120 * kraft, 14 + 26 * kraft)
        no_stroke()
        fill(farbe)
        ellipse(x, boden - 26 - hoehe * 440, 52 + 12 * kraft, 52 - 14 * kraft)
        osc_send(f"/plotart/ball{i + 1}", hoehe)
    osc_send("/plotart/schlag", schlag)
    osc_send("/plotart/zeit", t)
