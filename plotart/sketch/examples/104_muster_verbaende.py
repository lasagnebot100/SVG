"""Muster: Ziegel und Parkett"""
# Drei klassische Verbände: Läufer, Fischgrat und Korb. Eine Welle hebt einzelne Steine heraus.
# Angeregt von „Bricks“ und „Herringbone“ auf linjal.app, eigener Code. Nahtlose Schleife.
size(800, 800)
animation(frames=180, fps=30)

verband = param("Verband", "fischgrat", options=[("laeufer", "Läufer"), ("fischgrat", "Fischgrat"), ("korb", "Korb")])
kurz = param("Breite", 40, 12, 100)
verhaeltnis = param("Länge", 4, 1, 8)
fuge = param("Fuge", 3, 0, 14)
streuung = param("Farbstreuung", 0.5, 0.0, 1.0)
winkel = param("Drehung", 45, 0, 90)
welle = param("Welle", 0.5, 0.0, 1.0)
pal = palette(param("Palette", "terrakotta", options=palettes()))
steine = [(st, random()) for st in brick_layout(1160, 1160, kurz * verhaeltnis, kurz, verband)]


def draw():
    background(pal[0])
    no_stroke()
    translate(400, 400)
    rotate(radians(winkel))
    translate(-580, -580)
    for (x, y, w, h), z in steine:
        mx, my = x + w / 2 - 580, y + h / 2 - 580
        ton = 0.5 + (z - 0.5) * streuung + 0.5 * welle * sin(TWO_PI * (t - sqrt(mx * mx + my * my) / 500))
        fill(color_ramp(pal[1:], constrain(ton, 0, 1), "oklab"))
        rect(x + fuge / 2, y + fuge / 2, w - fuge, h - fuge, min(3, fuge))
