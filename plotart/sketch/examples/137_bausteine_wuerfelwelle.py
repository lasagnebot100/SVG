"""Bausteine: Würfelwelle in 3D"""
size(800, 800)
animation(frames=150, fps=30)
raster = [(x + b / 2, y + h / 2) for x, y, b, h, spalte, zeile in grid(18, 18, 130, 130, width - 2 * 130, height - 2 * 130)]
palette_farben = palette("ozean")


def draw():
    background("#0b1d2e")
    with scene3d():
        ambient_light("#585868")
        directional_light("#cfcfcf", 0.5, 0.7, -0.8)
        translate(width / 2, height / 2)
        rotate_x(-radians(36))
        rotate_y(radians(40))
        scale(0.8)
        for i, (x, y) in enumerate(raster):
            with push():
                translate(x - width / 2, 90, y - height / 2)
                no_stroke()
                rauschen = loop_noise(x / 190, y / 190, t, speed=0.6)
                umgerechnet = map_range(rauschen, 0.25, 0.75, 0, 1, clamp=True)
                farbton = color_ramp(palette_farben, constrain(umgerechnet, 0, 1), "oklab")
                fill(farbton)
                umgerechnet_2 = map_range(rauschen, 0.25, 0.75, 10, 230, clamp=True)
                with push():
                    translate(0, -umgerechnet_2 / 2, 0)
                    box(26, umgerechnet_2, 26)


# plotart-bausteine 1 21279755601f (für die Baustein-Ansicht im Studio, bitte nicht ändern)
#: {"version":1,"title":"Bausteine:\u0020Würfelwelle\u0020in\u00203D","nodes":[{"id":"n1","type":"raster","x":-83
#: 4,"y":28,"values":{"spalten":18,"zeilen":18,"rand":130}},{"id":"n2","type":"rauschen","x":-1668,"y":-107,"valu
#: es":{"groesse":190,"bewegung":0.6}},{"id":"n3","type":"umrechnen","x":-1112,"y":-228,"values":{"a1":0.25,"a2":
#: 0.75,"b1":10,"b2":230}},{"id":"n4","type":"umrechnen","x":-1390,"y":-135,"values":{"a1":0.25,"a2":0.75,"b1":0,
#: "b2":1}},{"id":"n5","type":"palette","x":-1112,"y":42,"values":{"palette":"ozean"}},{"id":"n6","type":"quader"
#: ,"x":-834,"y":-242,"values":{"breite":26,"tiefe":26,"stehend":true}},{"id":"n7","type":"koerper_an_punkten","x
#: ":-556,"y":-107,"values":{"hoehe":-90}},{"id":"n8","type":"szene","x":-278,"y":-177,"values":{"neigung":36,"dr
#: ehung":40,"groesse":0.8}},{"id":"n9","type":"bild","x":0,"y":-135,"values":{"hintergrund":"#0b1d2e"}}],"links"
#: :[{"from":["n1","punkte"],"to":["n7","punkte"]},{"from":["n2","wert"],"to":["n3","wert"]},{"from":["n2","wert"
#: ],"to":["n4","wert"]},{"from":["n3","wert"],"to":["n6","hoehe"]},{"from":["n4","wert"],"to":["n5","stelle"]},{
#: "from":["n5","farbe"],"to":["n6","farbe"]},{"from":["n6","koerper"],"to":["n7","koerper"]},{"from":["n7","koer
#: per"],"to":["n8","koerper1"]},{"from":["n8","ebene"],"to":["n9","ebene1"]}]}
