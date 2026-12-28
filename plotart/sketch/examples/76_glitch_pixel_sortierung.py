"""Glitch: Pixel-Sortierung, Farbversatz und Sprünge"""
# Abschnitte jeder Bildzeile werden sortiert, dadurch „tropft“ das Bild. Danach rutschen Rot und Blau
# auseinander und einzelne Streifen springen zur Seite. Für eigene Fotos: load_image("foto.jpg")
size(800, 800)

quelle = param("Bild", "beispiel:portrait", options=["beispiel:portrait", "beispiel:kugeln", "beispiel:schrift"])
abschnitte = param("Abschnitte", "threshold", options=[("threshold", "Helligkeit"), ("edges", "Kanten"),
                                                       ("random", "Zufall"), ("waves", "Wellen"), ("all", "ganze Zeile")])
schluessel = param("Sortieren nach", "brightness", options=[("brightness", "Helligkeit"), ("hue", "Farbton"),
                                                            ("saturation", "Sättigung")])
winkel = param("Winkel", 90, 0, 360)
grenze = param("Untergrenze", 0.25, 0.0, 1.0)
versatz = param("Farbversatz", 6, 0, 40)
spruenge = param("Sprünge", 0.25, 0.0, 1.0)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))
pal = sorted(pal, key=lambda c: color(c).r + color(c).g + color(c).b)      # dunkel → hell

grau = load_image(quelle).resize(800, 800).filter(GRAIN, 0.05)
hell = grau.pixels[..., :3].mean(axis=2)
bild = colorize(hell, pal)
bild = pixel_sort(bild, schluessel, abschnitte, low=grenze, high=0.9, angle=winkel, length=120)
bild = channel_shift(bild, versatz)
if spruenge:
    bild = slice_shift(bild, amount=60, slices=30, chance=spruenge, blocks=int(spruenge * 20))
image(bild, 0, 0, width, height)
