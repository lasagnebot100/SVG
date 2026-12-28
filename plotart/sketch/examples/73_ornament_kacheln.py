"""Ornament: Spectre und Quasikristalle"""
# Der „Spectre“ (2023) ist eine einzige Kachel, die die Ebene lückenlos füllt, ohne dass sich das
# Muster je wiederholt. „penrose“ legt Rauten mit 5-, 7-, 8- oder 12-zähliger Ordnung.
# Quelle: Smith, Myers, Kaplan und Goodman-Strauss, arxiv.org/abs/2305.17743
size(800, 800)

art = param("Kacheln", "spectre", options=["spectre", "penrose", "4.8.8", "3.12.12", "4.6.12", "3.4.6.4", "dreiecke"])
kante = param("Kantenlänge", 28, 12, 90)
ordnung = param("Ordnung (Penrose)", 5, options=[5, 7, 8, 12])
fuge = param("Fuge", 3, 0, 12)
pal = palette(param("Palette", "terrakotta", options=palettes()))

background(pal[0])
stroke(pal[0])
stroke_weight(fuge)
stroke_join(ROUND)
if not fuge:
    no_stroke()
for kachel in tiling(art, width, height, kante, ordnung):
    x, y = kachel.center
    t = constrain(noise(x / 260, y / 260) * 1.5 - 0.25 + random_gaussian(0, 0.07), 0, 1)
    farbe = color_ramp(pal[1:], t, "oklab")
    fill(lerp_color(farbe, pal[0], 0.55) if kachel.kind == 1 else farbe)
    polygon(kachel)
