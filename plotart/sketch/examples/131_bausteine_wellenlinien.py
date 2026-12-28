"""Bausteine: Gebirge aus Linien"""
size(800, 800)
schritte = max(1, int((width - 2 * 90) / 5))
linien = [[(lerp(90, width - 90, k / schritte), lerp(90, height - 90, (nr + 0.5) / 56)) for k in range(schritte + 1)] for nr in range(56)]
verformt = []
regler = param("Höhe", 150.0, 0, 320)
for linie in linien:
    neu = []
    for x, y in linie:
        rauschen = noise(x / 70, y / 70)
        abstand = dist(x, y, width / 2, height / 2)
        umgerechnet = map_range(abstand, 60, 280, 1, 0, clamp=True)
        formel = -rauschen ** 2 * umgerechnet * regler
        neu.append((x + 0, y + formel))
    verformt.append(neu)

background("#111111")
no_fill()
stroke("#f0ede4")
stroke_weight(1.6)
for linie in verformt:
    polyline(linie)


# plotart-bausteine 1 a34377f0a1d2 (für die Baustein-Ansicht im Studio, bitte nicht ändern)
#: {"version":1,"title":"Bausteine:\u0020Gebirge\u0020aus\u0020Linien","nodes":[{"id":"n1","type":"parallelen","x
#: ":-834,"y":-228,"values":{"anzahl":56,"rand":90,"schritt":5}},{"id":"n2","type":"rauschen","x":-1112,"y":-363,
#: "values":{"groesse":70}},{"id":"n3","type":"abstand","x":-1390,"y":-107,"values":{"y":null}},{"id":"n4","type"
#: :"umrechnen","x":-1112,"y":-149,"values":{"a1":60,"a2":280,"b1":1,"b2":0}},{"id":"n5","type":"regler","x":-111
#: 2,"y":121,"values":{"name":"Höhe","wert":150,"min":0,"max":320}},{"id":"n6","type":"formel","x":-834,"y":-14,"
#: values":{"text":"-(a\u0020^\u00202)\u0020*\u0020b\u0020*\u0020c"}},{"id":"n7","type":"verformen","x":-556,"y":
#: -93,"values":{}},{"id":"n8","type":"linien_zeichnen","x":-278,"y":-121,"values":{"farbe":"#f0ede4","staerke":1
#: .6}},{"id":"n9","type":"bild","x":0,"y":-135,"values":{"hintergrund":"#111111"}}],"links":[{"from":["n1","lini
#: en"],"to":["n7","linien"]},{"from":["n2","wert"],"to":["n6","a"]},{"from":["n3","wert"],"to":["n4","wert"]},{"
#: from":["n4","wert"],"to":["n6","b"]},{"from":["n5","wert"],"to":["n6","c"]},{"from":["n6","wert"],"to":["n7","
#: dy"]},{"from":["n7","linien"],"to":["n8","linien"]},{"from":["n8","ebene"],"to":["n9","ebene1"]}]}
