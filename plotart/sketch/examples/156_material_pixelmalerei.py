"""Material: Malerei aus verwischten Pixeln"""
# Jeder Pixel wird ein Stück entlang eines Noise-Feldes gezogen, wie Borsten durch nasse Farbe.
# Funktioniert mit selbst gemischten Farbflächen und mit eigenen Fotos: load_image("foto.jpg")
size(900, 900)

motiv = param("Motiv", "farben", options=[("farben", "Farbflächen"), ("beispiel:portrait", "Porträt"),
                                          ("beispiel:kugeln", "Kugeln")])
strich = param("Strichlänge", 90, 5, 260)
wirbel = param("Wirbel", 260, 40, 700)
borsten = param("Borsten", 0.85, 0.0, 1.0)
koernung = param("Pixelgröße", 1, 1, 8)
pal = palette(param("Palette", "erde", options=palettes()))

if motiv == "farben":                      # Untermalung: große und kleine Flecken
    background(pal[0])
    no_stroke()
    for i in range(420):
        g = 260 * (1 - i / 420) ** 1.6 + 14
        x, y = random(width), random(height)
        ton = constrain(noise(x / 260, y / 260) * 2.6 - 0.8 + random(-0.2, 0.2), 0, 1)
        fill(color_ramp(pal, ton, "oklab"))
        with push():
            translate(x, y)
            rotate(random(TWO_PI))
            ellipse(0, 0, g * random(0.8, 1.6), g)
    bild = snapshot()
else:
    dunkel_hell = sorted(pal, key=lambda c: color(c).r + color(c).g + color(c).b)
    bild = colorize(load_image(motiv).resize(900, 900).pixels[..., :3].mean(axis=2), dunkel_hell)
bild = noise_smear(bild, strich, wirbel, 1.0, borsten, koernung)
image(bild, 0, 0, width, height)
