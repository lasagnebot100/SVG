"""Glitch: Silhouetten aus Wellen"""
# Eine Figur, gezeichnet aus einer einzigen Zickzack-Linie, die in einen Block übergeht (morph_shapes()).
# Angeregt von den Silhouetten auf adamfuhrer.com; Figur und Code sind selbst entworfen.
size(800, 800)
animation(frames=240, fps=30)

figuren = param("Figuren", 4, 1, 9)
abstand = param("Zeilenabstand", 6, 2, 30)
ziel = param("Ziel", "kreis", options=[("kreis", "Kreis"), ("block", "Block"), ("stern", "Stern")])
umriss = param("Nur Umriss", False)
versatz = param("Versatz", 5.0, 0.0, 25.0)
staerke = param("Strichstärke", 1.8, 0.5, 5.0)
halb = [(0, -100), (9, -98), (14, -90), (13, -80), (7, -72), (8, -66), (24, -62), (31, -54), (35, -30), (40, -4), (37, 4),
        (32, 2), (26, -22), (21, -38), (20, -14), (22, 16), (21, 56), (19, 92), (26, 99), (8, 99), (6, 50), (2, 14)]
figur = chaikin(halb + [(-x, y) for x, y in reversed(halb[1:])], 2, True)
andere = {"kreis": [(44 * sin(k * TWO_PI / 90), -44 * cos(k * TWO_PI / 90)) for k in range(90)],
          "block": [(-34, -98), (34, -98), (34, 98), (-34, 98)],
          "stern": [((52 if k % 2 == 0 else 22) * sin(k * PI / 5), -(52 if k % 2 == 0 else 22) * cos(k * PI / 5)) for k in range(10)]}
wege = []


def motiv(farbe):
    stroke(farbe)
    for weg in wege:
        polyline(weg)


def draw():
    background("#000000")
    no_fill()
    stroke_weight(staerke)
    stroke_join(ROUND)
    wege.clear()
    platz = 760 / figuren
    gross = min(3.6, platz / 88)
    for k in range(figuren):
        anteil = k / (figuren - 1) if figuren > 1 else 0
        welle = 0.5 - 0.5 * cos(TWO_PI * (t + 0.5 * anteil))
        form = morph_shapes(figur, andere[ziel], welle, 220)
        form = [(20 + platz * (k + 0.5) + x * gross, 400 + y * gross) for x, y in form]
        if umriss:
            wege.append(form + form[:1])
            continue
        ketten = []                               # Rumpf, Arme und Beine werden eigene Zickzack-Linien
        for (x0, y), (x1, _) in hatch_polygon(form, abstand * gross / 2.2, 0):
            a, b = min(x0, x1), max(x0, x1)
            for kette in ketten:
                ya, c, d = kette[-1]
                if 0 < y - ya < abstand * gross / 2.2 * 1.5 and a < d and b > c:
                    kette.append((y, a, b))
                    break
            else:
                ketten.append([(y, a, b)])
        for kette in ketten:
            weg = [(z[1] if i % 2 else z[2], z[0]) for i, z in enumerate(kette)]
            if len(weg) > 1:
                wege.append(weg)
    rgb_split(motiv, versatz)
