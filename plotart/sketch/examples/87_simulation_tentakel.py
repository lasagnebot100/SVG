"""Simulation: Tentakel"""
# Jeder Fangarm ist eine Kette aus festen Gliedern. Der Fuß bleibt stehen, die Spitze greift nach dem Ziel.
# 🎮 Interaktiv: gedrückte Maus = Ziel. Verfahren: FABRIK, Aristidou und Lasenby (2011). Reine Vektoren.
size(800, 800)
animation(frames=300, fps=30)

arme = param("Arme", 16, 1, 40)
glieder = param("Glieder", 26, 4, 60)
knick = param("Größter Knick (Grad)", 16, 4, 90)
dicke = param("Dicke", 46, 4, 100)
pal = palette(param("Palette", "ozean", options=palettes()))


def helligkeit(c):
    c = color(c)
    return 0.3 * c.r + 0.59 * c.g + 0.11 * c.b


kontrast = max(pal[1:], key=lambda c: abs(helligkeit(c) - helligkeit(pal[0])))

tentakel = []
for i in range(arme):                      # rund um einen Körper in der Bildmitte
    w = 360 * i / arme
    lang = random(230, 350)
    tentakel.append((Chain(width / 2 + cos(radians(w)) * 70, height / 2 + sin(radians(w)) * 70, glieder,
                           lang / glieder, bend=knick, angle=w), w, lang, random(TWO_PI)))


def draw():
    background(pal[0])
    no_stroke()
    for i, (arm, w, lang, phase) in enumerate(tentakel):
        if mouse_is_pressed:
            x, y = mouse_x, mouse_y
        else:                              # jede Spitze zieht ihre eigene Schleife
            u = radians(w + 45 * sin(TWO_PI * t + phase))
            r = 70 + lang * (0.62 + 0.25 * cos(TWO_PI * t * 2 + phase))
            x, y = width / 2 + cos(u) * r, height / 2 + sin(u) * r
        arm.reach(x, y, speed=0.25)
        fill(color_ramp(pal[1:], i / max(1, arme - 1), "oklab"))
        polygon(arm.outline(dicke, 3))
        fill(pal[0])
        for k in range(2, glieder - 2, 2): # Saugnäpfe
            px, py = arm.points[k]
            circle(px, py, dicke * 0.3 * (1 - k / glieder))
    fill(kontrast)
    circle(width / 2, height / 2, 190)
    fill(pal[0])
    circle(width / 2 - 32, height / 2 - 8, 34)
    circle(width / 2 + 32, height / 2 - 8, 34)
