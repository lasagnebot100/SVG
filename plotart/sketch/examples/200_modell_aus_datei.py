"""3D: Modell aus einer Datei, einmal schattiert und einmal als Linien"""
# load_mesh() liest STL, OBJ und OFF: Teile aus OpenSCAD, Blender, einem 3D-Scanner oder dem Netz.
# Eigene Datei in den Bereich „Daten“ legen und ihren Namen im Regler eintragen. Ohne Datei zeigt die Skizze
# einen Stern, der hier als Text im OFF-Format entsteht.
size(1200, 760)
datei = param("Datei", "", help="Name in „Daten“, zum Beispiel teil.stl")
drehung = param("Drehung", 28, -180, 180)
neigung = param("Neigung", -24, -90, 90)
pal = palette(param("Palette", "bauhaus", options=palettes()))


def stern(zacken=7, aussen=10, innen=4.6, hoehe=4):
    """Sternkörper als OFF-Text: Punkte, dann Flächen mit ihren Punktnummern."""
    rand = [((aussen if i % 2 == 0 else innen) * cos(PI * i / zacken), (aussen if i % 2 == 0 else innen) * sin(PI * i / zacken), 0)
            for i in range(2 * zacken)]
    punkte = rand + [(0, 0, hoehe), (0, 0, -hoehe)]
    n = len(rand)
    flaechen = [(i, (i + 1) % n, n) for i in range(n)] + [((i + 1) % n, i, n + 1) for i in range(n)]
    return "\n".join([f"OFF {len(punkte)} {len(flaechen)} 0"] + [" ".join(f"{c:.4f}" for c in p) for p in punkte]
                     + ["3 " + " ".join(map(str, f)) for f in flaechen])


modell = load_mesh(datei or stern(), 460, max_edge=60)
punkte, flaechen = modell
background(pal[0])
ortho()
ambient_light(110)
directional_light(color(200), 0.4, 0.8, -0.7)
for x, linien in ((width * 0.27, False), (width * 0.73, True)):
    with push():
        translate(x, height / 2)
        rotate_x(radians(neigung))
        rotate_y(radians(drehung))
        if linien:
            stroke(pal[1])
            stroke_weight(1.1)
            fill(pal[0])
        else:
            no_stroke()
            fill(pal[2 % len(pal)])
        mesh(punkte, flaechen, True, [c or pal[1] for c in modell.colors] if modell.colors and not linien else None)
