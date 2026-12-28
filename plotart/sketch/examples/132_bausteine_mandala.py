"""Bausteine: Mandala"""
size(800, 800)
regler = param("Kopien", 18, 2, 48)
ringe = [circle_shape(400, 225, 2 * lerp(16, 165, nr / max(1, 12 - 1)), 180) for nr in range(12)]
palette_farben = palette("sonnenuntergang")

background("#f7f1e3")
with push():
    blend_mode(MULTIPLY)
    kopien = int(regler)
    for kopie in range(kopien):
        with push():
            translate(width / 2, height / 2)
            rotate(radians(0 + 360 * kopie / kopien))
            translate(-(width / 2), -(height / 2))
            no_fill()
            stroke_weight(2)
            for i, linie in enumerate(ringe):
                anteil = i / max(1, len(ringe) - 1)
                farbton = color_ramp(palette_farben, constrain(anteil, 0, 1), "oklab")
                stroke(farbton)
                polygon(linie)


# plotart-bausteine 1 f718cf158eb8 (für die Baustein-Ansicht im Studio, bitte nicht ändern)
#: {"version":1,"title":"Bausteine:\u0020Mandala","nodes":[{"id":"n1","type":"ringe","x":-1112,"y":-214,"values":
#: {"anzahl":12,"innen":16,"aussen":165,"cx":400,"cy":225}},{"id":"n2","type":"nummer","x":-1390,"y":-65,"values"
#: :{}},{"id":"n3","type":"palette","x":-1112,"y":28,"values":{"palette":"sonnenuntergang"}},{"id":"n4","type":"l
#: inien_zeichnen","x":-834,"y":-242,"values":{"staerke":2,"zu":true}},{"id":"n5","type":"regler","x":-834,"y":0,
#: "values":{"name":"Kopien","wert":18,"min":2,"max":48,"ganz":true}},{"id":"n6","type":"drehkopien","x":-556,"y"
#: :-163,"values":{}},{"id":"n7","type":"mischmodus","x":-278,"y":-79,"values":{"modus":"MULTIPLY"}},{"id":"n8","
#: type":"bild","x":0,"y":-135,"values":{"hintergrund":"#f7f1e3"}}],"links":[{"from":["n1","linien"],"to":["n4","
#: linien"]},{"from":["n2","anteil"],"to":["n3","stelle"]},{"from":["n3","farbe"],"to":["n4","farbe"]},{"from":["
#: n4","ebene"],"to":["n6","ebene"]},{"from":["n5","wert"],"to":["n6","anzahl"]},{"from":["n6","ebene"],"to":["n7
#: ","ebene"]},{"from":["n7","ebene"],"to":["n8","ebene1"]}]}
