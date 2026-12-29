"""Automaten: Fallender Sand"""
# Zehn Stoffe, die rieseln, fließen, brennen und wachsen. Im Live-Modus mit der Maus streuen, den Stoff rechts wählen.
size(800, 800)
animation(frames=500, fps=30)

N = 200
welt = FallingSand(N, N)
stoff = param("Stoff", "sand", options=[("sand", "Sand"), ("wasser", "Wasser"), ("stein", "Stein"), ("holz", "Holz"),
                                        ("pflanze", "Pflanze"), ("feuer", "Feuer"), ("lava", "Lava"), ("oel", "Öl"), ("luft", "Radierer")])
pinsel = param("Pinsel", 6, 1, 25)
quellen = param("Quellen laufen", True)
welt.rect(0, N - 6, N, 6, "stein")
for x, y, b, m in ((16, 70, 60, "holz"), (96, 100, 70, "stein"), (30, 140, 56, "stein"), (120, 152, 60, "holz")):
    welt.rect(x, y, b, 4, m)
welt.rect(26, 128, 4, 16, "stein").rect(86, 128, 4, 16, "stein")
welt.paint(150, N - 8, 5, "pflanze").paint(60, N - 8, 4, "pflanze")


def draw():
    if quellen:
        welt.paint(46, 3, 3, "sand", 0.35)
        welt.paint(130, 3, 3, "wasser", 0.35)
        if frame_count % 220 == 120:
            welt.paint(24, 66, 4, "feuer")
        if frame_count % 260 == 200:
            welt.paint(178, 8, 6, "lava")
    if mouse_is_pressed:
        welt.paint(mouse_x / width * N, mouse_y / height * N, pinsel, stoff, 0.6 if stoff in ("sand", "wasser", "oel") else 1)
    welt.step(param("Tempo", 2, 1, 6))
    image(welt.image(), 0, 0, width, height, smooth=False)
