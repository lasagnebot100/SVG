"""Automaten: Schneeflocken"""
# Ein Automat im Sechseck-Gitter: Wasserdampf gefriert, sobald eine Zelle Eis berührt. Kleine Unterschiede, andere Flocke.
# Umrisse als Höhenlinien, also reine Vektoren für Plotter und Laser.
size(900, 900)
reihen = param("Reihen", 3, 1, 5)
schritte = param("Wachstum", 420, 50, 1500)
farben = ["#0d1b33", "#dcebf7", "#7fb0d8"]
background(farben[0])
z = (width - 60) / reihen
stroke_join(ROUND)
for j in range(reihen):
    for i in range(reihen):
        flocke = Snowflake(101, vapor=random(0.33, 0.68), add=random(0.0, 0.0012), spread=random(0.7, 1.4))
        flocke.step(schritte)
        feld = flocke.field(150)
        x, y = 30 + i * z + z * 0.04, 30 + j * z + z * 0.04
        k = z * 0.92 / 149
        no_fill()
        for stufe, farbe, breite in ((0.47, farben[1], 1.3), (0.62, farben[2], 0.8), (0.78, farben[2], 0.6)):
            stroke(farbe)
            stroke_weight(breite)
            for weg in contour_lines(feld, stufe, x, y, k):
                if len(weg) > 5:
                    polyline(chaikin(weg, 1))
