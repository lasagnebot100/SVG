"""Welt: Gebirge in Höhenlinien für den Plotter"""
# Dasselbe Gelände in drei Stiften: Höhenlinien, jede fünfte kräftig, und das Flussnetz in Blau.
size("A3", landscape=True)
rand = 14
b, h = width - 2 * rand, height - 2 * rand
welt = Terrain(300, 212, param("Landschaft", "gebirge", options=["gebirge", "insel", "inseln", "huegel", "schlucht"]),
               erosion=param("Erosion", 0.35, 0.0, 1.0), scale=param("Größe der Formen", 3.0, 1.0, 8.0))
stufen = param("Höhenlinien", 28, 5, 80)
braun, blau = param("Stift: Höhen", "#8a4f2a"), param("Stift: Wasser", "#2a6f9e")
background("#fbf8f0")
no_fill()
translate(rand, rand)
kaestchen = b / (welt.cols - 1)
for k in range(1, stufen):
    s = welt.sea + (1 - welt.sea) * k / stufen
    stroke(braun)
    stroke_weight(0.5 if k % 5 == 0 else 0.22)
    for weg in contour_lines(welt.height, s, 0, 0, kaestchen):
        if len(weg) > 6:
            polyline(chaikin(weg, 1))
stroke(blau)
if welt.sea:
    stroke_weight(0.5)
    for weg in contour_lines(welt.height, welt.sea, 0, 0, kaestchen):
        polyline(chaikin(weg, 1))
for weg, breite in welt.rivers(b, h, amount=param("Wie viele Flüsse", 0.45, 0.0, 1.0)):
    stroke_weight(0.25 + 0.35 * breite)
    polyline(weg)
stroke("#2b2119")
stroke_weight(0.4)
rect(0, 0, b, h)
