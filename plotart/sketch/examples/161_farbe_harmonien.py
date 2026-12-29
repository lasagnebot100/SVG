"""Farbe: Harmonien aus einem Ton"""
# Aus einer einzigen Farbe entstehen passende Farbfamilien: Nachbarn, Gegenfarben, Dreiklang.
# Gedreht wird im Farbraum OKLCH, der Helligkeit so misst, wie wir sie sehen.
# Oben ein Gewebe aus zufälligen Spielarten, unten die Töne der Harmonie.
size(800, 1000)

grundton = param("Grundfarbe", "#d1495b")
art = param("Harmonie", "geteilt", options=[("analog", "Nachbarn"), ("komplementaer", "Gegenfarbe"), ("geteilt", "geteilte Gegenfarbe"),
                                            ("triade", "Dreiklang"), ("tetrade", "Vierklang"), ("quadrat", "Quadrat"),
                                            ("monochrom", "ein Ton")])
toene = param("Töne", 6, 2, 12)
streuung = param("Streuung", 9, 0, 40)
spalten = param("Spalten", 9, 4, 20)

farben = harmony(grundton, art, toene)
papier = lerp_color(farben[0], "#faf6ee", 0.93, "oklab")
background(papier)
no_stroke()
rand = 60
s = (width - 2 * rand) / spalten
reihen = int((height - 2 * rand - 130) / s)
for j in range(reihen):
    for i in range(spalten):
        # benachbarte Felder teilen sich gern einen Ton, dadurch bilden sich Inseln
        u = noise(i * 0.28, j * 0.28) * 1.6 - 0.3 + random(-0.12, 0.12)
        f = farben[int(constrain(u, 0, 0.999) * len(farben))]
        x, y = rand + i * s, rand + j * s
        blatt = vary_color(f, streuung, 0.15, 0.04)
        zweite = vary_color(random_choice(farben), streuung, 0.15, 0.04)
        fill(blatt)
        rect(x, y, s + 0.5, s + 0.5)
        fill(zweite)
        muster = random_int(0, 3)
        w = random_int(0, 3) * HALF_PI
        push()
        translate(x + s / 2, y + s / 2)
        rotate(w)
        if muster == 0:
            arc(-s / 2, -s / 2, 2 * s, 2 * s, 0, HALF_PI, PIE)
        elif muster == 1:
            circle(0, 0, s * 0.62)
        elif muster == 2:
            triangle(-s / 2, -s / 2, s / 2, -s / 2, -s / 2, s / 2)
        else:
            for k in range(4):
                rect(-s / 2, -s / 2 + k * s / 4, s, s / 8)
        pop()

leiste = sort_colors(farben, "weg")        # jede Farbe neben der ähnlichsten
b = (width - 2 * rand) / len(leiste)
for i, f in enumerate(leiste):
    fill(f)
    rect(rand + i * b, height - rand - 90, b + 0.5, 90)
