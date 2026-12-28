"""Bild: Pixellandschaft"""
# Berge, See und Wald als Pixelgrafik mit wenigen Farben. Der See spiegelt die Zeilen darüber und glitzert.
# Angeregt von „Pixel land“ auf linjal.app, eigener Code. Nahtlose Schleife.
size(800, 800)
animation(frames=48, fps=12)

ort = param("Landschaft", "see", options=[("see", "Bergsee"), ("wueste", "Wüste"), ("stadt", "Stadt am Wasser")])
zeit = param("Tageszeit", "abend", options=[("tag", "Tag"), ("abend", "Abend"), ("nacht", "Nacht")])
n = param("Pixel", 160, 64, 256)
wolken = param("Wolken", 0.5, 0.0, 1.0)
himmel, gestirn, fern, nah, land = {
    "tag": (["#3f86c6", "#6fb1dc", "#a5d5e8", "#dff0ea"], "#fff7d0", "#8da3b8", "#4f7466", "#23493c"),
    "abend": (["#2b2350", "#6b3a72", "#c65a6e", "#f3a26b", "#fbdc9a"], "#fff0b8", "#8a5a7c", "#53395f", "#241a35"),
    "nacht": (["#060b1f", "#0d1a3a", "#17305a", "#2b5378"], "#f2f0dc", "#2c4a6b", "#16304a", "#081522")}[zeit]
if ort == "wueste":
    fern, nah, land = [lerp_color(a, b, 0.62) for a, b in ((fern, "#c97b4a"), (nah, "#a9542f"), (land, "#7a3420"))]
ufer = int(n * 0.6)                               # Zeile, in der Wasser oder Ebene beginnt


def rgb(c):
    return tuple(v / 255 for v in color(c).rgba[:3])


def mal(c, k):
    return tuple(min(1, v * k) for v in c)


bild = dither_colors([[(y + 0.5) / ufer] * n for y in range(ufer)], himmel)
sx, sy, sr = random(0.25, 0.75) * n, ufer * random(0.3, 0.55), n * 0.075
if zeit == "nacht":
    for _ in range(n):
        bild[random_int(int(ufer * 0.8))][random_int(n)] = (0.85, 0.9, 1.0)
for y in range(ufer):                             # Sonne oder Mond, dann Wolken mit flacher Unterseite
    for x in range(n):
        d = dist(x, y, sx, sy) / sr
        if d < 1:
            bild[y][x] = rgb(gestirn) if zeit != "nacht" or noise(x * 0.35, y * 0.35) < 0.58 else mal(rgb(gestirn), 0.82)
        w = noise(x * 5 / n + 40, y * 16 / n) + 0.12 * noise(x * 0.25, y * 0.25)
        grenze = 0.86 - 0.24 * wolken
        if w > grenze and y < ufer * 0.62:
            oben = noise(x * 5 / n + 40, (y - 2) * 16 / n) + 0.12 * noise(x * 0.25, (y - 2) * 0.25) < grenze
            bild[y][x] = rgb(lerp_color(himmel[-1], "#ffffff", 0.75 if oben else 0.3))


def kamm(lage, hoch, rau):
    """Höhe eines Bergrückens je Spalte."""
    out = []
    for x in range(n):
        u = x / n
        v = 1 - abs(2 * noise(u * rau + lage * 9, lage) - 1) * 1.6
        out.append(hoch * (0.45 + 0.75 * v) + 2.5 * noise(x * 0.4, lage * 5))
    return out


def bergkette(lage, hoch, rau, ton, schnee):
    h = kamm(lage, hoch, rau)
    c = rgb(ton)
    for x in range(n):
        spitze = int(ufer - h[x])
        for y in range(max(0, spitze), ufer):
            tief = (y - spitze) / max(1, h[x])
            hang = h[min(n - 1, x + 2)] - h[max(0, x - 2)] + 5 * (noise(x * 0.16, y * 0.16, lage) - 0.5)
            hell = hang > 0 if sx < n / 2 else hang < 0
            if schnee and h[x] - (y - spitze) > hoch * (0.74 + 0.25 * noise(x * 0.2, 3)):
                bild[y][x] = rgb(lerp_color(himmel[-1], "#ffffff", 0.6)) if hell else mal(rgb(lerp_color(ton, "#ffffff", 0.35)), 1)
            else:
                punkt = (x + y) % 2 == 0 and tief > 0.55
                bild[y][x] = mal(c, 1.22 if hell and not punkt else 0.9 if not hell and not punkt else 1.05)


