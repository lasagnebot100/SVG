"""Sensor: Messschreiber"""
# Jeder Messwert zieht eine Spur, wie bei einem Seismografen. Die Skizze zeigt die ersten vier Werte des Boards;
# ohne Board schreibt sie erfundene Kurven. Das letzte Bild lässt sich als SVG oder Plot ausgeben.
size(900, 600)
animation(frames=300, fps=30)

spuren = param("Spuren", 4, 1, 4)
hub = param("Ausschlag", 0.8, 0.1, 1.5)
obergrenze = param("Größter Messwert", 1023, 1, 4095)
pal = palette(param("Palette", "bauhaus", options=palettes()))
verlauf = [[] for _ in range(4)]


def draw():
    background(pal[0])
    breite = width - 80
    streifen = (height - 80) / spuren
    for n in range(spuren):
        a = frame_count / 30
        erfunden = 0.5 + 0.5 * sin(a * (1.3 + n * 0.9)) * noise(a * 0.8, n * 10)
        verlauf[n].append(sensor(n, default=erfunden, low=0, high=obergrenze))
        werte = verlauf[n][-120:]
        mitte = 40 + streifen * (n + 0.5)
        stroke(pal[1 + n % (len(pal) - 1)])
        stroke_weight(1)
        line(40, mitte, width - 40, mitte)
        stroke_weight(3)
        no_fill()
        punkte = [(40 + i / 119 * breite, mitte - (w - 0.5) * streifen * hub) for i, w in enumerate(werte)]
        if len(punkte) > 1:
            polyline(punkte)
        no_stroke()
        fill(pal[1 + n % (len(pal) - 1)])
        circle(*punkte[-1], 12)
