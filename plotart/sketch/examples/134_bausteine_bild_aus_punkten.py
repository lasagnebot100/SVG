"""Bausteine: Bild aus Punkten"""
size(800, 800)
raster = [(x + b / 2 + (zeile % 2 - 0.5) * b / 2, y + h / 2) for x, y, b, h, spalte, zeile in grid(58, 58, 40, 40, width - 2 * 40, height - 2 * 40)]
palette_farben = palette("sonnenuntergang")
foto = load_image("beispiel:portrait").cover(width, height)
regler = param("Punktgröße", 17.0, 4, 30)

background("#fbf4e6")
no_stroke()
for x, y in raster:
    helligkeit = foto.brightness_at(x / width, y / height)
    farbton = color_ramp(palette_farben, constrain(helligkeit, 0, 1), "oklab")
    fill(farbton)
    dunkelheit = 1 - foto.brightness_at(x / width, y / height)
    umgerechnet = map_range(dunkelheit, 0.05, 0.85, 1.5, regler, clamp=True)
    circle(x, y, umgerechnet)


# plotart-bausteine 1 7859e2d08e40 (für die Baustein-Ansicht im Studio, bitte nicht ändern)
#: {"version":1,"title":"Bausteine:\u0020Bild\u0020aus\u0020Punkten","nodes":[{"id":"n1","type":"bild_laden","x":
#: -1112,"y":-79,"values":{}},{"id":"n2","type":"raster","x":-556,"y":-335,"values":{"spalten":58,"zeilen":58,"ra
#: nd":40,"versetzt":true}},{"id":"n3","type":"bild_abtasten","x":-834,"y":0,"values":{}},{"id":"n4","type":"regl
#: er","x":-834,"y":-242,"values":{"name":"Punktgröße","wert":17,"min":4,"max":30}},{"id":"n5","type":"umrechnen"
#: ,"x":-556,"y":-121,"values":{"a1":0.05,"a2":0.85,"b1":1.5}},{"id":"n6","type":"palette","x":-556,"y":149,"valu
#: es":{"palette":"sonnenuntergang"}},{"id":"n7","type":"kreise","x":-278,"y":-121,"values":{}},{"id":"n8","type"
#: :"bild","x":0,"y":-135,"values":{"hintergrund":"#fbf4e6"}}],"links":[{"from":["n1","bild"],"to":["n3","bild"]}
#: ,{"from":["n3","dunkel"],"to":["n5","wert"]},{"from":["n4","wert"],"to":["n5","b2"]},{"from":["n2","punkte"],"
#: to":["n7","punkte"]},{"from":["n5","wert"],"to":["n7","groesse"]},{"from":["n3","hell"],"to":["n6","stelle"]},
#: {"from":["n6","farbe"],"to":["n7","farbe"]},{"from":["n7","ebene"],"to":["n8","ebene1"]}]}
