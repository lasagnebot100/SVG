"""Welt: Gelände, das Flüsse geformt haben"""
# Terrain() hebt das Land und lässt Regen Täler hineinschneiden, bis beides im Gleichgewicht ist.
# Deshalb laufen alle Bäche in Flüsse und alle Flüsse ins Meer oder an den Rand.
size(900, 900)

welt = Terrain(300, 300, param("Landschaft", "insel", options=[("gebirge", "Gebirge"), ("insel", "Insel"), ("inseln", "Inselgruppe"),
                                                                ("huegel", "Hügelland"), ("schlucht", "Schlucht")]),
               erosion=param("Erosion", 0.45, 0.0, 1.0), scale=param("Größe der Formen", 3.0, 1.0, 8.0))
image(welt.image(light=param("Licht aus", 315, 0, 360), relief=param("Relief", 1.0, 0.0, 3.0)), 0, 0, width, height)
if param("Flüsse", True):
    no_fill()
    stroke("#2f7fa8")
    for weg, breite in welt.rivers(width, height, amount=param("Wie viele Flüsse", 0.5, 0.0, 1.0)):
        stroke_weight(breite)
        polyline(weg)
