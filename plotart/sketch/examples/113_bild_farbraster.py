"""Bild: Farbraster"""
# Druckraster wie unter der Lupe: je Farbe ein eigener Winkel. Auf Papier mischen Cyan, Magenta, Gelb und Schwarz,
# auf Schwarz Rot, Grün und Blau. Angeregt von den Rastern auf adamfuhrer.com, eigener Code. Nahtlose Schleife.
size(800, 800)
animation(frames=120, fps=30)

art = param("Farben", "cmyk", options=[("cmyk", "Druck (CMYK)"), ("rgb", "Licht (RGB)")])
motiv = param("Motiv", "kugel", options=[("kugel", "Kugel"), ("bild", "Bild")])
datei = param("Bild", "beispiel:kugeln")
abstand = param("Raster", 15, 7, 50)
verschub = param("Passfehler", 0.0, 0.0, 20.0)
foto = load_image(datei) if motiv == "bild" else None


def farbe_bei(x, y):
    """Farbe des Motivs als (r, g, b), je 0 … 1."""
    if foto:
        c = foto.get(min(foto.width - 1, int(x * foto.width)), min(foto.height - 1, int(y * foto.height))).rgba
        return c[0] / 255, c[1] / 255, c[2] / 255
    nx, ny = (x - 0.5) / 0.4, (y - 0.5) / 0.4
    q = nx * nx + ny * ny
    if q > 1:
        return (0.0, 0.0, 0.0) if art == "rgb" else (1.0, 1.0, 1.0)
    nz = sqrt(1 - q)
    out = []
    for k in range(3):                            # drei farbige Lampen kreisen um die Kugel
        w = TWO_PI * (t + k / 3)
        out.append(constrain(0.06 + 1.1 * max(0, 0.72 * (nx * cos(w) + ny * sin(w)) + 0.62 * nz) ** 1.3, 0, 1))
    return tuple(out)


def anteil(k):
    def ton(x, y):
        c = farbe_bei(x, y)
        if art == "rgb":
            return c[k] * 0.9
        schwarz = 1 - max(c)
        return schwarz * 0.8 if k == 3 else (1 - c[k] - schwarz) / max(0.001, 1 - schwarz) * 0.85
    return ton


def draw():
    no_stroke()
    if art == "rgb":
        background("#000000")
        blend_mode(SCREEN)
        lagen = [("#ff0000", 15), ("#00ff00", 75), ("#0000ff", 45)]
    else:
        background("#f8f3e6")
        blend_mode(MULTIPLY)
        lagen = [("#00a0dd", 15), ("#e5007e", 75), ("#ffe600", 0), ("#1d1d1b", 45)]
    for k, (farbe, winkel) in enumerate(lagen):
        fill(farbe)
        for x, y, d in halftone(anteil(k), 800, 800, abstand, radians(winkel)):
            circle(x + verschub * cos(k * 2.1), y + verschub * sin(k * 2.1), d)
