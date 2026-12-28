"""Material: Aquarell"""
# Jeder Farbfleck besteht aus vielen Polygonen, die sich nur leicht unterscheiden und fast
# durchsichtig sind. Wo sich viele Schichten überdecken, ist die Farbe satt; an den Rändern
# läuft sie aus. Die Schichten der Flecken werden abwechselnd gemalt, damit sie ineinander
# fließen, statt übereinander zu liegen.
size(800, 800)

pal = palette(param("Palette", "herbst", options=palettes()))
flecken = param("Flecken", 8, 1, 16)
schichten = param("Schichten", 30, 6, 80)
verlauf = param("Verlauf", 0.45, 0.0, 0.8)
deckkraft = param("Deckkraft", 0.035, 0.005, 0.15)
groesse = param("Größe", 150, 40, 260)
koernung = param("Papierkörnung", 0.035, 0.0, 0.3)

background("#f8f4ea")
bilder = []
for i in range(flecken):
    # Flecken auf einer lockeren Diagonale verteilen
    u = (i + 0.5) / flecken
    x = constrain(width * (0.22 + 0.56 * u) + random_gaussian(0, 70), 150, width - 150)
    y = constrain(height * (0.72 - 0.44 * u) + random_gaussian(0, 100), 150, height - 150)
    r = groesse * random(0.55, 1.25)
    farbe = color(pal[1 + i % (len(pal) - 1)]).alpha(deckkraft)
    bilder.append((farbe, watercolor((x, y, r), layers=schichten, spread=verlauf)))

no_stroke()
blend_mode(MULTIPLY)
for k in range(schichten):
    for farbe, lagen in bilder:
        fill(farbe)
        polygon(lagen[k])
blend_mode(NORMAL)
if koernung > 0:
    filter(GRAIN, koernung)
