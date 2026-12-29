"""Stift: Schleifenbänder"""
# Zwei breite Bänder aus parallelen Linien schlängeln sich über das Blatt und liegen übereinander.
# Wo sie sich kreuzen, entsteht ein feines Gitter. line_band() dreht die Linien in jeder Kehre um einen Punkt.
# Für zwei Stifte: Der Plotter wartet auf den Wechsel.
size("A5")
linien = param("Linien je Band", 16, 5, 30)
spalten = param("Felder quer", 4, 2, 8, step=2)
drehung = param("Drehung des oberen Bands (Grad)", 45, 0, 90)
unten = param("Stift unten", "#8fb3b5")
oben = param("Stift oben", "#8a2f8f")

background("#faf7f1")
no_fill()
stroke_weight(0.3)
blend_mode(MULTIPLY)


def band(sp, ze, feld):
    """Geschlossenes Band durch alle Felder, um die Mitte zentriert."""
    weg = [((x - (sp - 1) / 2) * feld, (y - (ze - 1) / 2) * feld) for x, y in loop_path(sp, ze)]
    # Das Band ist um einen Linienabstand schmäler als ein Feld, so liegen auch Nachbarn im gleichen Abstand.
    return line_band(weg, feld * (1 - 1 / linien), linien, closed=True)


translate(width / 2, height / 2)
stroke(unten)
for linie in band(spalten, spalten + 2, min(124 / spalten, 186 / (spalten + 2))):
    polyline(linie)
stroke(oben)
rotate(radians(drehung))
for linie in band(*random_choice([(4, 4), (4, 4), (2, 4), (4, 2)]), 24):
    polyline(linie)
