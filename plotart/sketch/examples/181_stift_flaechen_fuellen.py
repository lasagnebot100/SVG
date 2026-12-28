"""Stift: Flächen füllen"""
# fill_lines() füllt eine Form mit Strichen: Schraffur, Kreuzschraffur, Spirale oder Punkte.
# Zwei Stifte, jede Zelle bekommt eine eigene Art und Dichte. Löcher in den Formen bleiben frei.
size("A4")
papier = "#f7f3e9"
stifte = [color("#20304f"), color("#c8452f")]
spalten = param("Spalten", 4, 2, 7)
dichte = param("Abstand (mm)", 1.0, 0.5, 2.5)
rand = param("Umriss zeichnen", True)

background(papier)
no_fill()
stroke_weight(0.4)
feld = 178 / spalten
zeilen = int(265 // feld)
oben = (height - zeilen * feld) / 2


def ring(x, y, d, n):
    """Regelmäßiges n-Eck als Punktliste."""
    w = random(TWO_PI)
    return [(x + cos(w + TWO_PI * i / n) * d / 2, y + sin(w + TWO_PI * i / n) * d / 2) for i in range(n)]


for z in range(zeilen):
    for s in range(spalten):
        x, y = 16 + (s + 0.5) * feld, oben + (z + 0.5) * feld
        gross = feld * 0.88
        formen = [[circle_shape(x, y, gross)],
                  [rect_shape(x - gross / 2, y - gross / 2, gross, gross)],
                  [ring(x, y, gross * 1.08, 6)],
                  [ring(x, y, gross * 1.04, 3)]]
        form = random_choice(formen)
        if random() < 0.45:                        # Loch in der Mitte
            form.append(circle_shape(x, y, gross * random(0.25, 0.45)))
        art = random_choice(["schraffur", "schraffur", "kreuz", "spirale", "punkte"])
        stroke(stifte[1] if random() < 0.28 else stifte[0])
        abstand = dichte * random_choice([0.8, 1.2, 1.8]) * (1.5 if art == "kreuz" else 1)
        fill_lines(form, art, abstand, random_int(0, 4) * PI / 4, inset=0.4)
        if rand:
            for r in form:
                polyline(r + r[:1])
