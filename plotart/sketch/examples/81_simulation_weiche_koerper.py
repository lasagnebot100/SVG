"""Simulation: Weiche Körper"""
# Geleetropfen fallen, quetschen sich und stapeln sich. Die Haut besteht aus Federn, der Inhalt behält
# seine Fläche. 🎮 Interaktiv: gedrückte Maus = Körper anziehen. Idee: Maciej Matyka (Druckmodell)
size(800, 800)
animation(frames=300, fps=30)

anzahl = param("Körper", 26, 3, 45)
groesse = param("Größe", 62, 25, 110)
formtreue = param("Formtreue", 0.02, 0.0, 0.3)
gesichter = param("Gesichter", True)
vorlauf = param("Vorlauf", 60, 0, 300)
pal = palette(param("Palette", "candy", options=palettes()))

welt = SoftBodies(width, height)
spalten = max(1, int(width / (groesse * 2.1)))
for i in range(anzahl):                    # versetzt über dem Bild aufreihen
    r = groesse * random(0.55, 1.0)
    x = (i % spalten + 0.5) * width / spalten + random(-12, 12)
    welt.blob(constrain(x, r, width - r), 500 - (i // spalten) * groesse * 2.1, r, stiffness=formtreue, kind=i)
welt.step(vorlauf)


def draw():
    if mouse_is_pressed:
        welt.pull(mouse_x, mouse_y, 2.5, 220)
    welt.step()
    background(pal[0])
    for k in welt.bodies:
        no_stroke()
        fill(pal[1 + k.kind % (len(pal) - 1)])
        polygon(chaikin(k.points, 2, closed=True))
        if gesichter:
            x, y = k.center
            g = sqrt(k.rest_area) * 0.1
            for seite in (-1, 1):
                fill(255)
                circle(x + seite * g * 1.3, y - g, g * 1.7)
                fill(20)
                circle(x + seite * g * 1.3, y - g * 0.9, g * 0.8)
