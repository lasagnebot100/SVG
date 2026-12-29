"""Stadt: Hafen für den Stiftplotter"""
# City() teilt das Land in Straßen, Blöcke und Grundstücke und baut darauf Häuser, Türme, Lager, Kräne und Schiffe.
# Nur einfache Striche: Schatten sind Schraffur, jede Farbe ist ein Stift. Verdeckte Linien verschwinden beim Plotter-Export.
# Jeder Seed ist eine andere Stadt. Angeregt von Plotropolis (plotropolis.app), eigener Code.
size("A3", landscape=True)

stadt = City(param("Größe", 34, 14, 70), param("Straßen", "raster", options=[("raster", "Raster"), ("gewachsen", "Gewachsen"),
                                                                            ("stern", "Alleen")]),
             height=param("Höhe", 9.0, 1.0, 20.0), harbour=param("Hafen", 0.3, 0.0, 0.6), density=param("Dichte", 0.92, 0.3, 1.0),
             buildings={"turm": param("Türme", 0.35, 0.0, 3.0), "haus": param("Wohnhäuser", 1.0, 0.0, 3.0),
                        "park": param("Parks", 0.35, 0.0, 3.0), "schiff": param("Schiffe", 1.0, 0.0, 2.0),
                        "kran": param("Kräne", 0.6, 0.0, 3.0)},
             neon=param("Leuchtschriften", 0.4, 0.0, 1.0))
stifte = {"tinte": param("Stift: Umrisse", "#1d2b4f"), "schatten": param("Stift: Schatten", "#7a86a3"),
          "dach": param("Stift: Dächer", "#c0532f"), "wasser": param("Stift: Wasser", "#2f7fae"),
          "gruen": param("Stift: Bäume", "#4d8a4a"), "neon": param("Stift: Neon", "#e0337a")}
rolle = {"schatten": "schatten", "strasse": "schatten", "ziegel": "dach", "wasser": "wasser", "welle": "wasser",
         "baum": "gruen", "neon": "neon"}
papier = "#fbf8f0"
background(papier)
stroke_weight(param("Strichbreite", 0.25, 0.1, 0.8))
stroke_join(ROUND)
for teil in stadt.view(width, height, angle=radians(param("Blickrichtung", 45, 0, 360)), pitch=radians(param("Blickhöhe", 34, 15, 80)),
                       shading=param("Schraffur", 0.8, 0.0, 2.5), detail=param("Fenster", 0.8, 0.0, 1.5)):
    stroke(stifte[rolle.get(teil.kind, "tinte")])
    if teil.closed:
        fill(papier)                                  # Papierfarbe verdeckt, was dahinter liegt
        polygon(teil.points)
    else:
        no_fill()
        polyline(teil.points)
