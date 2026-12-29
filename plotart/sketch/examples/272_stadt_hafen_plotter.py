"""Stadt: Hafen für den Stiftplotter"""
# City() teilt das Land in Straßen, Blöcke und Grundstücke und baut darauf Häuser, Türme, Lager, Kräne und Schiffe.
# Nur einfache Striche: Schatten sind Schraffur, jede Farbe ist ein Stift. Verdeckte Linien verschwinden beim Plotter-Export.
# Jeder Seed ist eine andere Stadt. Angeregt von Plotropolis (plotropolis.app), eigener Code.
size("A3", landscape=True)

stadt = City(param("Größe", 44, 14, 80), param("Straßen", "raster", options=[("raster", "Raster"), ("gewachsen", "Gewachsen"),
                                                                            ("stern", "Alleen")]),
             height=param("Höhe", 7.0, 1.0, 20.0), harbour=param("Hafen", 0.3, 0.0, 0.6), density=param("Dichte", 0.88, 0.3, 1.0),
             buildings={"turm": param("Türme", 0.35, 0.0, 3.0), "haus": param("Wohnhäuser", 4.0, 0.0, 8.0),
                        "park": param("Parks", 0.35, 0.0, 3.0), "schiff": param("Schiffe", 1.0, 0.0, 2.0),
                        "kran": param("Kräne", 0.6, 0.0, 3.0)},
             neon=param("Leuchtschriften", 0.4, 0.0, 1.0), traffic=param("Verkehr", 0.6, 0.0, 1.0))
nah = param("Ausschnitt", 2.4, 1.0, 6.0)           # 1 = ganze Stadt, ab etwa 2.3 füllt sie das Blatt
stifte = {"tinte": param("Stift: Umrisse", "#20232b"), "schatten": param("Stift: Schatten", "#2f55b8"),
          "dach": param("Stift: Dächer", "#d1382c"), "wasser": param("Stift: Wasser", "#2f55b8"),
          "gruen": param("Stift: Bäume", "#2b8a4b"), "auto": param("Stift: Autos", "#20232b"), "neon": param("Stift: Neon", "#d1382c")}
rolle = {"schatten": "schatten", "strasse": "schatten", "ziegel": "dach", "wasser": "wasser", "welle": "wasser",
         "baum": "gruen", "neon": "neon", "auto": "auto"}
papier = "#fbf8f0"
background(papier)
stroke_weight(param("Strichbreite", 0.35, 0.1, 0.8))
stroke_join(ROUND)
for teil in stadt.view(width, height, angle=radians(param("Blickrichtung", 45, 0, 360)), pitch=radians(param("Blickhöhe", 34, 15, 80)),
                       shading=param("Schraffur", 1.2, 0.0, 2.5), detail=param("Fenster", 0.8, 0.0, 1.5), zoom=nah):
    stroke(stifte[rolle.get(teil.kind, "tinte")])
    if teil.closed:
        fill(papier)                                  # Papierfarbe verdeckt, was dahinter liegt
        polygon(teil.points)
    else:
        no_fill()
        polyline(teil.points)
if nah > 1:                                           # sauberer Rand: Papier verdeckt alles außerhalb des Rahmens
    rand, weit = param("Rand", 18, 0, 60), 2000
    no_stroke()
    fill(papier)
    for x, y, b, h in ((-weit, -weit, 2 * weit + width, weit + rand), (-weit, height - rand, 2 * weit + width, weit),
                       (-weit, -weit, weit + rand, 2 * weit + height), (width - rand, -weit, weit, 2 * weit + height)):
        rect(x, y, b, h)
    no_fill()
    stroke(stifte["tinte"])
    rect(rand, rand, width - 2 * rand, height - 2 * rand)
