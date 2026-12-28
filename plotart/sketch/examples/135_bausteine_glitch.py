"""Bausteine: Tropfende Formen"""
size(800, 800)
ringe = [circle_shape(width / 2, height / 2, 2 * lerp(330, 20, nr / max(1, 15 - 1)), 180) for nr in range(15)]
palette_farben = palette("risograph")
with capture("#1b1b3a") as eingefangen:
    no_stroke()
    for i, linie in enumerate(ringe):
        anteil = i / max(1, len(ringe) - 1)
        farbton = palette_farben[int(constrain(anteil, 0, 0.9999) * len(palette_farben))]
        fill(farbton)
        polygon(linie)
sortiert = pixel_sort(eingefangen, "brightness", "random", low=0.25, high=0.9, angle=90, length=max(2, int(170)))
regler = param("Farbversatz", 9.0, 0, 60)
versetzt = channel_shift(sortiert, regler, 0)

background("#1b1b3a")
image(versetzt, 0, 0, width, height)
filter("grain", 0.08)


# plotart-bausteine 1 75bb29f65831 (für die Baustein-Ansicht im Studio, bitte nicht ändern)
#: {"version":1,"title":"Bausteine:\u0020Tropfende\u0020Formen","nodes":[{"id":"n1","type":"ringe","x":-1668,"y":
#: -214,"values":{"anzahl":15,"innen":330,"aussen":20}},{"id":"n2","type":"nummer","x":-1946,"y":-65,"values":{}}
#: ,{"id":"n3","type":"palette","x":-1668,"y":28,"values":{"palette":"risograph","stufen":true}},{"id":"n4","type
#: ":"flaechen","x":-1390,"y":-107,"values":{"skalieren":1}},{"id":"n5","type":"ebene_als_bild","x":-1112,"y":-93
#: ,"values":{"grund":"#1b1b3a"}},{"id":"n6","type":"pixel_sortieren","x":-834,"y":-270,"values":{"abschnitte":"r
#: andom","laenge":170,"winkel":90}},{"id":"n7","type":"regler","x":-834,"y":28,"values":{"name":"Farbversatz","w
#: ert":9,"min":0,"max":60}},{"id":"n8","type":"farbversatz","x":-556,"y":-93,"values":{}},{"id":"n9","type":"bil
#: d_zeichnen","x":-278,"y":-200,"values":{}},{"id":"n10","type":"nachbearbeiten","x":-278,"y":42,"values":{"filt
#: er":"grain","staerke":0.08}},{"id":"n11","type":"bild","x":0,"y":-149,"values":{"hintergrund":"#1b1b3a"}}],"li
#: nks":[{"from":["n1","linien"],"to":["n4","linien"]},{"from":["n2","anteil"],"to":["n3","stelle"]},{"from":["n3
#: ","farbe"],"to":["n4","farbe"]},{"from":["n4","ebene"],"to":["n5","ebene"]},{"from":["n5","bild"],"to":["n6","
#: bild"]},{"from":["n6","bild"],"to":["n8","bild"]},{"from":["n7","wert"],"to":["n8","dx"]},{"from":["n8","bild"
#: ],"to":["n9","bild"]},{"from":["n9","ebene"],"to":["n11","ebene1"]},{"from":["n10","ebene"],"to":["n11","ebene
#: 2"]}]}
