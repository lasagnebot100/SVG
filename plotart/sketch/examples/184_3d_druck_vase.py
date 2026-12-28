"""3D-Druck: Gedrehte Vase"""
# Ein geschlossener Körper aus übereinanderliegenden Ringen. Als STL: python -m plotart sketch 184 --stl 120
# Im Slicer den „Vasenmodus“ einschalten, dann wird die Wand in einer durchgehenden Bahn gedruckt.
# Geneigt wird nur die Kamera, das Modell selbst steht gerade: So kommt es richtig auf das Druckbett.
size(800, 800)
zacken = param("Rippen", 9, 3, 24)
tiefe = param("Rippentiefe", 0.12, 0.0, 0.3)
drehung = param("Drehung", 0.45, -1.5, 1.5)
farbe = param("Farbe", "#d98a5b")

ringe, ecken, hoch = 70, 144, 420
bauch, hals = random(0.25, 0.5), random(0.55, 0.8)
punkte, flaechen = [], []
for j in range(ringe + 1):
    h = j / ringe
    profil = 95 + 75 * sin(PI * h ** (0.6 + bauch)) - 42 * smoothstep(hals - 0.25, hals + 0.1, h) + 45 * h ** 6
    for i in range(ecken):
        w = TWO_PI * i / ecken
        r = profil * (1 + tiefe * cos(zacken * w) * sin(PI * min(1, h * 1.15 + 0.08)))
        w += drehung * h * TWO_PI / 2
        punkte.append((cos(w) * r, hoch / 2 - h * hoch, sin(w) * r))
for j in range(ringe):
    for i in range(ecken):
        a, b = j * ecken + i, j * ecken + (i + 1) % ecken
        flaechen.append((a, b, b + ecken, a + ecken))
for mitte, rand, um in ((hoch / 2, 0, False), (-hoch / 2, ringe * ecken, True)):       # Boden und Deckel
    punkte.append((0, mitte, 0))
    for i in range(ecken):
        a, b = rand + i, rand + (i + 1) % ecken
        flaechen.append((len(punkte) - 1, a, b) if um else (len(punkte) - 1, b, a))

background("#23262e")
camera(0, -330, 760, 0, 10, 0)
ambient_light(70)
directional_light(color(255), 0.7, 0.6, -0.7)
directional_light(color("#5f7fb8"), -0.9, 0.1, -0.3)
no_stroke()
fill(farbe)
mesh(punkte, flaechen, True)
