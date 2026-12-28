"""Bild: Planet aus Zeichen"""
# Ein drehender Planet mit Ring, gesetzt aus Schriftzeichen: ascii_art() wählt für jede Stelle das passende.
# Angeregt von „ASCII“ auf linjal.app, eigener Code. Nahtlose Schleife.
size(800, 800)
animation(frames=180, fps=30)

spalten = param("Spalten", 96, 30, 160)
zeichen = param("Zeichen", " .:-=+*#%@")
ring = param("Ring", True)
baender = param("Wolkenbänder", 7, 1, 16)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))
pal = sorted(pal, key=lambda c: sum(color(c).rgba[:3]))
breite = 800 / spalten
zeilen = int(800 / (breite * 1.75))
sterne = {(random_int(spalten), random_int(zeilen)) for _ in range(spalten // 2)}
kipp = 0.35


def planet(x, y):
    u, v = (x - 0.5) / 0.29, (y - 0.5) / 0.29
    u, v = u * cos(kipp) - v * sin(kipp), u * sin(kipp) + v * cos(kipp)
    q = u * u + v * v
    if q >= 1:
        return 0
    z = sqrt(1 - q)
    laenge = atan2(u, z)
    band = 0.5 + 0.5 * sin(v * baender * 3 + 0.8 * sin(2 * laenge + TWO_PI * t) + 0.4 * sin(5 * laenge - 2 * TWO_PI * t))
    licht = max(0, -0.6 * u - 0.35 * v + 0.72 * z)
    return 0.08 + 0.92 * licht * (0.5 + 0.5 * band)


def rington(x, y, vorne):
    u, v = (x - 0.5) / 0.29, (y - 0.5) / 0.29
    u, v = u * cos(kipp) - v * sin(kipp), u * sin(kipp) + v * cos(kipp)
    r = sqrt(u * u + (v / 0.24) ** 2)
    if not ring or not 1.25 < r < 1.72 or 1.47 < r < 1.52 or (v > 0) != vorne:
        return 0
    return 0.45 + 0.35 * sin(r * 40)


def setzen(ton, farbe):
    fill(farbe)
    for j, zeile in enumerate(ascii_art(ton, spalten, zeilen, zeichen)):
        for i, c in enumerate(zeile):
            if c != " ":
                text(c, (i + 0.5) * breite, (j + 0.5) * breite * 1.75)


def draw():
    background(pal[0])
    text_font("monospace")
    text_size(breite * 1.65)
    text_align(CENTER, CENTER)
    fill(color("#ffffff").alpha(0.5))
    for i, j in sterne:
        x, y = (i + 0.5) / spalten, (j + 0.5) / zeilen
        if not planet(x, y) and not rington(x, y, True) and not rington(x, y, False):
            text("." if (i + j) % 3 else "+", (i + 0.5) * breite, (j + 0.5) * breite * 1.75)
    setzen(lambda x, y: 0 if planet(x, y) else rington(x, y, False), pal[-3 % len(pal)])
    setzen(lambda x, y: 0 if rington(x, y, True) else planet(x, y), pal[-1])
    setzen(lambda x, y: rington(x, y, True), pal[-2])
