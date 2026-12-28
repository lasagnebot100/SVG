"""Bild: Punktierung (Stippling)"""
# Tausende Punkte verteilen sich so, dass sie zusammen das Bild ergeben: dicht im Dunklen, locker im
# Hellen. Reine Kreise, deshalb auch als SVG scharf und für Plotter geeignet.
# Verfahren: Adrian Secord, Weighted Voronoi Stippling (2002)
size(800, 800)

quelle = param("Bild", "beispiel:portrait", options=["beispiel:portrait", "beispiel:kugeln", "beispiel:schrift",
                                                     "beispiel:verlauf"])
punkte = param("Punkte", 6000, 500, 15000)
kontrast = param("Kontrast", 1.6, 0.5, 4.0)
groesse = param("Punktgröße", 3.2, 1.0, 8.0)
negativ = param("Negativ", False)
pal = palette(param("Palette", "mono", options=palettes()))

pal = sorted(pal, key=lambda c: color(c).r + color(c).g + color(c).b)      # dunkel → hell
papier, tinte = (pal[0], pal[-1]) if negativ else (pal[-1], pal[0])
background(papier)
no_stroke()
fill(tinte)
for x, y, r in stipple(load_image(quelle), punkte, width, height, r=(groesse * 0.3, groesse), contrast=kontrast,
                       invert=negativ):
    circle(x, y, 2 * r)
