"""Glitch: Zerfallender Würfel"""
# Ein Würfel aus kleinen Feldern löst sich nach unten hin auf und setzt sich wieder zusammen.
# Angeregt von den Würfeln auf adamfuhrer.com; eigener Code. Nahtlose Schleife.
size(800, 800)
animation(frames=240, fps=30)

felder = param("Felder je Kante", 16, 4, 28)
zerfall = param("Zerfall", 0.65, 0.0, 1.0)
versatz = param("Versatz", 6.0, 0.0, 25.0)
staerke = param("Strichstärke", 1.4, 0.4, 4.0)
fuellung = param("Gefüllt", False)
s = 230 / felder
stuecke = []
for i in range(felder):
    for j in range(felder):
        for seite in range(3):
            stuecke.append((seite, i, j, random(), random(-1, 1), random(-1, 1)))
formen = []


def ecke(seite, a, b):
    n = felder
    return iso_point(a, b, n, s) if seite == 0 else iso_point(a, n, b, s) if seite == 1 else iso_point(n, a, b, s)


def motiv(farbe):
    if fuellung:
        no_stroke()
        fill(farbe)
    else:
        no_fill()
        stroke(farbe)
        stroke_weight(staerke)
    for f in formen:
        polygon(f)


def draw():
    background("#000000")
    translate(400, 380)
    formen.clear()
    atem = 0.5 - 0.5 * cos(TWO_PI * (t + 0.35))
    for seite, i, j, zufall, dx, dy in stuecke:
        p = [ecke(seite, i + a, j + b) for a, b in ((0.08, 0.08), (0.92, 0.08), (0.92, 0.92), (0.08, 0.92))]
        tief = constrain((p[0][1] + 230) / 460, 0, 1)
        los = max(0, tief - 1 + zerfall * atem * 1.3) * (0.3 + zufall)
        if los:
            mx, my = sum(q[0] for q in p) / 4, sum(q[1] for q in p) / 4
            w = noise(mx * 0.012 + 9, my * 0.012) - 0.5
            vx, vy, kleiner = los * (260 * w + 40 * dx), los * (190 + 60 * dy), 1 - 0.55 * min(1, los)
            c, n = cos(3 * dx * los), sin(3 * dx * los)
            p = [(mx + vx + ((x - mx) * c - (y - my) * n) * kleiner, my + vy + ((x - mx) * n + (y - my) * c) * kleiner) for x, y in p]
        formen.append(p)
    rgb_split(motiv, versatz, versatz * 0.2)
