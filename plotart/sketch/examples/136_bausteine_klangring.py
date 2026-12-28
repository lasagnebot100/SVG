"""Bausteine: Klangring"""
size(800, 800)
animation(frames=150, fps=30)
ton = load_audio("beispiel:beat.wav")
palette_farben = palette("neon")
kreispunkte_2 = [((width / 2) + 0 * cos(radians(0 + 360 * k / 1)), (height / 2) + 0 * sin(radians(0 + 360 * k / 1))) for k in range(1)]


def draw():
    background("#0d0d18")
    baesse = ton.bass()
    umgerechnet = map_range(baesse, 0, 1, 150, 190, clamp=True)
    kreispunkte = [((width / 2) + umgerechnet * cos(radians(0 + 360 * k / 96)), (height / 2) + umgerechnet * sin(radians(0 + 360 * k / 96))) for k in range(96)]
    no_fill()
    stroke_weight(5)
    spektrum = ton.spectrum(48)
    for i, (x, y) in enumerate(kreispunkte):
        anteil = i / max(1, len(kreispunkte) - 1)
        farbton = color_ramp(palette_farben, constrain(anteil, 0, 1), "oklab")
        stroke(farbton)
        winkel_zu = degrees(atan2((height / 2) - y, (width / 2) - x))
        richtung = radians(winkel_zu)
        band = spektrum[int(constrain(anteil, 0, 0.9999) * 48)]
        umgerechnet_2 = map_range(band, 0, 1, 8, 260, clamp=True)
        dx = cos(richtung) * umgerechnet_2 / 2
        dy = sin(richtung) * umgerechnet_2 / 2
        line(x - dx, y - dy, x + dx, y + dy)
    no_stroke()
    fill("#ff3d8b")
    schlag = exp(-6 * ton.since_beat())
    umgerechnet_3 = map_range(schlag, 0, 1, 60, 190, clamp=True)
    for x, y in kreispunkte_2:
        circle(x, y, umgerechnet_3)


# plotart-bausteine 1 625f30a969f2 (für die Baustein-Ansicht im Studio, bitte nicht ändern)
#: {"version":1,"title":"Bausteine:\u0020Klangring","nodes":[{"id":"n1","type":"ton_laden","x":-1112,"y":-70,"val
#: ues":{}},{"id":"n2","type":"nummer","x":-1112,"y":-200,"values":{}},{"id":"n3","type":"frequenzband","x":-834,
#: "y":42,"values":{"baender":48}},{"id":"n4","type":"umrechnen","x":-556,"y":-470,"values":{"b1":8,"b2":260}},{"
#: id":"n5","type":"umrechnen","x":-834,"y":-228,"values":{"b1":150,"b2":190}},{"id":"n6","type":"kreispunkte","x
#: ":-556,"y":-712,"values":{"anzahl":96}},{"id":"n7","type":"winkel_zu","x":-556,"y":-200,"values":{}},{"id":"n8
#: ","type":"palette","x":-556,"y":14,"values":{"palette":"neon"}},{"id":"n9","type":"striche","x":-278,"y":-242,
#: "values":{"staerke":5}},{"id":"n10","type":"kreispunkte","x":-556,"y":200,"values":{"anzahl":1,"radius":0}},{"
#: id":"n11","type":"umrechnen","x":-556,"y":442,"values":{"b1":60,"b2":190}},{"id":"n12","type":"kreise","x":-27
#: 8,"y":0,"values":{"farbe":"#ff3d8b"}},{"id":"n13","type":"bild","x":0,"y":-149,"values":{"hintergrund":"#0d0d1
#: 8"}}],"links":[{"from":["n1","ton"],"to":["n3","ton"]},{"from":["n2","anteil"],"to":["n3","stelle"]},{"from":[
#: "n3","wert"],"to":["n4","wert"]},{"from":["n1","bass"],"to":["n5","wert"]},{"from":["n5","wert"],"to":["n6","r
#: adius"]},{"from":["n6","punkte"],"to":["n9","punkte"]},{"from":["n4","wert"],"to":["n9","laenge"]},{"from":["n
#: 7","wert"],"to":["n9","winkel"]},{"from":["n2","anteil"],"to":["n8","stelle"]},{"from":["n8","farbe"],"to":["n
#: 9","farbe"]},{"from":["n10","punkte"],"to":["n12","punkte"]},{"from":["n1","schlag"],"to":["n11","wert"]},{"fr
#: om":["n11","wert"],"to":["n12","groesse"]},{"from":["n9","ebene"],"to":["n13","ebene1"]},{"from":["n12","ebene
#: "],"to":["n13","ebene2"]}]}
