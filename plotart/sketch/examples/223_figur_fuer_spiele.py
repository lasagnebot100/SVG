"""Verbinden: Eine Figur für Unity, Unreal und Godot
Ein Wächter aus einfachen Körpern, bei jedem Seed ein anderer. Spiele-Programme bekommen die Körper selbst und nicht nur ein Bild: Dort lässt sich die Figur in die Szene stellen, beleuchten und mit den Reglern verändern.
"""
# Zahnrad > „Verbindungen“ > „Unity, Unreal, Godot“ öffnen. Je kleiner „Feinheit“, desto schneller läuft das Spiel.
size(900, 900)
animation(frames=240, fps=24)

stufen = param("Stufen", 5, 2, 9)
umfang = param("Umfang", 145, 60, 200)
arme = param("Arme", 6, 0, 12)
fein = param("Feinheit", 12, 5, 28)
pal = palette(param("Palette", "candy", options=palettes()))
farben = pal[1:]
teile = [(random(["ring", "wuerfel", "kugel", "kegel"]), random(0.55, 1.0), random(TAU), random(farben)) for _ in range(12)]


def draw():
    background(pal[0])
    ambient_light(110)
    directional_light(color(255), 0.4, 0.7, -0.8)
    no_stroke()
    translate(width / 2, height / 2 + 40)
    rotate_x(-0.25)
    rotate_y(TAU * t)
    hoch = 560 / stufen
    for i in range(stufen):
        art, gross, dreh, farbe = teile[i]
        y = 250 - (i + 0.5) * hoch
        r = umfang * gross * (1.15 - 0.55 * i / stufen)
        with push():
            translate(0, y, 0)
            rotate_y(dreh)
            fill(farbe)
            if art == "wuerfel":
                box(r * 1.3, hoch * 0.9, r * 1.3)
            elif art == "kugel":
                scale(1, min(1.0, hoch * 0.6 / r), 1)
                sphere(r * 0.85, fein)
            elif art == "kegel":
                cone(r, hoch, fein)
            else:
                rotate_x(HALF_PI)
                torus(r * 0.75, hoch * 0.3, fein, max(5, fein // 2))
        if i == stufen // 2:
            for j in range(arme):
                a = TAU * j / arme
                with push():
                    rotate_y(a)
                    translate(umfang * 1.45, y + 25 * sin(TAU * t * 2 + a), 0)
                    rotate_z(QUARTER_PI)
                    fill(farben[j % len(farben)])
                    box(26)
    fill(farben[-1])
    with push():
        translate(0, 268, 0)
        cylinder(umfang * 1.25, 34, fein * 2)
    with push():
        translate(0, 250 - 560 - 46, 0)
        fill(farben[0])
        sphere(44, fein)
        for seite in (-1, 1):
            with push():
                translate(seite * 17, -6, 38)
                fill("#111111")
                sphere(8, 6)
