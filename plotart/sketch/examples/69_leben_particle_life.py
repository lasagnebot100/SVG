"""Leben: Particle Life"""
# Jede Farbe mag manche Farben und meidet andere, zufällig ausgewürfelt. Mehr Regeln gibt es nicht,
# trotzdem entstehen Zellen, Ketten und Jäger. 🎲 würfelt ein neues Regelwerk.
# 🎮 Interaktiv: gedrückte Maus = Teilchen wegschieben. Idee: Jeffrey Ventrella (Clusters)
size(800, 800)
animation(frames=360, fps=30)

arten = param("Arten", 5, 2, 8)
teilchen = param("Teilchen", 2000, 200, 3000)
reichweite = param("Reichweite", 70, 30, 120)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))

leben = ParticleLife(teilchen, width, height, kinds=arten, radius=reichweite)
leben.step(150)                            # Vorlauf, damit schon das erste Bild Formen zeigt
farben = [color_ramp(pal[1:], i / max(1, arten - 1), "oklab") for i in range(arten)]


def draw():
    leben.force = param("Kraft", 1.0, 0.1, 3.0)
    leben.friction = param("Reibung", 0.3, 0.05, 0.9)
    if mouse_is_pressed:
        dx, dy = leben.x - mouse_x, leben.y - mouse_y
        nah = dx ** 2 + dy ** 2 < 90 ** 2
        leben.x[nah] += dx[nah] * 0.1
        leben.y[nah] += dy[nah] * 0.1
    leben.step(param("Schritte je Bild", 1, 1, 6))
    background(pal[0])
    no_stroke()
    for x, y, art in leben:
        fill(farben[art])
        circle(x, y, 5)
