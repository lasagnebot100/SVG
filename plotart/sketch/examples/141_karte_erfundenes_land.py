"""Karte: Erfundenes Land"""
# Eine Landschaft aus Noise, gezeichnet als Wanderkarte, Seekarte, Mondkarte oder Wetterkarte.
# Angeregt von „Map“ auf linjal.app, eigener Code: hillshade() für die Schummerung, contour_lines() für die Höhen.
size(800, 800)

stil = param("Karte", "wandern", options=[("wandern", "Wanderkarte"), ("see", "Seekarte"), ("mond", "Mondkarte"),
                                          ("wetter", "Wetterkarte")])
massstab = param("Maßstab", 3.0, 1.0, 8.0)
meer = param("Wasser", 0.42, 0.0, 0.8)
linien = param("Höhenlinien", 14, 3, 40)
namen = param("Namen", True)
if stil == "see":
    meer = min(0.9, meer + 0.14)                  # auf einer Seekarte zählt das Meer
if stil == "wetter":
    noise_detail(2, 0.35)
N = 200                                           # Felder je Seite
z = 800 / (N - 1)


def hoehe(x, y):
    u, v = x / N * massstab, y / N * massstab
    if stil == "wetter":
        return noise(u * 0.8 + 3, v * 0.8)
    return constrain(0.5 + 1.5 * (0.72 * noise(u, v) + 0.2 * noise(u * 2.7 + 9, v * 2.7) + 0.08 * noise(u * 8, v * 8 + 5) - 0.5), 0, 1)


feld = [[hoehe(x, y) for x in range(N)] for y in range(N)]
if stil == "mond":
    for _ in range(int(26 * massstab)):           # Krater: Mulde mit aufgeworfenem Rand
        cx, cy, r = random(N), random(N), 3 + 22 * random() ** 3
        for y in range(max(0, int(cy - 2 * r)), min(N, int(cy + 2 * r))):
            for x in range(max(0, int(cx - 2 * r)), min(N, int(cx + 2 * r))):
                d = dist(x, y, cx, cy) / r
                feld[y][x] += r / 60 * ((d * d - 0.8) if d < 1 else 0.2 * max(0, 2 - d) ** 3)


def name():
    kopf = ["Alt", "Ober", "Unter", "Stein", "Birken", "Wolfs", "Lind", "Hoch", "Grün", "Eis", "Raben", "Schön"]
    return random_choice(kopf) + random_choice(["au", "berg", "brunn", "dorf", "feld", "kirchen", "tal", "eck", "wald", "see"])


def flaeche(farben, unten=0.0, oben=1.0, kraft=0.55):
    """Farbe nach Höhe, mit Schummerung multipliziert."""
    licht = hillshade(feld, 34 if stil != "mond" else 26)
    bild = []
    for y in range(N):
        zeile = []
        for x in range(N):
            v = feld[y][x]
            if stil == "see":                     # Wasser und Land bekommen eine harte Grenze
                c = color_ramp(farben[:3], constrain(v / meer, 0, 1)) if v < meer else color_ramp(farben[3:], constrain((v - meer) * 3, 0, 1))
            else:
                c = color_ramp(farben, constrain((v - unten) / (oben - unten), 0, 1))
            r, g, b, _ = c.rgba
            k = (1 - kraft + kraft * licht[y][x] / 0.71) / 255
            zeile.append((min(1, r * k), min(1, g * k), min(1, b * k)))
        bild.append(zeile)
    image(bild, 0, 0, 800, 800)


def hoehenlinien(stufen, farbe, breite):
    no_fill()
    stroke(farbe)
    stroke_weight(breite)
    for weg in contour_lines(feld, stufen, 0, 0, z):
        polyline(weg)


def schrift(s, x, y, gross, farbe, hof="#ffffff"):
    text_align(CENTER, CENTER)
    text_size(gross)
    no_stroke()
    fill(color(hof).alpha(0.75))
    for dx, dy in ((-1.4, 0), (1.4, 0), (0, -1.4), (0, 1.4)):
        text(s, x + dx, y + dy)
    fill(farbe)
    text(s, x, y)


def netz(farbe):
    stroke(farbe)
    stroke_weight(0.7)
    for k in range(1, 8):
        line(k * 100, 0, k * 100, 800)
        line(0, k * 100, 800, k * 100)


