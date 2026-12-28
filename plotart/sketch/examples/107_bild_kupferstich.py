"""Bild: Kupferstich"""
# Linien, die im Schatten anschwellen und sich um die Kugeln biegen. Eine zweite Lage kreuzt die tiefen Schatten.
# Angeregt von „Engraving“ und „Plaster“ auf linjal.app, eigener Code. Statt der Kugeln geht auch ein Bild.
size(800, 800)

motiv = param("Motiv", "kugeln", options=[("kugeln", "Kugeln"), ("bild", "Bild")])
datei = param("Bild", "beispiel:portrait")
abstand = param("Abstand", 6.5, 3.0, 16.0)
kugeln = param("Kugeln", 4, 1, 9)
kreuz = param("Kreuzlage", True)
papier = param("Papier", "#f3ead6")
tinte = param("Tinte", "#1b2a4a")
background(papier)
no_stroke()
fill(tinte)
rund, versuche = [], 0
while len(rund) < kugeln and versuche < 4000:
    versuche += 1
    r = lerp(0.29, 0.07, versuche / 4000)
    x, y = random(r + 0.02, 0.98 - r), random(r + 0.02, 0.98 - r)
    if all(dist(x, y, a, b) > r + c + 0.02 for a, b, c in rund):
        rund.append((x, y, r))


def treffer(x, y):
    for a, b, r in rund:
        if (x - a) ** 2 + (y - b) ** 2 < r * r:
            return a, b, r
    return None


def dunkel(x, y):
    k = treffer(x, y)
    if k:
        a, b, r = k
        nx, ny = (x - a) / r, (y - b) / r
        nz = sqrt(max(0, 1 - nx * nx - ny * ny))
        licht = max(0, -0.55 * nx - 0.6 * ny + 0.58 * nz)
        return constrain(1.02 - licht * 1.08 - 0.25 * max(0, ny * 0.7 + nx * 0.5 - nz * 0.4), 0.0, 1)
    schatten = 0
    for a, b, r in rund:                          # weicher Schlagschatten rechts unten
        schatten = max(schatten, 1 - dist(x, y, a + r * 0.35, b + r * 0.4) / (r * 1.25))
    return constrain(0.2 + 0.14 * noise(x * 3, y * 3) + 0.75 * max(0, schatten), 0, 1)


def biegung(x, y):
    k = treffer(x, y)
    if not k:
        return 0
    a, b, r = k
    return 800 * r * 0.42 * sqrt(max(0, 1 - ((x - a) / r) ** 2 - ((y - b) / r) ** 2))


if motiv == "bild":
    foto = load_image(datei)

    def ton(x, y):
        c = foto.get(min(foto.width - 1, int(x * foto.width)), min(foto.height - 1, int(y * foto.height))).rgba
        return 1 - (0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]) / 255
else:
    ton = dunkel
for form in engrave(ton, 800, 800, abstand, 0.35, biegung if motiv == "kugeln" else None):
    polygon(form)
if kreuz:
    for form in engrave(lambda x, y: max(0, (ton(x, y) - 0.6) * 1.7), 800, 800, abstand, 0.35 + PI / 3):
        polygon(form)
