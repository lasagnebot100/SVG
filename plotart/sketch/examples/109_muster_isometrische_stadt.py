"""Muster: Isometrische Stadt"""
# Häuserblöcke mit Straßen, Fenstern und Parks. Von hinten nach vorne gezeichnet, verdeckt sich alles von selbst.
# Angeregt von „Isometric city“ auf linjal.app; eigener Code mit iso_box(). Reine Vektoren.
size(800, 800)

feld = param("Größe", 17, 5, 30)
strasse = param("Straße alle", 4, 2, 8)
hoehe = param("Höhe", 7.5, 0.5, 12.0)
zentrum = param("Hochhäuser in der Mitte", 0.7, 0.0, 1.0)
parks = param("Parks", 0.12, 0.0, 0.6)
fenster = param("Fenster", True)
pal = palette(param("Palette", "terrakotta", options=palettes()))
hell = sorted(pal, key=lambda c: sum(color(c).rgba[:3]))
background(hell[-1])
s = 860 / (feld * sqrt(3))
translate(400, 400 - feld * s / 2 + hoehe * s * 0.25)
stroke_join(ROUND)


def block(x, y, z, w, d, h, farbe, scheiben=False):
    oben, links, rechts = iso_box(x, y, z, w, d, h, s)
    stroke(lerp_color(farbe, hell[0], 0.6))
    stroke_weight(0.5)
    for form, ton in ((oben, lerp_color(farbe, "#ffffff", 0.28)), (links, farbe), (rechts, lerp_color(farbe, hell[0], 0.4))):
        fill(ton)
        polygon(form)
    if scheiben and h > 0.5:
        no_stroke()
        for seite in (0, 1):
            for e in range(int(h / 0.42)):
                for f in range(3):
                    if chance(0.12):
                        continue
                    a, b, u = 0.12 + f * 0.28, 0.12 + f * 0.28 + 0.18, z + 0.14 + e * 0.42
                    ecken = [(a, u), (b, u), (b, u + 0.24), (a, u + 0.24)]
                    fill(hell[-1] if chance(0.25) else lerp_color(farbe, hell[0], 0.65 if seite == 0 else 0.85))
                    polygon([iso_point(x + w * q, y + d, r, s) if seite == 0 else iso_point(x + w, y + d * q, r, s)
                             for q, r in ecken])


def baum(x, y):
    px, py = iso_point(x, y, 0, s)
    no_stroke()
    for k, ton in ((1.0, 0.3), (0.72, 0.0)):
        fill(lerp_color("#5e8c5a", hell[0], ton))
        ellipse(px - (1 - k) * s * 0.12, py - s * 0.3 - (1 - k) * s * 0.12, s * 0.36 * k, s * 0.5 * k)


block(0, 0, -0.5, feld, feld, 0.5, lerp_color(hell[0], hell[-1], 0.55))
for summe in range(2 * feld - 1):
    for x in range(max(0, summe - feld + 1), min(feld, summe + 1)):
        y = summe - x
        if x % strasse == 0 or y % strasse == 0:
            if x % strasse and y % strasse == 0 or y % strasse and x % strasse == 0:
                stroke(hell[-1])                  # Mittelstreifen
                stroke_weight(1)
                a, b = ((x + 0.3, y + 0.5), (x + 0.7, y + 0.5)) if x % strasse else ((x + 0.5, y + 0.3), (x + 0.5, y + 0.7))
                line(*iso_point(*a, 0, s), *iso_point(*b, 0, s))
            continue
        if chance(parks):
            block(x, y, 0, 1, 1, 0.06, color("#8fb573"))
            for _ in range(4):
                baum(x + random(0.2, 0.8), y + random(0.2, 0.8))
            continue
        weit = dist(x, y, feld / 2, feld / 2) / (feld * 0.7)
        h = max(0.5, hoehe * (random(0.15, 0.6) * (1 - zentrum) + zentrum * random(0.35, 1) * max(0, 1 - weit) ** 1.6 + 0.08))
        farbe = random_choice(hell[1:-1])
        block(x + 0.08, y + 0.08, 0, 0.84, 0.84, h, farbe, fenster)
        if h > hoehe * 0.45:                      # Aufsatz und Antenne
            block(x + 0.25, y + 0.25, h, 0.5, 0.5, h * 0.18, farbe)
        elif chance(0.5):
            block(x + 0.2, y + 0.3, h, 0.25, 0.25, 0.18, hell[-2])
