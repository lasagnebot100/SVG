"""Welt: Höhlensystem"""
# Zufällige Felder, ein paar Runden Zellautomat, und aus dem Rauschen werden Hallen; Tunnel verbinden, was getrennt blieb.
# Die Schraffur läuft am Fels entlang wie auf alten Höhlenplänen. Reine Linien, gut für den Plotter.
size(800, 800)
N = param("Feinheit", 80, 30, 140)
hoehle = caves(N, N, fill=param("Enge", 0.46, 0.38, 0.52), steps=param("Glättung", 5, 1, 10))
z = 740 / N
tinte = param("Tinte", "#2c2a33")
background("#f4eedf")
translate(30, 30)
feld = [[float(v) for v in zeile] for zeile in hoehle]
for _ in range(2):                                    # weichzeichnen, damit die Wände rund werden
    feld = [[sum(feld[constrain(y + j, 0, N - 1)][constrain(x + i, 0, N - 1)] for i in (-1, 0, 1) for j in (-1, 0, 1)) / 9
             for x in range(N)] for y in range(N)]
no_fill()
stroke_cap(ROUND)


def wert(x, y):
    return feld[int(constrain(y / z, 0, N - 1))][int(constrain(x / z, 0, N - 1))]


for weg in contour_lines(feld, 0.45, z / 2, z / 2, z):
    weg = resample(chaikin(weg, 2), 4.5)
    stroke(tinte)
    stroke_weight(0.7)
    for (x0, y0), (x1, y1) in zip(weg, weg[1:]):      # kurze Striche in den Fels hinein
        d = dist(x0, y0, x1, y1) or 1
        nx, ny = (y1 - y0) / d, (x0 - x1) / d
        if wert(x0 + nx * z, y0 + ny * z) > wert(x0 - nx * z, y0 - ny * z):
            nx, ny = -nx, -ny
        r = random(5, 15)
        line(x0, y0, x0 + nx * r + random(-1.5, 1.5), y0 + ny * r + random(-1.5, 1.5))
    stroke_weight(2.4)
    polyline(weg)
stroke_weight(0.8)
for _ in range(param("Steine", 160, 0, 600)):
    x, y = random(740), random(740)
    if wert(x, y) > 0.9:
        r = random(2, 6)
        polygon([(x + r * cos(k * TAU / 6) * random(0.7, 1.2), y + r * sin(k * TAU / 6) * random(0.7, 1.2)) for k in range(6)])
