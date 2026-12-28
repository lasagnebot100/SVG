"""Bausteine: Leuchtender Schleimpilz"""
size(800, 800)
animation(frames=150, fps=30)
palette_farben = palette("sonnenuntergang")
aufloesung = 260
pilz = Physarum(aufloesung, max(8, int(aufloesung * height / width)), agents=int(aufloesung ** 2 * 0.15 * height / width), sensor_angle=15, turn_angle=45, saturation=6, start="zufall", decay=0.1)
regler = param("Maschenweite", 1.0, 0.5, 2.5)
pilz.step(60)


def draw():
    background("#111111")
    pilz.sensor_distance = 9 * regler
    pilz.step(2)
    pilz_bild = to_image(pilz.field())
    gefaerbt = pilz_bild.recolor(palette_farben)
    image(gefaerbt, 0, 0, width, height)


# plotart-bausteine 1 1ae5093044df (für die Baustein-Ansicht im Studio, bitte nicht ändern)
#: {"version":1,"title":"Bausteine:\u0020Leuchtender\u0020Schleimpilz","nodes":[{"id":"n1","type":"regler","x":-1
#: 112,"y":-121,"values":{"name":"Maschenweite","wert":1,"min":0.5,"max":2.5}},{"id":"n2","type":"schleimpilz","x
#: ":-834,"y":-149,"values":{}},{"id":"n3","type":"bild_einfaerben","x":-556,"y":-93,"values":{"palette":"sonnenu
#: ntergang"}},{"id":"n4","type":"bild_zeichnen","x":-278,"y":-121,"values":{}},{"id":"n5","type":"bild","x":0,"y
#: ":-135,"values":{"hintergrund":"#111111"}}],"links":[{"from":["n1","wert"],"to":["n2","maschen"]},{"from":["n2
#: ","bild"],"to":["n3","bild"]},{"from":["n3","bild"],"to":["n4","bild"]},{"from":["n4","ebene"],"to":["n5","ebe
#: ne1"]}]}
