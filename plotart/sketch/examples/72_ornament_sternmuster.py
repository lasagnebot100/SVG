"""Ornament: Islamische Sternmuster"""
# In jedes Vieleck einer Parkettierung kommt ein Stern: Von jeder Kantenmitte gehen zwei Linien im
# selben Winkel aus (Verfahren von E. H. Hankin, beschrieben von Craig S. Kaplan).
size(800, 800)

netz = param("Netz", "4.6.12", options=["4.8.8", "3.6.3.6", "3.12.12", "4.6.12", "3.4.6.4", "sechsecke", "quadrate",
                                        "penrose"])
kante = param("Kantenlänge", 70, 25, 140)
winkel = param("Winkel", 65, 20, 85)
band = param("Bandbreite", 9, 1, 24)
hilfslinien = param("Netz zeigen", False)
pal = palette(param("Palette", "terrakotta", options=palettes()))

kacheln = tiling(netz, width, height, kante)


def helligkeit(c):
    c = color(c)
    return 0.3 * c.r + 0.59 * c.g + 0.11 * c.b


dunkel, hell = min(pal, key=helligkeit), max(pal, key=helligkeit)
background(pal[0])
sterne = star_pattern(kacheln, winkel)

stroke_join(ROUND)
no_stroke()
for stern in sterne:                       # Sterne füllen, je Vieleck-Sorte eine Farbe
    fill(pal[1 + stern.kind % (len(pal) - 1)])
    polygon(stern)
no_fill()
for farbe, breite in ((dunkel, band), (hell, band * 0.45)):   # Band: dunkel, darauf hell
    stroke(farbe)
    stroke_weight(breite)
    for stern in sterne:
        polygon(stern)
if hilfslinien:
    stroke(dunkel)
    stroke_weight(1)
    for kachel in kacheln:
        polygon(kachel)