if stil == "wandern":
    land = lerp(meer, 1, 0.02)
    flaeche(["#b7cf9a", "#d5dfae", "#eee3b5", "#d9b98c", "#b98f6d", "#f7f4ee"], land, 0.95)
    wasser = [[1 - v for v in zeile] for zeile in feld]
    no_stroke()
    for y in range(N - 1):                        # Seen und Meer zeilenweise
        x = 0
        while x < N:
            a = x
            while x < N and feld[y][x] < meer:
                x += 1
            if x > a:
                fill("#8fc1d9")
                rect((a - 0.5) * z, (y - 0.5) * z, (x - a) * z, z + 0.4)
            x += 1
    hoehenlinien([lerp(meer, 1, (k + 1) / (linien + 1)) for k in range(linien)], color("#8a5a2b").alpha(0.55), 0.7)
    hoehenlinien([lerp(meer, 1, (k + 1) / (linien + 1)) for k in range(4, linien, 5)], color("#7a4a20").alpha(0.8), 1.5)
    hoehenlinien(meer, "#3f7fa3", 1.8)
    no_fill()
    for _ in range(40):                           # Bäche laufen bergab bis ins Wasser
        x, y = random_int(2, N - 2), random_int(2, N - 2)
        weg = [(x, y)]
        while feld[y][x] > meer and 0 < x < N - 1 and 0 < y < N - 1:
            naechste = min(((x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)), key=lambda p: feld[p[1]][p[0]])
            if naechste == (x, y):
                break
            x, y = naechste
            weg.append((x, y))
        if len(weg) > 14 and feld[y][x] <= meer:
            stroke("#4d90b5")
            stroke_weight(1.6)
            polyline(chaikin([(a * z, b * z) for a, b in weg[::3] + weg[-1:]], 2))
    orte = []
    for _ in range(600):
        x, y = random_int(14, N - 14), random_int(10, N - 10)
        if meer + 0.03 < feld[y][x] < meer + 0.22 and all(dist(x, y, a, b) > 34 for a, b in orte):
            orte.append((x, y))
    for a, b in delaunay_edges([(float(x), float(y)) for x, y in orte]) if len(orte) > 2 else []:
        (x0, y0), (x1, y1) = orte[a], orte[b]
        weg = [(lerp(x0, x1, k / 24) + 5 * sin(PI * k / 24) * (noise(k * 0.2, a) - 0.5) * 4,
                lerp(y0, y1, k / 24) + 5 * sin(PI * k / 24) * (noise(k * 0.2, b + 9) - 0.5) * 4) for k in range(25)]
        if dist(x0, y0, x1, y1) < 75 and all(feld[int(constrain(q, 0, N - 1))][int(constrain(p, 0, N - 1))] > meer for p, q in weg):
            weg = [(p * z, q * z) for p, q in weg]
            for farbe, breite in (("#5b4636", 4.6), ("#f6d36b", 3.0)):
                stroke(farbe)
                stroke_weight(breite)
                polyline(weg)
    for x, y in orte:
        fill("#c8452f")
        stroke("#5b2a1e")
        stroke_weight(0.8)
        for _ in range(9):
            rect(x * z + random(-12, 12), y * z + random(-9, 9), random(4, 8), random(4, 7))
        if namen:
            schrift(name(), x * z, y * z - 20, 15, "#2b2119")
    gipfel = sorted(((feld[y][x], x, y) for y in range(8, N - 8, 3) for x in range(12, N - 12, 3)), reverse=True)
    oben = []
    for v, x, y in gipfel:
        if v > meer + 0.3 and len(oben) < 7 and all(dist(x, y, a, b) > 26 for a, b in oben):
            oben.append((x, y))
            no_stroke()
            fill("#3a2a1c")
            triangle(x * z, y * z - 6, x * z - 5, y * z + 4, x * z + 5, y * z + 4)
            if namen:
                schrift(f"{int(400 + 2600 * v)} m", x * z, y * z + 13, 11, "#3a2a1c")
    netz(color("#2b5c8a").alpha(0.28))
