"""Simulation: SmoothLife – das Game of Life ohne Kästchen"""
# Jede Stelle zählt, wie voll ihre runde Umgebung ist, und wird danach langsam lebendig oder leer.
# Je nach Regel entstehen wandernde Ringe, Waben oder Labyrinthe. Mausklick setzt neues Leben.
size(800, 800)
animation(frames=300, fps=30)

art = param("Regel", "gleiter", options=[("gleiter", "Gleiter"), ("waben", "Waben"), ("labyrinth", "Labyrinth")])
radius = param("Größe", 12, 6, 24)
tempo = param("Schritte je Bild", 1, 1, 6)
pal = palette(param("Palette", "nacht", options=palettes()))
feld = SmoothLife(300, 300, art, radius, 0.4)
feld.step(40 if art == "gleiter" else 240)
spur = feld.field()                        # zeigt, wo eben noch Leben war


def draw():
    global spur
    if mouse_is_pressed:
        feld.paint(mouse_x / width * 300, mouse_y / height * 300)
    feld.step(tempo)
    jetzt = feld.field()
    spur = (spur * 0.93).clip(jetzt * 0.75, 1)
    image(colorize(0.62 * spur + 0.45 * jetzt, pal), 0, 0, width, height)
