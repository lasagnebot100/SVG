"""Muster: Blumenranken"""
# Geschwungene Stängel mit Blättern, Locken und Blüten, wie auf einem Stoffdruck. Jede Ranke meidet die anderen.
# Angeregt von „Botanical“ auf linjal.app, eigener Code. Reine Vektoren.
size(800, 800)

ranken = param("Ranken", 60, 1, 120)
blattgroesse = param("Blattgröße", 34, 10, 80)
blueten = param("Blüten", 0.75, 0.0, 1.0)
schwung = param("Schwung", 1.0, 0.0, 2.5)
pal = palette(param("Palette", "wald", options=palettes()))
stoff = param("Stoff", "#f4eddc")
gruen = param("Blätter", "#2f5d4a")
rot = param("Blüten (Farbe)", "#d9782d")
background(stoff)
belegt = []


def frei(x, y, r):
    return all(dist(x, y, a, b) > r + c for a, b, c in belegt)


def blatt(x, y, winkel, lang, farbe):
    """Ein Blatt aus zwei Bögen mit Mittelrippe."""
    with push():
        translate(x, y)
        rotate(winkel)
        no_stroke()
        fill(farbe)
        oben = [(lang * k / 12, -lang * 0.24 * sin(PI * (k / 12) ** 0.8)) for k in range(13)]
        unten = [(lang * k / 12, lang * 0.2 * sin(PI * (k / 12) ** 0.7)) for k in range(12, -1, -1)]
        polygon(oben + unten)
        stroke(lerp_color(farbe, stoff, 0.55))
        stroke_weight(0.9)
        line(lang * 0.06, 0, lang * 0.86, 0)
        for k in range(2, 6):
            line(lang * k / 7, 0, lang * (k + 0.8) / 7, -lang * 0.12)
            line(lang * k / 7, 0, lang * (k + 0.8) / 7, lang * 0.1)


def bluete(x, y, r):
    n = random_int(5, 9)
    start = random(TWO_PI)
    with push():
        translate(x, y)
        for lage, ton in ((1.0, 0.0), (0.66, 0.35)):
            fill(lerp_color(rot, stoff, ton))
            stroke(lerp_color(rot, "#000000", 0.35))
            stroke_weight(0.8)
            for k in range(n):
                with push():
                    rotate(start + TWO_PI * (k + lage) / n)
                    ellipse(r * 0.55 * lage, 0, r * 0.95 * lage, r * 0.62 * lage)
        no_stroke()
        fill(lerp_color(rot, "#3a1a08", 0.6))
        circle(0, 0, r * 0.42)
        fill(lerp_color(rot, "#ffffff", 0.6))
        for k in range(8):
            circle(r * 0.14 * cos(k * PI / 4), r * 0.14 * sin(k * PI / 4), r * 0.05)


def locke(x, y, winkel, r, hand):
    """Eine Ranke, die sich einrollt."""
    weg = []
    for k in range(34):
        weg.append((x, y))
        winkel += hand * (0.05 + k * 0.017)
        x, y = x + r * 0.13 * cos(winkel), y + r * 0.13 * sin(winkel)
    no_fill()
    stroke(gruen)
    stroke_weight(1.3)
    polyline(weg)


kopf = []
for nr in range(ranken):
    for _ in range(60):
        x, y = random(30, 770), random(30, 770)
        if frei(x, y, blattgroesse * 0.9):
            break
    else:
        continue
    winkel, takt, seite = random(TWO_PI), random(100), 1
    ton = lerp_color(gruen, random_choice(pal[1:]), random(0, 0.35))
    weg, neu, blaetter = [(x, y)], [(x, y, blattgroesse * 0.6)], []
    for schritt in range(130):
        winkel += schwung * (noise(takt + schritt * 0.03) - 0.5) * 0.22 + schwung * 0.03 * sin(takt + schritt * 0.05)
        x, y = x + 4 * cos(winkel), y + 4 * sin(winkel)
        if not frei(x, y, blattgroesse * 0.45) or not (-20 < x < 820 and -20 < y < 820):
            break
        weg.append((x, y))
        neu.append((x, y, blattgroesse * 0.6))
        if schritt % 7 == 4:
            seite = -seite
            blaetter.append((x, y, winkel + seite * random(0.7, 1.05), blattgroesse * random(0.75, 1.1) * (1 - schritt / 260), seite))
    if len(weg) < 9:
        continue
    belegt += neu
    no_fill()
    stroke(ton)
    stroke_weight(2.4)
    stroke_cap(ROUND)
    polyline(weg)
    for k, (a, b, w, l, hand) in enumerate(blaetter):
        if k % 5 == 3:
            locke(a, b, w, l, hand)
        else:
            blatt(a, b, w, l, ton if k % 3 else lerp_color(ton, stoff, 0.35))
    if chance(blueten):
        kopf.append((*weg[-1], blattgroesse * random(0.55, 0.85)))
for x, y, r in kopf:
    bluete(x, y, r)
