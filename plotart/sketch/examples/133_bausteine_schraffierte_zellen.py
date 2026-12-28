"""Bausteine: Schraffierte Zellen"""
size(800, 800)
streuung = poisson_disc(width - 2 * 0, height - 2 * 0, 62, x0=0, y0=0)
zellen = [zelle for zelle in voronoi_cells(streuung, 0, 0, width, height) if len(zelle) > 2]
schraffur = []
for i, linie in enumerate(zellen):
    x, y = centroid(linie)
    rauschen = noise(x / 320, y / 320)
    umgerechnet = map_range(rauschen, 0.3, 0.7, 3, 14, clamp=True)
    zufall = random_at(i, 3, 0, 180)
    schraffur.extend([a, b] for a, b in hatch_polygon(linie, max(0.5, umgerechnet), radians(zufall)))

background("#f4f1ea")
no_fill()
stroke("#1f5fbf")
stroke_weight(1.3)
for linie in schraffur:
    polyline(linie)
no_fill()
stroke("#1d1d1f")
stroke_weight(2.5)
for linie in zellen:
    polygon(linie)


# plotart-bausteine 1 06f11b73fe69 (für die Baustein-Ansicht im Studio, bitte nicht ändern)
#: {"version":1,"title":"Bausteine:\u0020Schraffierte\u0020Zellen","nodes":[{"id":"n1","type":"streuung","x":-111
#: 2,"y":28,"values":{"abstand":62,"rand":0}},{"id":"n2","type":"voronoi","x":-834,"y":-9,"values":{}},{"id":"n3"
#: ,"type":"zufall","x":-834,"y":121,"values":{"von":0,"bis":180}},{"id":"n4","type":"rauschen","x":-1112,"y":-18
#: 6,"values":{"groesse":320}},{"id":"n5","type":"umrechnen","x":-834,"y":-279,"values":{"a1":0.3,"a2":0.7,"b1":3
#: ,"b2":14}},{"id":"n6","type":"schraffur","x":-556,"y":-93,"values":{}},{"id":"n7","type":"linien_zeichnen","x"
#: :-278,"y":0,"values":{"farbe":"#1d1d1f","staerke":2.5,"zu":true}},{"id":"n8","type":"linien_zeichnen","x":-278
#: ,"y":-242,"values":{"farbe":"#1f5fbf","staerke":1.3}},{"id":"n9","type":"bild","x":0,"y":-149,"values":{"hinte
#: rgrund":"#f4f1ea"}}],"links":[{"from":["n1","punkte"],"to":["n2","punkte"]},{"from":["n2","linien"],"to":["n6"
#: ,"linien"]},{"from":["n2","linien"],"to":["n7","linien"]},{"from":["n3","wert"],"to":["n6","winkel"]},{"from":
#: ["n4","wert"],"to":["n5","wert"]},{"from":["n5","wert"],"to":["n6","abstand"]},{"from":["n6","linien"],"to":["
#: n8","linien"]},{"from":["n8","ebene"],"to":["n9","ebene1"]},{"from":["n7","ebene"],"to":["n9","ebene2"]}]}
