"""Glitch: Beschädigte JPEG-Datei und rohe Bytes"""
# Hier wird wirklich eine Datei kaputt gemacht: Ein paar vertauschte Bytes genügen, und der JPEG-Decoder
# verschiebt alles Folgende. „Rohe Bytes“ behandelt das Bild dagegen wie eine lange Zahlenreihe.
size(800, 800)

quelle = param("Bild", "plakat", options=[("plakat", "Plakat"), "beispiel:portrait", "beispiel:kugeln"])
art = param("Fehler", "jpeg", options=[("jpeg", "JPEG-Bytes"), ("bytes", "Rohe Bytes"), ("beide", "Beide")])
stellen = param("Schäden", 9, 1, 40)
guete = param("JPEG-Qualität", 30, 2, 90)
stufen = param("Farbbits weg", 0, 0, 6)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))
pal = sorted(pal, key=lambda c: color(c).r + color(c).g + color(c).b)      # dunkel → hell
if quelle == "plakat":                     # ein Motiv mit vielen Kanten, da sieht man die Fehler gut
    background(linear_gradient(0, 0, 0, height, [pal[0], pal[1]]))
    no_stroke()
    for i in range(14):
        fill(pal[2 + i % (len(pal) - 2)])
        circle(width / 2, 340, 540 - i * 38)
    for i in range(9):
        fill(pal[-1] if i % 2 else pal[0])
        rect(0, 640 + i * 18, width, 18)
    bild = snapshot()
else:
    bild = colorize(load_image(quelle).resize(800, 800).pixels[..., :3].mean(axis=2), pal)
if art != "jpeg":
    bild = data_glitch(bild, stellen / 20, stufen)
if art != "bytes":
    bild = jpeg_glitch(bild, stellen, guete)
image(bild, 0, 0, width, height)
