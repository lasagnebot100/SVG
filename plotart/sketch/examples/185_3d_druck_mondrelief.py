"""3D-Druck: Mondrelief"""
# Ein Graustufenbild als Höhenkarte: hell = hoch. Als STL: python -m plotart sketch 185 --relief-stl 100
# Mit --lithophanie wird Dunkles dick: Hält man den Druck gegen das Licht, erscheint wieder das Bild.
size(480, 480)
krater = param("Krater", 70, 10, 200)
rau = param("Rauheit", 0.35, 0.0, 1.0)

feld = [[0.42 + 0.3 * rau * (noise(x * 0.02, y * 0.02) - 0.5) * 2 + 0.12 * rau * (noise(x * 0.09 + 50, y * 0.09) - 0.5)
         for x in range(240)] for y in range(240)]
for _ in range(krater):
    r = 3 + 34 * random() ** 4
    cx, cy = random(240), random(240)
    for y in range(max(0, int(cy - 2 * r)), min(240, int(cy + 2 * r) + 1)):
        for x in range(max(0, int(cx - 2 * r)), min(240, int(cx + 2 * r) + 1)):
            d = dist(x, y, cx, cy) / r
            if d < 1:                              # Schüssel mit Rand
                feld[y][x] += r * 0.011 * (d * d * 1.7 - 1.0)
            elif d < 2:                            # Auswurf rund um den Krater
                feld[y][x] += r * 0.011 * 0.7 * (2 - d) ** 3

image([[constrain(v, 0, 1) for v in zeile] for zeile in feld], 0, 0, width, height)
