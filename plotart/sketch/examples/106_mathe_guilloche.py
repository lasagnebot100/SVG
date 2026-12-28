"""Mathe: Guilloche"""
# Verflochtene Rosetten wie auf Banknoten und Zifferblättern. Reine Linien, ideal für den Plotter.
# Angeregt von „Guilloche“ auf linjal.app; eigener Code. Nahtlose Schleife.
size(800, 800)
animation(frames=240, fps=30)

ringe = param("Ringe", 4, 1, 7)
boegen = param("Bögen", 12, 3, 40)
linien = param("Linien je Ring", 18, 2, 48)
oberwelle = param("Oberwelle", 0.3, 0.0, 1.0)
staerke = param("Strichstärke", 0.9, 0.2, 3.0)
drehen = param("Bewegung", True)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))
grenzen = [70 + 310 * (k / ringe) ** 1.15 for k in range(ringe + 1)]
zahl = [boegen * random_choice([1, 1, 2, 3]) for _ in range(ringe)]


def draw():
    background(pal[0])
    translate(400, 400)
    no_fill()
    stroke_weight(staerke)
    for k in range(ringe):
        mitte = pal[1 + k % (len(pal) - 1)]
        ende = pal[1 + (k + 1) % (len(pal) - 1)]
        phase = (t if k % 2 else -t) / linien * 3 if drehen else 0      # 3 Linien weiter = gleiches Bild
        for i, weg in enumerate(guilloche(grenzen[k] * 0.93, grenzen[k + 1] * 1.05, zahl[k], linien, oberwelle, phase)):
            stroke(lerp_color(mitte, ende, 0.5 + 0.5 * cos(TWO_PI * (i / linien + phase)), "oklab"))
            polyline(weg)
    stroke(pal[-1])
    for r in (54, 58, 62):
        circle(0, 0, 2 * r)
