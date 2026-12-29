"""Vergleich: Verflochtene Kreise"""
# Zum Ausprobieren von „Regler vergleichen“ (Taste R): „Punkte“ und „Vielfaches“ gegeneinander zeigen auf einen Blick,
# welche Paare Rosen, Netze oder Sterne ergeben. Ein Klick auf ein Bild übernimmt seine Werte.
size(800, 800)

punkte = param("Punkte", 220, 20, 500)
vielfaches = param("Vielfaches", 3.0, 2.0, 12.0)
ringe = param("Ringe", 3, 1, 5)
strich = param("Strich", 0.9, 0.3, 3.0)
pal = palette(param("Palette", "kobalt", options=palettes()))

background(pal[0])
no_fill()
stroke_weight(strich)
translate(width / 2, height / 2)
for r in range(ringe):
    radius = 350 * (1 - r / (ringe + 0.6))
    stroke(pal[1 + r % (len(pal) - 1)])
    for i in range(punkte):
        a = TWO_PI * i / punkte - HALF_PI
        b = TWO_PI * i * (vielfaches + r) / punkte - HALF_PI
        line(radius * cos(a), radius * sin(a), radius * cos(b), radius * sin(b))
