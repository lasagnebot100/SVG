"""Wachstum: Flechten nach Murray Eden"""
# Eine Kolonie wächst immer an einer zufälligen Stelle ihres Randes. Jede neue Zelle erbt den Farbton ihres
# Nachbarn, mit einer winzigen Abweichung. Daraus entstehen Farbfamilien, die um den Platz kämpfen.
size(800, 800)
animation(frames=240, fps=30)

keime = param("Keime", 5, 1, 30)
wandel = param("Farbwandel", 0.025, 0.0, 0.12)
rund = param("Rund", 0.4, 0.0, 1.0)
rillen = param("Jahresringe", True)
pal = palette(param("Palette", "herbst", options=palettes()))
n = 220
# die Stelle, wo Flechten gar nicht haften: ein paar glatte Kiesel
kiesel = [(random(n), random(n), random(8, 24)) for _ in range(6)]
kolonie = EdenGrowth(n, n, keime, wandel, rund,
                     mask=lambda x, y: all((x - a) ** 2 + (y - b) ** 2 > r * r for a, b, r in kiesel))
je_bild = n * n // 300
kolonie.step(n * n // 4)                   # das erste Viertel ist schon gewachsen


def draw():
    kolonie.step(je_bild)
    farbe, alter = kolonie.traits(-1), kolonie.ages()
    stufen = [color_ramp(pal[1:], i / 63, "oklab") for i in range(64)]
    zeilen = []
    for y in range(n):
        zeile = []
        for x in range(n):
            f = farbe[y][x]
            if f < 0:
                zeile.append(color(pal[0]).rgba[:3])
                continue
            c = stufen[int(f * 63)].rgba
            licht = 0.8 + 0.2 * sin(alter[y][x] * kolonie.count / 260) if rillen else 1
            zeile.append((c[0] * licht, c[1] * licht, c[2] * licht))
        zeilen.append(zeile)
    image([[tuple(v / 255 for v in p) for p in z] for z in zeilen], 0, 0, width, height)
    no_stroke()
    s = width / n
    for a, b, r in kiesel:
        fill(lerp_color(pal[0], "#8a8a86", 0.35))
        circle(a * s + s / 2, b * s + s / 2, (r - 1.5) * 2 * s)