def tanne(x, fuss, hoch, ton):
    c = rgb(ton)
    for k in range(hoch):
        breit = int((k % 4 + 1.2) * (0.35 + 0.75 * k / hoch) * max(1, hoch / 16)) if k < hoch - 2 else 0
        y = fuss - hoch + k
        for i in range(-breit, breit + 1):
            if 0 <= y < len(bild) and 0 <= x + i < n:
                bild[y][x + i] = mal(c, 1.35 if i < 0 and (k + i) % 3 == 0 else 1)


def kaktus(x, fuss, hoch, ton):
    c = rgb(ton)
    teile = [(0, k) for k in range(hoch)] + [(1, k) for k in range(hoch)]
    for seite, start in ((-1, 0.4), (1, 0.55)):
        a = int(hoch * start)
        teile += [(seite * i + (seite > 0), a) for i in range(1, 4)] + [(seite * 3 + (seite > 0), a + k) for k in range(hoch // 3)]
    for i, k in teile:
        if 0 <= fuss - k < len(bild) and 0 <= x + i < n:
            bild[fuss - k][x + i] = mal(c, 1.3 if i <= 0 else 1)


bergkette(1, n * (0.24 if ort != "stadt" else 0.13), 3.2, fern, ort == "see")
if ort == "stadt":
    x = 0
    while x < n:                                  # Hochhäuser mit beleuchteten Fenstern
        b, h = random_int(5, 13), int(n * random(0.1, 0.34))
        ton = rgb(lerp_color(nah, land, random()))
        for y in range(ufer - h, ufer):
            for i in range(x, min(n, x + b)):
                licht = (i - x) % 3 == 1 and (y - ufer + h) % 4 in (1, 2) and noise(i * 7.3, y // 4 * 3.1) > (0.42 if zeit != "tag" else 0.6)
                bild[y][i] = rgb("#ffd98a") if licht else mal(ton, 1.25 if i == x else 1)
        x += b + random_int(0, 2)
else:
    bergkette(2, n * 0.11, 4.6, nah, False)
    if ort == "see":
        for x in range(0, n, 3):
            tanne(x + random_int(3), ufer, random_int(n // 28, n // 12), lerp_color(nah, land, 0.6))
bild += [[(0.0, 0.0, 0.0)] * n for _ in range(n - ufer)]
grund = [zeile[:] for zeile in bild]
wasser = rgb(himmel[1])


def draw():
    global bild
    bild = [zeile[:] for zeile in grund]
    for y in range(ufer, n):
        tief = (y - ufer) / (n - ufer)
        for x in range(n):
            if ort == "wueste":                   # Dünen statt Wasser
                duene = sin(y * 60 / n + 7 * noise(x * 3 / n, y * 5 / n) * 2)
                bild[y][x] = mal(rgb(nah), 1.35 + 0.2 * (duene > 0.2) - 0.25 * tief - 0.12 * ((x + y) % 2 and duene > -0.3))
                continue
            welle = sin(TWO_PI * (2 * t + y * 0.21) + 5 * noise(x * 0.05, y * 0.3))
            quelle = grund[max(0, ufer - 1 - int((y - ufer) * 1.35))][max(0, min(n - 1, x + round(welle * (0.6 + 3 * tief))))]
            c = tuple(lerp(a, b, 0.32 + 0.3 * tief) * 0.92 for a, b in zip(quelle, wasser))
            if welle > 0.9 and noise(x * 0.12, y * 0.9) > 0.55:
                c = rgb(lerp_color(himmel[-1], "#ffffff", 0.3))
            bild[y][x] = c
    vorne = 0 if ort == "stadt" else 1
    if vorne:
        for x in range(n):                        # Ufer im Vordergrund
            rand = int(n * (0.97 - 0.13 * abs(2 * x / n - 1) ** 1.5) - 5 * noise(x * 0.08, 7))
            for y in range(max(0, rand), n):
                bild[y][x] = mal(rgb(land), 1.5 if y == rand else 1.2 if (x * 7 + y * 3) % 11 == 0 else 1)
        for u, g in ((0.05, 0.42), (0.15, 0.3), (0.24, 0.2), (0.8, 0.24), (0.9, 0.36), (0.98, 0.46)):
            (tanne if ort == "see" else kaktus)(int(u * n), int(n * 0.97), int(n * g * (1 if ort == "see" else 0.6)), land)
    image(bild, 0, 0, 800, 800, smooth=False)
