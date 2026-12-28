"""Bausteine: Atmendes Punktfeld"""
size(800, 800)
animation(frames=150, fps=30)
raster = [(x + b / 2 + (zeile % 2 - 0.5) * b / 2, y + h / 2) for x, y, b, h, spalte, zeile in grid(26, 26, 60, 60, width - 2 * 60, height - 2 * 60)]
palette_farben = palette("nacht")
regler = param("Größte Punkte", 34.0, 4, 80)


def draw():
    background("#0f1024")
    no_stroke()
    for x, y in raster:
        rauschen = loop_noise(x / 210, y / 210, t, speed=0.6)
        umgerechnet = map_range(rauschen, 0.25, 0.75, 0, 1, clamp=True)
        farbton = color_ramp(palette_farben, constrain(umgerechnet, 0, 1), "oklab")
        fill(farbton)
        umgerechnet_2 = map_range(rauschen, 0.25, 0.72, 2, regler, clamp=True)
        circle(x, y, umgerechnet_2)


# plotart-bausteine 1 2310ce7f794e (für die Baustein-Ansicht im Studio, bitte nicht ändern)
#: {"version":1,"title":"Bausteine:\u0020Atmendes\u0020Punktfeld","nodes":[{"id":"n1","type":"raster","x":-556,"y
#: ":-335,"values":{"spalten":26,"zeilen":26,"rand":60,"versetzt":true}},{"id":"n2","type":"rauschen","x":-1112,"
#: y":-107,"values":{"groesse":210,"bewegung":0.6}},{"id":"n3","type":"regler","x":-834,"y":-256,"values":{"name"
#: :"Größte\u0020Punkte","wert":34,"min":4,"max":80}},{"id":"n4","type":"umrechnen","x":-556,"y":-121,"values":{"
#: a1":0.25,"a2":0.72,"b1":2}},{"id":"n5","type":"umrechnen","x":-834,"y":-14,"values":{"a1":0.25,"a2":0.75,"b1":
#: 0,"b2":1}},{"id":"n6","type":"palette","x":-556,"y":149,"values":{"palette":"nacht"}},{"id":"n7","type":"kreis
#: e","x":-278,"y":-121,"values":{}},{"id":"n8","type":"bild","x":0,"y":-135,"values":{"hintergrund":"#0f1024"}}]
#: ,"links":[{"from":["n1","punkte"],"to":["n7","punkte"]},{"from":["n2","wert"],"to":["n4","wert"]},{"from":["n2
#: ","wert"],"to":["n5","wert"]},{"from":["n3","wert"],"to":["n4","b2"]},{"from":["n4","wert"],"to":["n7","groess
#: e"]},{"from":["n5","wert"],"to":["n6","stelle"]},{"from":["n6","farbe"],"to":["n7","farbe"]},{"from":["n7","eb
#: ene"],"to":["n8","ebene1"]}]}
