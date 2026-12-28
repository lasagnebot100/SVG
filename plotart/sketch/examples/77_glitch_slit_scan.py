"""Glitch: Slit-Scan"""
# Jede Zeile zeigt einen anderen Zeitpunkt: oben jetzt, unten die Vergangenheit. Ein Balken, der sich
# dreht, wird dadurch zur verdrehten Säule.
size(800, 800)
animation(frames=240, fps=30)

tiefe = param("Zeitspanne (Bilder)", 120, 2, 240)
achse = param("Achse", "y", options=[("y", "Zeilen"), ("x", "Spalten")])
folge = param("Verlauf", "linear", options=[("linear", "von oben nach unten"), ("center", "Mitte zuerst")])
balken = param("Balken", 3, 1, 8)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))
scan = SlitScan(tiefe, achse, folge, smooth=True)


def szene(bild):
    """Ein Moment der Bewegung; 240 Bilder ergeben eine nahtlose Schleife."""
    background(pal[0])
    no_stroke()
    with push():
        translate(width / 2, height / 2)
        rotate(PI * bild / 240)         # halbe Drehung: Balken sehen danach gleich aus
        for i in range(balken):
            fill(pal[1 + i % (len(pal) - 1)])
            rotate(PI / balken)
            rect(-560, -34, 1120, 68)
    return snapshot(0.4)


for vorher in range(tiefe, 0, -1):         # Vergangenheit füllen
    scan.push(szene(-vorher))


def draw():
    scan.push(szene(frame_count))
    background(pal[0])
    image(scan.image(), 0, 0, width, height)
