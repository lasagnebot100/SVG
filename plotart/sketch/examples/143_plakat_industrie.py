"""Plakat: Industrie-Etikett"""
# Warnband, Strichcode, Zielscheiben und riesige Nummern in lauten Flächenfarben, wie auf Kisten und Maschinen.
# Angeregt von „Nu Industrial“ auf linjal.app, eigener Code. Die Codes sind Zierde und nicht lesbar.
size(800, 800)

raster = param("Raster", 6, 3, 10)
flaeche = param("Größtes Feld", 9, 1, 16)
grund = param("Grund", "#c6f432")
tinte = param("Tinte", "#0b0c0b")
papier = param("Papier", "#f2f3ec")
akzent = param("Akzent", "#ff4a1c")
invers = param("Dunkle Felder", 0.3, 0.0, 1.0)
nummer = f"{random_int(100, 1000)}-{random_choice('ABKLMRSTVX')}"
worte = ["VORSICHT", "OBEN", "PRÜFEN", "KÜHLUNG", "ZERBRECHLICH", "EINLASS", "DRUCK", "TROCKEN", "STOPP", "HEBEN"]
background(grund)
k = 800 / raster


def satz(s, x, y, w, h, farbe, links=False):
    """Fetter Text, der in w × h passt."""
    text_font("Arial")
    text_style(BOLD)
    g = min(h, w / (0.74 * len(s)))
    text_size(g)
    no_stroke()
    fill(farbe)
    text_align(LEFT if links else CENTER, CENTER)
    text(s, x if links else x + w / 2, y + h / 2)


def klein(s, x, y, farbe):
    text_font("monospace")
    text_style(NORMAL)
    text_size(9)
    text_align(LEFT, TOP)
    no_stroke()
    fill(farbe)
    text(s, x, y)


def strichcode(w, h, f, g):
    x = 0
    no_stroke()
    fill(f)
    while x < w - 8:
        b = random_choice([2, 2, 4, 6])
        rect(x, 0, b, h * 0.82)
        x += b + random_choice([2, 3, 5])
    klein(" ".join(str(random_int(10)) for _ in range(int(w / 12))), 0, h * 0.86, f)


def punktcode(w, h, f, g):
    m = min(w, h)
    n = 14
    no_stroke()
    fill(f)
    for i in range(n):
        for j in range(n):
            if i == 0 or j == n - 1 or (j == 0 and i % 2 == 0) or (i == n - 1 and j % 2) or chance(0.48):
                rect((w - m) / 2 + i * m / n, (h - m) / 2 + j * m / n, m / n + 0.3, m / n + 0.3)


def warnband(w, h, f, g):
    no_stroke()
    fill(f)
    s = min(w, h) / 3.2
    x = -h
    while x < w:                                  # Schrägstreifen, sauber am Feld beschnitten
        ecken = [(x, h), (x + s, h), (x + s + h, 0), (x + h, 0)]
        for a, wert, oben in ((0, 0, False), (0, w, True)):
            neu = []
            for (x0, y0), (x1, y1) in zip(ecken, ecken[1:] + ecken[:1]):
                d0, d1 = (wert - x0, wert - x1) if oben else (x0 - wert, x1 - wert)
                if d0 >= 0:
                    neu.append((x0, y0))
                if d0 * d1 < 0:
                    neu.append((lerp(x0, x1, d0 / (d0 - d1)), lerp(y0, y1, d0 / (d0 - d1))))
            ecken = neu
            if len(ecken) < 3:
                break
        if len(ecken) > 2:
            polygon(ecken)
        x += 2 * s


