"""Welt: Erfundene Planeten"""
# planet_image() rechnet eine Kugel aus räumlichem Rauschen, mit Wolken, Lufthülle und Ringen. Jeder Seed ist ein neues System.
size(1200, 700)
background("#04050b")
no_stroke()
for _ in range(700):
    fill(color(random_choice(["#ffffff", "#cfe0ff", "#ffe6c4"])).alpha(random(0.1, 0.9)))
    circle(random(width), random(height), 0.5 + 1.8 * random() ** 6)

arten = ["erde", "wueste", "eis", "lava", "gas", "fremd"]
art = param("Großer Planet", "erde", options=[("erde", "Mit Meeren"), ("wueste", "Wüste"), ("eis", "Eis"), ("lava", "Lava"),
                                              ("gas", "Gasriese"), ("fremd", "Fremd")])
licht = (param("Licht x", -0.7, -1.0, 1.0), -0.45, 0.55)
ringe = param("Ringe", False)
gross = 640 if not ringe else 1150
image(planet_image(gross, art, light=licht, clouds=param("Wolken", 0.5, 0.0, 1.0), rings=1.0 if ringe else 0.0,
                   turn=param("Drehung", 0.0, 0.0, 1.0)), 390 - gross / 2, 370 - gross / 2, gross, gross)
plaetze = [(1010, 190), (800, 560), (1080, 500), (780, 130), (660, 640)]
for k in range(param("Begleiter", 3, 0, 5)):
    s = random_int(100, 250)
    typ = random_choice([a for a in arten if a != art])
    mit = typ == "gas"
    p = s * (2.0 if mit else 1.0)
    x, y = plaetze[k][0] + random(-30, 30), plaetze[k][1] + random(-30, 30)
    image(planet_image(int(p * 1.5), typ, light=licht, rings=0.9 if mit else 0.0, tilt=random(-0.5, 0.5)), x - p / 2, y - p / 2, p, p)
