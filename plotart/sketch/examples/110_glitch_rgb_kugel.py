"""Glitch: Kugel in Rot, Grün und Blau"""
# Drei Farblagen liegen leicht versetzt übereinander und mischen sich zu Weiß. Unten lösen sich die Linien.
# Angeregt vom Farbversatz in Adam Fuhrers Arbeiten (adamfuhrer.com); eigenes Motiv, eigener Code.
size(800, 800)
animation(frames=240, fps=30)

form = param("Form", "kugel", options=[("kugel", "Kugel"), ("tuch", "Tuch"), ("tropfen", "Tropfen")])
linien = param("Linien", 60, 10, 120)
versatz = param("Versatz", 7.0, 0.0, 30.0)
loesen = param("Ausfransen", 0.35, 0.0, 1.0)
staerke = param("Strichstärke", 1.5, 0.4, 4.0)
flug = [(random(0.45, 1), random(), random(-0.5, 0.5)) for _ in range(linien)]


def punkt(k, a):
    """Punkt der Linie k (0 … linien-1) beim Winkel a (0 … 1)."""
    v = (k + 0.5) / linien
    if form == "tuch":
        x, y = a * 2 - 1, v * 2 - 1
        z = 0.35 * sin(TWO_PI * (a + t)) * (0.3 + v) + 0.2 * sin(TWO_PI * (2 * a - v + t))
        return 400 + 270 * x + 60 * z, 400 + 230 * y + 170 * z
    b = PI * v
    r = sin(b) * (1 if form == "kugel" else 0.35 + 0.65 * v)
    x, y, z = r * cos(TWO_PI * a), -cos(b), r * sin(TWO_PI * a)
    kipp = 0.62 + 0.12 * sin(TWO_PI * t)
    return 400 + 270 * x, 390 + 270 * (y * cos(kipp) - z * sin(kipp))


wege = []


def motiv(farbe):
    stroke(farbe)
    for weg in wege:
        polyline(weg)


def draw():
    background("#000000")
    no_fill()
    stroke_weight(staerke)
    wege.clear()
    for k in range(linien):
        frei = max(0, (k / linien - (1 - loesen)) / max(0.01, loesen)) if form != "tuch" else 0
        offen = (0.12 + 0.3 * frei) * flug[k][0] if frei else 0     # so viel der Linie ist abgewickelt
        weg = []
        if offen:                                 # das lose Ende fliegt in Richtung der Kreislinie davon
            (x0, y0), (x1, y1) = punkt(k, offen), punkt(k, offen - 0.01)
            w = atan2(y1 - y0, x1 - x0)
            for i in range(25):
                weg.insert(0, (x0, y0))
                w += 0.035 * (flug[k][2] + 0.7 * sin(TWO_PI * (t + flug[k][1]) - i * 0.25))
                lang = 11 * flug[k][0] * (0.6 + frei)
                x0, y0 = x0 + lang * cos(w), y0 + lang * sin(w)
        for i in range(73):
            weg.append(punkt(k, lerp(offen, 1, i / 72)))
        wege.append(weg)
    rgb_split(motiv, versatz, versatz * 0.15)