elif stil == "see":
    flaeche(["#6fa9c4", "#a6d0de", "#dcecec", "#f3e3b0", "#e3c988"], kraft=0.2)
    hoehenlinien([meer * (k + 1) / linien for k in range(linien - 1)], color("#3b7391").alpha(0.7), 0.8)
    hoehenlinien(meer, "#3a3326", 2.2)
    if namen:
        for _ in range(170):                      # Tiefenangaben
            x, y = random_int(5, N - 5), random_int(5, N - 5)
            if feld[y][x] < meer - 0.02:
                schrift(str(int((meer - feld[y][x]) * 260)), x * z, y * z, 10, "#2f5a72", "#dceef0")
    tief = min(((feld[y][x], x, y) for y in range(40, N - 40, 4) for x in range(40, N - 40, 4)))
    with push():                                  # Kompassrose
        translate(tief[1] * z, tief[2] * z)
        for k in range(32):
            stroke(color("#8d3b63").alpha(0.35))
            stroke_weight(0.6)
            line(0, 0, 900 * cos(k * PI / 16), 900 * sin(k * PI / 16))
        no_fill()
        stroke("#8d3b63")
        stroke_weight(1.4)
        circle(0, 0, 150)
        circle(0, 0, 132)
        for k in range(72):
            lang = 7 if k % 9 == 0 else 4
            line(66 * cos(k * PI / 36), 66 * sin(k * PI / 36), (66 + lang) * cos(k * PI / 36), (66 + lang) * sin(k * PI / 36))
        for k in range(8):
            with push():
                rotate(k * PI / 4)
                r = 58 if k % 2 == 0 else 36
                fill("#8d3b63")
                triangle(0, -r, 7, -10, 0, 0)
                fill("#f7f2e4")
                triangle(0, -r, -7, -10, 0, 0)
        schrift("N", 0, -88, 18, "#8d3b63")
    netz(color("#3a3326").alpha(0.25))
elif stil == "mond":
    flaeche(["#3c3d42", "#77777b", "#b5b3ae", "#dedbd3"], -0.1, 1.1, 0.95)
    if namen:
        for k in range(9):
            schrift("Mare " + random_choice(["Lentum", "Album", "Ventorum", "Silentii", "Aestatis", "Noctis"]) if chance(0.4)
                    else random_choice(["Kovač", "Lindner", "Adeyemi", "Moreau", "Sato", "Ríos", "Brandt", "Okafor"]),
                    random(110, 690), 60 + 82 * k + random(-20, 20), random_choice([12, 15, 18]), "#f5f1e6", "#1b1b1f")
    netz(color("#ffffff").alpha(0.14))
else:
    background("#eef2ea")
    flaeche(["#a9c8e8", "#d5e4ee", "#f2f1e4", "#f3dcb4", "#eebd8f"], 0.25, 0.75, 0)
    stufen = [0.25 + 0.5 * k / linien for k in range(linien + 1)]
    for k, s in enumerate(stufen):
        hoehenlinien(s, "#3d4a5c", 2.2 if k % 4 == 0 else 1.0)
        for weg in contour_lines(feld, s, 0, 0, z)[:3]:
            if len(weg) > 40 and k % 2 == 0:
                x, y = weg[len(weg) // 2]
                schrift(str(int(980 + 4 * k)), x, y, 12, "#3d4a5c", "#f2f1e4")
    for y in range(12, N - 12, 4):                # Hoch und Tief an den Extremwerten
        for x in range(12, N - 12, 4):
            um = [feld[constrain(y + j, 0, N - 1)][constrain(x + i, 0, N - 1)] for i in range(-28, 29, 4)
                  for j in range(-28, 29, 4) if i or j]
            v = feld[y][x]
            if v > max(um):
                schrift("H", x * z, y * z, 58, "#2f62b5")
            elif v < min(um):
                schrift("T", x * z, y * z, 58, "#c93a32")
    y0 = random(250, 550)                         # Kaltfront
    front = [(x, y0 + 260 * (noise(x * 0.004, 5) - 0.5) * 2) for x in range(-20, 821, 6)]
    stroke("#2f62b5")
    stroke_weight(4)
    no_fill()
    polyline(front)
    no_stroke()
    fill("#2f62b5")
    for k in range(4, len(front) - 6, 9):
        (x0, a), (x1, b) = front[k], front[k + 4]
        triangle(x0, a, x1, b, (x0 + x1) / 2 + (a - b) * 0.8, (a + b) / 2 + (x1 - x0) * 0.8)
no_fill()
stroke("#2b2119" if stil != "mond" else "#f5f1e6")
stroke_weight(10)
rect(5, 5, 790, 790)