def zielscheibe(w, h, f, g):
    r = min(w, h) / 2
    translate(w / 2, h / 2)
    no_fill()
    stroke(f)
    stroke_cap(SQUARE)
    zaehne = random_choice([24, 36, 48])
    stroke_weight(r * 0.1)
    for i in range(zaehne):
        a = TWO_PI * i / zaehne
        arc(0, 0, 1.88 * r, 1.88 * r, a, a + PI / zaehne)
    for q in (0.8, 0.7, 0.5):
        stroke_weight(r * random_choice([0.02, 0.04, 0.1]))
        a = random(TWO_PI)
        arc(0, 0, 2 * r * q, 2 * r * q, a, a + random(3.5, 6))
    stroke_weight(r * 0.025)
    for i in range(40):
        a = TWO_PI * i / 40
        line(r * 0.2 * cos(a), r * 0.2 * sin(a), r * 0.36 * cos(a), r * 0.36 * sin(a))
    no_stroke()
    fill(f)
    circle(0, 0, r * 0.2)


def pfeile(w, h, f, g):
    no_stroke()
    fill(f)
    quer = w >= h
    n = 3
    lang, s = max(w, h), min(w, h)
    if not quer:
        translate(w, 0)
        rotate(HALF_PI)
    b = min(lang / (n + 0.6), s * 0.9)
    for i in range(n):
        x, y = (lang - b * (n + 0.2)) / 2 + i * b, (s - b) / 2
        polygon([(x, y), (x + b * 0.45, y), (x + b * 0.9, y + b / 2), (x + b * 0.45, y + b), (x, y + b), (x + b * 0.45, y + b / 2)])


def verlaufsraster(w, h, f, g):
    no_stroke()
    fill(f)
    s = 8
    for i in range(int(w / s)):
        for j in range(int(h / s)):
            if (i + j) % 2:
                q = s * (1 - 0.8 * i * s / w)
                rect(i * s + (s - q) / 2, j * s + (s - q) / 2, q, q)


def wort(w, h, f, g):
    satz(random_choice(worte), 0, 0, w, h * 0.72, f)
    for i in range(3):
        klein(random_choice(["LOS", "TYP", "NETTO", "MAX"]) + f" {random_int(10, 999)}", i * w / 3, h * 0.8, f)


def warndreieck(w, h, f, g):
    m = min(w, h) * 0.98
    translate(w / 2, h / 2)
    no_stroke()
    fill(f)
    polygon([(0, -m * 0.46), (m * 0.52, m * 0.44), (-m * 0.52, m * 0.44)])
    fill(g)
    polygon([(-m * 0.055, -m * 0.16), (m * 0.055, -m * 0.16), (m * 0.03, m * 0.17), (-m * 0.03, m * 0.17)])
    circle(0, m * 0.28, m * 0.1)


def nr(w, h, f, g):
    satz(nummer, 0, 0, w, h, f)


arten = [strichcode, punktcode, warnband, zielscheibe, pfeile, verlaufsraster, wort, warndreieck, nr]
felder = sorted(rect_tiling(raster, raster, flaeche, 4), key=lambda q: -q[2] * q[3])
vorrat = [zielscheibe, nr] + shuffle(arten * 20)
for i, (x, y, w, h) in enumerate(felder):
    f, g = tinte, random_choice([grund, grund, papier, akzent])
    if chance(invers):
        f, g = g, tinte
    with push():
        translate(x * k, y * k)
        fill(g)
        stroke(tinte)
        stroke_weight(1.5)
        rect(0, 0, w * k, h * k)
        rand = 12
        translate(rand, rand)
        breite, hoch = w * k - 2 * rand, h * k - 2 * rand
        moeglich = [a for a in vorrat if not (a in (wort, nr) and w < 2) and not (a is strichcode and h > w * 1.5)]
        art = moeglich[0]
        vorrat.remove(art)
        art(breite, hoch, f, g)
stroke(color(tinte).alpha(0.6))
stroke_weight(1)
for i in range(1, raster):                        # Passkreuze
    for j in range(1, raster):
        line(i * k - 6, j * k, i * k + 6, j * k)
        line(i * k, j * k - 6, i * k, j * k + 6)
