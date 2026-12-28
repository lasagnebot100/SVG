"""Textil: Sashiko"""
# Japanische Stickmuster auf geflicktem Indigo-Stoff. sashiko() liefert die Linien, dashes() macht Stiche daraus.
# Angeregt von „Sashiko“ auf linjal.app; die Muster selbst sind jahrhundertealt. Gut für den Plotter.
size(800, 800)

flicken = param("Flicken", 4, 1, 8)
groesse = param("Mustergröße", 50, 20, 120)
stich = param("Stich", 7, 2, 20)
luecke = param("Lücke", 3.5, 1, 15)
faden = param("Faden", 1.7, 0.5, 4)
muster = param("Muster", "alle", options=[("alle", "Gemischt"), ("hanfblatt", "Hanfblatt"), ("muenzen", "Münzen"),
                                          ("wellen", "Wellen"), ("zufall", "Hitomezashi")])
stoff = param("Stoff", "#1d2f57")
garn = param("Garn", "#f1ead9")
background(lerp_color(stoff, "#000000", 0.25))
namen = ["hanfblatt", "muenzen", "wellen", "zufall"]
feld = 800 / flicken
wahl = shuffle(namen * (flicken * flicken))
for a, b, w, h in rect_tiling(flicken, flicken, 4, 2):
    name = wahl.pop() if muster == "alle" else muster
    bw, bh = w * feld, h * feld
    with push():
        translate(a * feld, b * feld)
        no_stroke()
        fill(lerp_color(stoff, random_choice(["#000000", "#5b78b8", "#2c2350"]), random(0.05, 0.3)))
        rect(3, 3, bw - 6, bh - 6)
        no_fill()
        stroke(color("#ffffff").alpha(0.05))      # Webstruktur
        stroke_weight(1)
        for k in range(6, int(bh) - 4, 4):
            line(3, k, bw - 3, k)
        stroke(lerp_color(garn, "#c8402f", 0.85) if chance(0.12) else garn)
        stroke_weight(faden)
        stroke_cap(ROUND)
        translate(14, 14)
        g = groesse / 3 if name == "zufall" else groesse
        for weg in sashiko(name, bw - 28, bh - 28, g):
            if name == "zufall":
                (x0, y0), (x1, y1) = weg[0], weg[-1]
                line(lerp(x0, x1, 0.12), lerp(y0, y1, 0.12), lerp(x0, x1, 0.88), lerp(y0, y1, 0.88))
            else:
                for st in dashes(weg, stich, luecke, -luecke / 2):
                    polyline(st)
