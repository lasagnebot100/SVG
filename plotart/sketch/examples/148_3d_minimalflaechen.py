"""3D: Minimalflächen – was Seifenhaut formt"""
# Seifenhaut spannt sich immer so, dass ihre Fläche möglichst klein ist. Das Katenoid lässt sich ohne
# Dehnen in ein Helikoid verbiegen; Gyroid und Schwarz-Flächen füllen den ganzen Raum.
size(900, 900)
animation(frames=240, fps=30)

form = param("Fläche", "gyroid", options=[("gyroid", "Gyroid"), ("schwarz_p", "Schwarz P"), ("schwarz_d", "Schwarz D"),
                                          ("katenoid", "Katenoid ↔ Helikoid"), ("enneper", "Enneper"),
                                          ("bour", "Bour"), ("scherk", "Scherk")])
feinheit = param("Feinheit", 52, 16, 80)
kugel = param("Als Kugel", True)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))
raum = form in ("gyroid", "schwarz_p", "schwarz_d")


def bauen(uebergang=0):
    netz = minimal_surface(form, 560, feinheit if raum else max(16, feinheit // 2), uebergang, 1.6, 0.3, kugel)
    punkte, flaechen = smooth_mesh(netz, 4) if raum else netz     # die Schnittkanten glätten
    farben = []
    for f in flaechen:
        x, y, z = (sum(punkte[i][k] for i in f) / len(f) for k in range(3))
        farben.append(color_ramp(pal[1:], constrain(sqrt(x * x + y * y + z * z) / 300, 0, 1), "oklab"))
    return punkte, flaechen, farben


fest = None if form == "katenoid" else bauen()


def draw():
    punkte, flaechen, farben = fest or bauen(0.5 - 0.5 * cos(TWO_PI * t))
    background(pal[0])
    ambient_light(110)
    directional_light(color(170), 0.5, 0.7, -0.8)
    directional_light(color(60), -0.8, -0.3, -0.4)
    translate(width / 2, height / 2)
    rotate_x(-0.5)
    rotate_y(TWO_PI * t)
    if raum:
        no_stroke()
    else:
        stroke(color(pal[0]).alpha(0.55))
        stroke_weight(0.7)
    mesh(punkte, flaechen, raum, farben)
