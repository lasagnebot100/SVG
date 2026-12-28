"""Material: Tuschelinien und verborgene Formen"""
# Nur gerade Striche. Die Formen sind nirgends gezeichnet, sie entstehen dort, wo Linien enden, abbiegen
# und sich die Tinte sammelt. Jeder Strich besteht aus vielen kleinen Tupfen in mehreren Durchgängen.
# Angeregt von der Serie „Implied circles“ von adventurecapitalist (r/generative).
size(800, 800)

motiv = param("Motiv", "mond", options=[("mond", "Mond"), ("huegel", "Hügel"), ("ringe", "Ringe")])
linien = param("Linien", 90, 30, 140)
durchgaenge = param("Durchgänge", 3, 1, 8)
trocken = param("Trockenheit", 0.4, 0.0, 1.5)
sammeln = param("Tinte sammelt sich", 0.9, 0.0, 2.0)
farben = {"sepia": ("#d9c48f", "#2f1c12"), "rot": ("#b8433a", "#f6e3c3"), "nacht": ("#1c2745", "#efe6cf"),
          "weiss": ("#f1ece1", "#1b1b1f")}
papier, tinte = farben[param("Farbe", "sepia", options=[("sepia", "Sepia"), ("rot", "Rot"), ("nacht", "Nachtblau"),
                                                        ("weiss", "Weiß")])]
blatt = InkPaper(width, height, dry=trocken, pool=sammeln)
rand, breite = 50, 700
abstand = breite / linien
mx, my, r = width / 2, height / 2, 235


def strich(*punkte):
    blatt.line(punkte, abstand * 0.32, durchgaenge)


if motiv == "mond":
    band = 0.24 * r                        # leerer Streifen in der Mitte
    for i in range(linien + 1):            # senkrechte Striche machen dem Kreis Platz
        x = rand + i * abstand
        d = r * r - (x - mx) ** 2
        if d <= 0:
            strich((x, rand), (x, height - rand))
        else:
            strich((x, rand), (x, my - max(sqrt(d), band)))
            strich((x, my + max(sqrt(d), band)), (x, height - rand))
    n = linien // 4
    for i in range(n):                     # waagrechte Striche, zum Pol hin immer enger
        y = lerp(band, r * 0.995, 1 - (1 - i / n) ** 1.8)
        x = sqrt(r * r - y * y)
        strich((mx - x, my - y), (mx + x, my - y))
        strich((mx - x, my + y), (mx + x, my + y))
elif motiv == "huegel":
    for i in range(linien + 1):
        x = rand + i * abstand
        kuppe = height * 0.62 - 380 * exp(-((x - mx) / 190) ** 2)
        strich((x, kuppe), (x, height - rand))
        if kuppe > rand + 40:              # über dem Hügel biegen die Striche ab
            strich((x, rand), (x, kuppe - 26), (x + (14 if x < mx else -14), kuppe - 26))
    for i in range(linien // 2):
        y = height * 0.62 - i * 380 / (linien // 2)
        halb = 190 * sqrt(max(0, -log(max(1e-6, (height * 0.62 - y) / 380)))) if i else 330
        strich((mx - min(halb, 330), y), (mx + min(halb, 330), y))
else:
    radien = [320, 235, 150, 65]
    for i in range(linien + 1):            # abwechselnd senkrecht und waagrecht schraffierte Ringe
        a = -breite / 2 + i * abstand
        for k, aussen in enumerate(radien):
            innen = radien[k + 1] if k + 1 < len(radien) else 0
            if abs(a) >= aussen:
                continue
            q = sqrt(aussen ** 2 - a * a)
            p = sqrt(innen ** 2 - a * a) if abs(a) < innen else 0
            for vz in (-1, 1):
                if k % 2:
                    strich((mx + vz * p, my + a), (mx + vz * q, my + a))
                else:
                    strich((mx + a, my + vz * p), (mx + a, my + vz * q))
image(blatt.image(papier, tinte), 0, 0, width, height)
