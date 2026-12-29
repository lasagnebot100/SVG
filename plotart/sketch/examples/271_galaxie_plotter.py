"""Galaxie: Sternkarte für den Plotter"""
# Dieselbe Galaxie als Punkte: ein Stift für den Kern, einer für die Scheibe, einer für die jungen Sterne.
# Der Staub zwischen den Armen lässt das Papier frei. Helle Sterne werden kleine Kreise und Strahlen.
size(210, 210, "mm")

papier = param("Papier", "nacht", options=[("nacht", "Schwarz, helle Stifte"), ("tag", "Weiß, dunkle Stifte")])
anzahl = param("Punkte", 9000, 1000, 30000)
galaxie = create_galaxy(400_000, arms=param("Arme", 3, 1, 7), twist=param("Windung", 3.0, 0.0, 7.0), dust=0.9,
                        strength=0.92, bar=param("Balken", 0.0, 0.0, 1.0))
galaxie.camera(param("Abstand", 1.65, 0.3, 4.0), param("Neigung", 0.75, 0.0, 1.57), param("Drehung", 0.5, 0.0, TAU))
stifte = ["#f2b56b", "#f4efe2", "#7fb2ff"] if papier == "nacht" else ["#c2571a", "#22252e", "#1f55b5"]
background("#0c0d12" if papier == "nacht" else "#fbf9f3")
no_fill()
stroke_weight(0.3)
for x, y, hell, art in galaxie.stars(anzahl, width, height, contrast=param("Kontrast", 0.8, 0.2, 2.0)):
    if not (8 < x < width - 8 and 8 < y < height - 8):
        continue
    stroke(stifte[art])
    if hell > 0.62:                                   # die hellsten: Strahlen
        r = 1.6 * hell
        line(x - r, y, x + r, y)
        line(x, y - r, x, y + r)
    elif hell > 0.4:
        circle(x, y, 1.1 * hell)
    else:
        line(x, y, x + 0.12, y)
stroke(stifte[1])
rect(6, 6, width - 12, height - 12)
