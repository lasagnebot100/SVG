"""Muster: Säulen und Echo-Kurve"""
# „Säulen“: Balken mit runden Enden, zwischen denen eine Lücke als Welle durchläuft. „Echo“: eine wandernde
# Zufallskurve mit immer blasseren Kopien. Beides angeregt von „Pillars“ und „Curve“ in Maksim Vasilyevs
# p5-experiments. Reine Vektoren, nahtlose Schleife.
size(800, 800)
animation(frames=240, fps=30)

art = param("Art", "saeulen", options=[("saeulen", "Säulen"), ("echo", "Echo-Kurve")])
anzahl = param("Anzahl", 22, 3, 80)
streuung = param("Unregelmäßigkeit", 0.6, 0.0, 0.95)
ausschlag = param("Ausschlag", 0.55, 0.0, 1.0)
perioden = param("Wellen", 1.5, 0.0, 6.0)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))
teile = [1 + random(-streuung, streuung) for _ in range(anzahl)]
summe = sum(teile)


def saeulen():
    no_stroke()
    x = 0
    for i, teil in enumerate(teile):
        b = teil / summe * width
        mitte = height / 2 * (1 + ausschlag * sin(TWO_PI * (perioden * i / anzahl + t)))
        for oben, y0, y1 in ((True, 0, mitte - 10), (False, mitte + 10, height)):
            if y1 - y0 < 1:
                continue
            fill(color_ramp(pal[1:], (y1 - y0) / height, "oklab"))
            r = min((b - 5) / 2, (y1 - y0) / 2)
            if oben:                       # über den Rand hinaus, damit nur das innere Ende rund ist
                rect(x + 2.5, -2 * r, b - 5, y1 + 2 * r, r)
            else:
                rect(x + 2.5, y0, b - 5, height - y0 + 2 * r, r)
        x += b


def echo():
    no_fill()
    kopien = 14
    w = TWO_PI * t
    for k in range(kopien, -1, -1):
        for seite in ((-1, 1) if k else (1,)):
            stroke(color_ramp([pal[-2], pal[0]], (k / (kopien + 1)) ** 0.6, "oklab"))
            stroke_weight(5 if k == 0 else 1.6)
            punkte = [(width * (i - 1) / (anzahl - 1),
                       height / 2 + (noise(i * 0.9 + 50, 3 + cos(w), 3 + sin(w)) - 0.5) * height * 1.6 * ausschlag
                       + seite * k * k * 1.7) for i in range(anzahl + 2)]
            polyline(chaikin(punkte, 3, False))


def draw():
    background(pal[0])
    if art == "saeulen":
        saeulen()
    else:
        echo()
