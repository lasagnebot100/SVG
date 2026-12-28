"""3D: Würfelgitter mit Lichtkern"""
# Ein Gitter aus Würfeln, durch das eine Kugelwelle läuft. Im Inneren sitzt ein farbiges Licht.
# Angeregt von „Cubes“ in Maksim Vasilyevs p5-experiments. Nahtlose Schleife.
size(800, 800)
animation(frames=240, fps=30)

kante = param("Würfel je Kante", 7, 2, 11)
luecke = param("Lücke", 0.25, 0.0, 0.8)
welle = param("Welle", 0.55, 0.0, 0.95)
pal = palette(param("Palette", "nacht", options=palettes()))
k = 380 / kante


def draw():
    background(pal[0])
    ambient_light(55)
    directional_light(color(255), 0.4, 0.8, -0.6)
    translate(width / 2, height / 2)
    rotate_x(-0.55)
    rotate_y(HALF_PI * t + 0.6)            # eine Vierteldrehung, dann sieht das Gitter gleich aus
    point_light(pal[-1], 0, 0, 0)
    stroke(pal[0])
    stroke_weight(0.6)
    m = (kante - 1) / 2
    for a in range(kante):
        for b in range(kante):
            for c in range(kante):
                weit = sqrt((a - m) ** 2 + (b - m) ** 2 + (c - m) ** 2)
                s = 1 - welle * (0.5 + 0.5 * cos(TWO_PI * (t - weit / kante)))
                fill(color_ramp(pal[1:], weit / (m * 1.74 + 0.01), "oklab"))
                with push():
                    translate((a - m) * k, (b - m) * k, (c - m) * k)
                    box(k * s * (1 - luecke))
