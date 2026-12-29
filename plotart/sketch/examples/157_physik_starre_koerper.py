"""Physik: Starre Körper"""
# Kisten, Kugeln und Vielecke mit Gewicht, Reibung und Rückprall: Sie fallen, kippen, stapeln sich und stoßen
# zusammen (wie mit Box2D in Processing). 🎮 Interaktiv: Mausklick wirft einen Körper dazu, die Pendelkugel
# reißt den Turm um. Verfahren: Erin Catto, Sequential Impulses (2006)
size(800, 800)
animation(frames=360, fps=30)

szene = param("Szene", "abriss", options=[("abriss", "Turm und Abrisskugel"), ("haufen", "Haufen in der Schale"),
                                          ("mobile", "Fallende Ketten")])
anzahl = param("Anzahl", 70, 10, 130)
rueckprall = param("Rückprall", 0.1, 0.0, 0.9)
reibung = param("Reibung", 0.5, 0.0, 1.0)
pal = palette(param("Palette", "bauhaus", options=palettes()))

hell, farben = pal[0], pal[1:]
welt = RigidWorld(gravity=(0, 0.35), bounds=(0, 0, width, height - 40))
opt = dict(bounce=rueckprall, friction=reibung)
kugel = None


def zufallskoerper(x, y):
    r = random(16, 34)
    art = random_int(0, 2)
    if art == 0:
        k = welt.circle(x, y, r, **opt)
    elif art == 1:
        k = welt.box(x, y, r * 2.2, r * random(0.9, 1.8), random(TWO_PI), **opt)
    else:
        n = random_int(3, 6)
        k = welt.polygon([(x + r * 1.2 * cos(TWO_PI * i / n), y + r * 1.2 * sin(TWO_PI * i / n)) for i in range(n)], **opt)
    k.data = random_choice(farben)
    return k


if szene == "abriss":
    reihen = max(3, anzahl // 6)
    for j in range(min(reihen, 15)):
        for i in range(4):
            k = welt.box(470 + i * 62 + (j % 2) * 15, height - 58 - j * 36, 60, 36, **opt)
            k.data = farben[(i + j) % len(farben)]
    kugel = welt.circle(60, 190, 52, density=5, bounce=0.1)
    kugel.data = farben[-1]
    welt.pin(kugel, None, 420, 60)          # hängt an einem Punkt der Leinwand
elif szene == "haufen":
    for a in range(12):                    # Schale aus festen Wänden
        w0, w1 = PI * a / 12, PI * (a + 1) / 12
        welt.wall(400 + 360 * cos(w0), 380 + 360 * sin(w0), 400 + 360 * cos(w1), 380 + 360 * sin(w1), 14, friction=reibung)
    for i in range(anzahl):
        zufallskoerper(random(170, 630), 330 - i * 24)
else:
    for s in range(6):
        x, vorher = 130 + s * 108, None
        for j in range(3 + s % 3 * 2):
            k = welt.box(x, 60 + j * 62, 20 + j * 7, 56, **opt)
            k.data = farben[(s + j) % len(farben)]
            welt.pin(k, vorher, x, 32 + j * 62)
            vorher = k
    for i in range(anzahl // 3):
        k = zufallskoerper(random(80, 720), -60 - i * 55)


def draw():
    if mouse_is_pressed and frame_count % 5 == 0:
        zufallskoerper(mouse_x, mouse_y)
    welt.step()
    background(hell)
    no_stroke()
    fill(color(farben[-1]).alpha(0.12))
    rect(0, height - 40, width, 40)
    for k in welt.bodies:
        if k.fixed:
            fill(color(farben[-1]).alpha(0.85))
            polygon(k.points)
            continue
        fill(k.data)
        if k.is_circle:
            circle(k.x, k.y, 2 * k.r)
            stroke(hell)
            stroke_weight(2)
            line(k.x, k.y, k.x + k.r * 0.8 * cos(k.angle), k.y + k.r * 0.8 * sin(k.angle))
            no_stroke()
        else:
            polygon(k.points)
    if kugel:                              # Seil und Aufhängung
        stroke(farben[-1])
        stroke_weight(4)
        line(420, 60, kugel.x, kugel.y)
        no_stroke()
        fill(farben[-1])
        circle(420, 60, 16)
