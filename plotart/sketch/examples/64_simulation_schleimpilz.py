"""Simulation: Schleimpilz (Physarum)"""
# Tausende Teilchen riechen mit drei Fühlern ihre eigene Duftspur und folgen ihr. Die Spur
# verschwimmt und verblasst – übrig bleiben Adernetze wie beim echten Schleimpilz.
# 🎮 Interaktiv: gedrückte Maus = Futter auslegen. Modell: Jeff Jones, arxiv.org/abs/1503.06579
size(800, 800)
animation(frames=300, fps=30)

#        Fühlerwinkel, Drehwinkel, Fühlerabstand, Sättigung, Teilchen je Feldpunkt
STILE = {"Adern": (15, 45, 9, 6, 0.15), "Waben": (45, 45, 9, 6, 0.15), "Fäden": (30, 10, 20, 10, 0.33)}

stil = param("Stil", "Adern", options=list(STILE))
start = param("Start", "zufall", options=[("zufall", "Zufall"), ("kreis", "Kreis"), ("ring", "Ring"), ("mitte", "Mitte")])
darstellung = param("Darstellung", "Fläche", options=["Fläche", "Linien"])
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))

N = 360                                    # Feldgröße: mehr = feiner, aber langsamer
winkel, drehung, abstand, saettigung, dichte = STILE[stil]
pilz = Physarum(N, N, agents=int(N * N * dichte), sensor_angle=winkel, turn_angle=drehung,
                sensor_distance=abstand, saturation=saettigung, start=start)
pilz.step(40)                              # Vorlauf, damit schon das erste Bild ein Netz zeigt


def draw():
    pilz.sensor_distance = abstand * param("Maschenweite", 1.0, 0.4, 2.5)
    pilz.decay = param("Verblassen", 0.1, 0.02, 0.4)
    if mouse_is_pressed:
        pilz.food(mouse_x / width * N, mouse_y / height * N, strength=8, radius=12, steps=30)
    pilz.step(param("Schritte je Bild", 2, 1, 10))
    if darstellung == "Fläche":
        image(colorize(pilz.field(), pal), 0, 0, width, height)
        return
    background(pal[0])                     # Linien: als SVG und für den Plotter geeignet
    no_fill()
    stroke_weight(1.4)
    feld = pilz.field()[::2, ::2]
    for i, hoehe in enumerate((0.3, 0.6)):
        stroke(pal[-1 - i])
        for linie in contour_lines(feld, hoehe, 0, 0, width / (N / 2 - 1)):
            polyline(linie)
