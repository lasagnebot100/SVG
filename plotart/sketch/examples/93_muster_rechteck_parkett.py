"""Muster: Rechteck-Parkett mit Welle"""
# Ein lückenloses Parkett aus zufälligen Rechtecken. Eine Welle läuft darüber und öffnet und schließt die Felder.
# Angeregt von den „Tiles“ in Maksim Vasilyevs p5-experiments; eigener Algorithmus. Nahtlose Schleife.
size(800, 800)
animation(frames=180, fps=30)

raster = param("Raster", 16, 4, 40)
flaeche = param("Größte Fläche", 9, 1, 30)
streifen = param("Streifen", 3, 0, 6)
welle = param("Welle", "kreis", options=[("kreis", "Aus der Mitte"), ("schraeg", "Schräg"), ("keine", "Keine")])
pal = palette(param("Palette", "bauhaus", options=palettes()))
felder = [(x, y, w, h, random_choice(pal[1:]), random_choice(pal[1:]))
          for x, y, w, h in rect_tiling(raster, raster, flaeche)]
k = 740 / raster


def draw():
    background(pal[0])
    no_stroke()
    translate(30, 30)
    for x, y, w, h, farbe, zweite in felder:
        mx, my = (x + w / 2) / raster, (y + h / 2) / raster
        weg = {"kreis": dist(mx, my, 0.5, 0.5) * 1.6, "schraeg": (mx + my) * 0.8, "keine": 0}[welle]
        offen = 1 if welle == "keine" else 0.55 + 0.45 * cos(TWO_PI * (t - weg))
        rund = min(w, h) * k / 2 * (1 - offen)      # geschlossen = rund, offen = eckig
        for i in range(streifen + 1):
            s = 1 - i / (streifen + 1)
            b, a = (w * k - 6) * s * (0.55 + 0.45 * offen), (h * k - 6) * s * (0.55 + 0.45 * offen)
            fill([farbe, pal[0], zweite][i % 3])
            rect((x + w / 2) * k - b / 2, (y + h / 2) * k - a / 2, b, a, rund * s)
