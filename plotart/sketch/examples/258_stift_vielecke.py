"""Stift: Kranz aus Vielecken"""
# Sechs Sechsecke bilden einen Kranz, jedes zerfällt in unregelmäßige Zellen. nest_polygon() füllt jede Zelle mit
# immer kleineren Kopien, auf Wunsch in einem einzigen Strich. Sechsfach gedreht, in zwei Farben.
size("A5")
zellen = param("Zellen je Sechseck", 11, 3, 40)
abstand = param("Linienabstand (mm)", 1.15, 0.5, 4.0)
fuge = param("Fuge (mm)", 0.8, 0.2, 3.0)
ein_zug = param("Ein Strich je Zelle", False)
stifte = ["#8a2f7c", "#5f8f8c"]

background("#faf7f1")
no_fill()
stroke_weight(0.35)
stroke_join(ROUND)
seite = 21
hoehe = seite * sqrt(3) / 2
sechseck = [(cos(PI / 3 * i) * seite, sin(PI / 3 * i) * seite) for i in range(6)]
punkte = []
while len(punkte) < zellen:
    x, y = random(-seite, seite), random(-hoehe, hoehe)
    if point_in_polygon(x, y, sechseck):
        punkte.append((x, y))


def beschnitten(zelle):
    """Zelle auf das Sechseck zuschneiden (beide ohne einspringende Ecken)."""
    for i in range(6):
        a = PI / 3 * (i + 0.5)
        innen = []
        for p, q in zip(zelle, zelle[1:] + zelle[:1]):
            dp, dq = p[0] * cos(a) + p[1] * sin(a) - hoehe, q[0] * cos(a) + q[1] * sin(a) - hoehe
            if dp <= 0:
                innen.append(p)
            if dp * dq < 0:
                innen.append((lerp(p[0], q[0], dp / (dp - dq)), lerp(p[1], q[1], dp / (dp - dq))))
        zelle = innen
    return zelle


for _ in range(3):                                 # gleichmäßiger verteilen
    punkte = [centroid(beschnitten(z)) for z in voronoi_cells(punkte, -seite, -seite, seite, seite)]
felder = [(beschnitten(z), random_int(0, 1)) for z in voronoi_cells(punkte, -seite, -seite, seite, seite)]

translate(width / 2, height / 2)
for k in range(6):
    push()
    rotate(PI / 3 * k)
    translate(0, -2 * hoehe)
    for form, farbe in felder:
        stroke(stifte[(farbe + k) % 2])
        for linie in nest_polygon(form, abstand, fuge / 2, spiral=ein_zug):
            polyline(linie)
    pop()
