"""Plakat: Eine Form, ein Wort"""
# Ein Plakat mit einer großen Figur und einem großen Wort. Die Angaben am Rand beschreiben die Figur wirklich.
# Angeregt von „Figures“ auf linjal.app, eigener Code. Nahtlose Schleife.
size(800, 1000)
animation(frames=240, fps=30)

figur = param("Figur", "band", options=[("band", "Gedrehtes Band"), ("rosette", "Rosette"), ("ringe", "Verformte Ringe"),
                                        ("faecher", "Fächer"), ("knoten", "Knoten")])
teile = param("Teile", 48, 12, 120)
eigenes = param("Eigenes Wort", "")
grund = param("Grund", "#e8401f")
farbe = param("Farbe", "#fff3e2")
wort, angabe = {"band": ("KARUSSELL", "1 HALBE DREHUNG"), "rosette": ("KORONA", "RADIUS 320"), "ringe": ("BASALT", "3 BEULEN"),
                "faecher": ("FALTER", "300 GRAD"), "knoten": ("SCHLINGE", "3 KREUZUNGEN")}[figur]
wort = (eigenes or wort).upper()
zufall = random(100)


def drehen(p, a, b):
    x, y, z = p
    x, z = x * cos(a) + z * sin(a), -x * sin(a) + z * cos(a)
    return x, y * cos(b) - z * sin(b), y * sin(b) + z * cos(b)


def streifen(kanten):
    """Vierecke zwischen den Kantenpaaren, abwechselnd in Farbe und Grund, von hinten nach vorne."""
    fl = []
    for i, (a, b) in enumerate(kanten):
        c, d = kanten[(i + 1) % len(kanten)]
        fl.append((a[2] + b[2] + c[2] + d[2], i, [(p[0], p[1]) for p in (a, b, d, c)]))
    for _, i, ecken in sorted(fl):
        c = farbe if i % 2 else grund
        fill(c)
        stroke(c)
        stroke_weight(0.6)
        polygon(ecken)


def draw():
    background(grund)
    with push():
        translate(400, 440)
        if figur == "band":                       # Möbiusband: 2 · teile Felder, eine halbe Drehung
            kanten = []
            for i in range(2 * teile + 1):
                u = TWO_PI * i / (2 * teile)
                paar = []
                for v in (-110, 110):
                    r = 230 + v * cos(u / 2 + TWO_PI * t)
                    paar.append(drehen((r * cos(u), v * sin(u / 2 + TWO_PI * t), r * sin(u)), 0.5, -0.75))
                kanten.append(paar)
            fl = []
            for i in range(2 * teile):
                (a, b), (c, d) = kanten[i], kanten[i + 1]
                fl.append((a[2] + b[2] + c[2] + d[2], i, [(p[0] * 1.1, p[1] * 1.1) for p in (a, b, d, c)]))
            for _, i, ecken in sorted(fl):
                c = farbe if i % 2 else grund
                fill(c)
                stroke(c)
                stroke_weight(0.6)
                polygon(ecken)
        elif figur == "knoten":                   # Kleeblattknoten als Band
            kanten = []
            for i in range(4 * teile):
                u = TWO_PI * i / (4 * teile)
                mitte = [(sin(w) + 2 * sin(2 * w), cos(w) - 2 * cos(2 * w), -1.5 * sin(3 * w)) for w in (u, u + 0.01)]
                (x, y, z), (x1, y1, _) = mitte
                w = atan2(y1 - y, x1 - x) + HALF_PI
                b = 0.52
                kanten.append([(105 * (x + s * b * cos(w)), 105 * (y + s * b * sin(w)), 105 * z) for s in (-1, 1)])
            kanten = [[(p[0] * cos(TWO_PI * t / 3) - p[1] * sin(TWO_PI * t / 3), p[0] * sin(TWO_PI * t / 3) + p[1] * cos(TWO_PI * t / 3), p[2])
                       for p in paar] for paar in kanten]
            streifen(kanten)
        elif figur == "rosette":
            no_fill()
            stroke(farbe)
            stroke_weight(1.6)
            for i in range(teile):
                with push():
                    rotate(TWO_PI * (i + t) / teile)
                    polyline([(170 + 150 * cos(u * PI / 40), (105 + 40 * cos(3 * u * PI / 40)) * sin(u * PI / 40)) for u in range(81)])
        elif figur == "ringe":
            no_fill()
            stroke(farbe)
            stroke_weight(3.2)
            for i in range(teile // 2):
                q = (i + 1) / (teile // 2)
                weg = []
                for u in range(181):
                    a = u * PI / 90
                    beule = 1 + 0.28 * q * sin(3 * a + TWO_PI * t + q) + 0.12 * q * sin(2 * a - TWO_PI * t + zufall)
                    r = (60 + 230 * q) * beule
                    weg.append((r * cos(a), r * sin(a)))
                polyline(weg)
        else:
            no_stroke()
            for i in range(teile):
                a = radians(120) + radians(300) * i / teile
                b = radians(300) / teile
                falte = 0.5 + 0.5 * sin(TWO_PI * (t + i / teile * 2))
                r = 270 + 40 * falte
                fill(lerp_color(farbe, grund, 0.0 if i % 2 else 0.55 + 0.3 * falte))
                polygon([(60 * cos(a), 60 * sin(a)), (r * cos(a), r * sin(a)), (r * cos(a + b), r * sin(a + b)), (60 * cos(a + b), 60 * sin(a + b))])
    stroke(farbe)
    stroke_weight(1.5)
    line(40, 78, 760, 78)
    line(40, 925, 760, 925)
    no_stroke()
    fill(farbe)
    text_font("monospace")
    text_size(17)
    text_align(LEFT, BOTTOM)
    text(figur.upper().replace("AE", "Ä"), 40, 68)
    text(f"{teile} TEILE", 40, 958)
    text_align(RIGHT, BOTTOM)
    text(f"NR. {seed}", 760, 68)
    text(angabe, 760, 958)
    text_font("Arial")
    text_style(BOLD)
    text_align(LEFT, BOTTOM)
    text_size(min(150, 720 / (0.72 * max(1, len(wort)))))
    text(wort, 36, 912)
    text_style(NORMAL)
