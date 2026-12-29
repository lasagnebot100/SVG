"""Verbinden: Musik steuert Bild, für Ableton Live und Max
Jede Spur in Ableton Live ist ein Ring: Ihr Pegel wölbt ihn nach außen, der Schlag schickt eine Welle durch alle. Umgekehrt spielt das Bild mit: Jeder volle Umlauf des Zeigers schickt eine Note an Max. Ohne Verbindung spielt ein eingebauter Rhythmus.
"""
# Zahnrad > „Verbindungen“ > „Ableton Live und Max“ öffnen. Ein Makro mit dem Namen „plotart Ringe“ bewegt in Live diesen Regler.
size(900, 900)
animation(frames=480, fps=30)

ringe = param("Ringe", 8, 2, 16)
wucht = param("Wucht", 110, 20, 220)
zacken = param("Zacken", 5, 2, 12)
pal = palette(param("Palette", "neon", options=palettes()))
pegel, welle, letzter = [0.0] * 16, 9.0, None


def ersatz(i):
    """Der eingebaute Rhythmus: Bass auf jeden Schlag, die anderen Spuren dazwischen."""
    schlag = frame_count / fps * 2
    k = (schlag * (1 if i % 3 == 0 else 2 if i % 3 == 1 else 0.5) + i * 0.13) % 1
    return exp(-4 * k) * (0.9 - 0.04 * i)


def draw():
    global welle, letzter
    background(pal[0])
    schlag = int(osc("/ableton/schlag", frame_count * 2 // fps))
    if schlag != letzter:
        letzter, welle = schlag, 0.0
        if schlag % 4 == 0:
            osc_send("/max/note", 48 + schlag // 4 % 5 * 3)
    welle += 0.35
    translate(width / 2, height / 2)
    no_fill()
    for i in reversed(range(ringe)):
        ziel = osc(f"/ableton/spur/{i + 1}/pegel", osc("/max/pegel", ersatz(i)))
        pegel[i] = max(ziel, lerp(pegel[i], ziel, 0.18))              # schnell hinauf, langsam hinunter
        grund = 60 + 300 * (i + 1) / ringe
        blitz = max(0.0, 1 - abs(welle - i))
        stroke(color_ramp(pal[1:], i / max(1, ringe - 1), "oklab"))
        for lage in range(5):
            stroke_weight(1.2 + 5 * pegel[i] * (1 - lage / 5) + 3 * blitz)
            punkte = []
            for j in range(180):
                a = TAU * j / 180
                zug = sin(a * zacken + i * 0.7 + frame_count * 0.02 * (1 if i % 2 else -1))
                r = grund - lage * 7 + pegel[i] * wucht * 0.5 * max(0, zug) ** 2 + blitz * 10
                punkte.append((cos(a) * r, sin(a) * r))
            polygon(punkte)
