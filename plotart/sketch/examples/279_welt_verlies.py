"""Welt: Verlies"""
# dungeon() teilt die Fläche, setzt in jeden Teil einen Raum und verbindet alle mit Gängen. cell_outline() zieht die Mauern in einem Strich.
size(800, 800)
N = param("Größe", 56, 24, 100)
plan = dungeon(N, N, room=param("Raumgröße", 5, 3, 12), loops=param("Rundwege", 0.15, 0.0, 0.5))
z = 720 / N
tinte, papier, fels = param("Tinte", "#24324f"), "#f7f2e4", "#dcd3bd"
background(fels)
translate(40, 40)
for weg in cell_outline(plan["grid"], z):             # Schraffur rund um die Mauern
    for (x0, y0), (x1, y1) in zip(weg, weg[1:]):
        n = max(1, int(dist(x0, y0, x1, y1) / 7))
        for k in range(n):
            x, y, w = lerp(x0, x1, k / n), lerp(y0, y1, k / n), random(TAU)
            stroke(tinte)
            stroke_weight(0.8)
            for j in (-1, 0, 1):
                line(x + j * 4 * cos(w) - 8 * sin(w), y + j * 4 * sin(w) + 8 * cos(w), x + j * 4 * cos(w) + 8 * sin(w), y + j * 4 * sin(w) - 8 * cos(w))
no_stroke()
fill(papier)
for y, zeile in enumerate(plan["grid"]):
    x = 0
    while x < N:                                      # Boden zeilenweise
        a = x
        while x < N and zeile[x]:
            x += 1
        if x > a:
            rect(a * z, y * z - 0.2, (x - a) * z, z + 0.4)
        x += 1
no_fill()
stroke(color(tinte).alpha(0.25))
stroke_weight(0.6)
for x, y, w, h in plan["rooms"]:
    for k in range(1, w):
        line((x + k) * z, y * z, (x + k) * z, (y + h) * z)
    for k in range(1, h):
        line(x * z, (y + k) * z, (x + w) * z, (y + k) * z)
stroke(tinte)
stroke_weight(3)
for weg in cell_outline(plan["grid"], z):
    polyline(weg)
stroke_weight(1.6)
fill(papier)
for x, y, quer in plan["doors"]:
    b, h = (0.3, 0.9) if quer else (0.9, 0.3)
    rect((x - b / 2) * z, (y - h / 2) * z, b * z, h * z)
fill(tinte)
no_stroke()
text_align(CENTER, CENTER)
text_size(z * 1.7)
for k, (x, y, w, h) in enumerate(plan["rooms"], 1):
    text(str(k), (x + w / 2) * z, (y + h / 2) * z)
