"""3D: Kaktus und Zapfen im goldenen Winkel"""
# Dieselbe Regel wie bei der Sonnenblume, aber auf einem Drehkörper: Jeder Stachel sitzt 137,5° weiter
# als der vorige und zeigt senkrecht von der Oberfläche weg.
size(800, 800)
animation(frames=240, fps=30)

profil = param("Körper", "zapfen", options=[("zapfen", "Zapfen"), ("kugel", "Kugel"), ("kegel", "Kegel"),
                                            ("zylinder", "Säule")])
anzahl = param("Stacheln", 420, 50, 900)
laenge = param("Länge", 46, 5, 120)
pal = palette(param("Palette", "wald", options=palettes()))
stacheln = phyllotaxis3d(anzahl, 235, profil)
dicke = 235 * 1.9 / sqrt(anzahl)
koerper = lathe(profil, 233, 40, 30)


def draw():
    background(pal[0])
    ambient_light(100)
    directional_light(color(255), 0.5, 0.7, -0.8)
    no_stroke()
    translate(width / 2, height / 2)
    rotate_x(-0.35)
    rotate_y(TWO_PI * t)                   # eine Umdrehung, nahtlos
    fill(lerp_color(pal[-1], pal[1], 0.5, "oklab"))
    mesh(*koerper, True)
    for i, (x, y, z, drehung, neigung) in enumerate(stacheln):
        with push():
            translate(x, y, z)
            rotate_y(drehung)
            rotate_z(neigung)
            translate(laenge / 2, 0, 0)
            rotate_z(HALF_PI)              # Kegelspitze (oben) nach außen drehen
            fill(color_ramp(pal[1:], i / anzahl, "oklab"))
            cone(dicke * 0.55, laenge, 6, False)
