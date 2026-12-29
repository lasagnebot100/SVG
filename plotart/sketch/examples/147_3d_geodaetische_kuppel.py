"""3D: Geodätische Kuppel bei Nacht"""
# Buckminster Fullers Kuppel: ein Ikosaeder, dessen Dreiecke weiter unterteilt und auf die Kugel gehoben
# werden. lattice() macht daraus Stege mit echten Öffnungen, innen leuchtet ein Kern.
size(900, 900)
animation(frames=240, fps=30)

teile = param("Teilung", 4, 2, 8, 2)
steg = param("Stegbreite", 0.16, 0.05, 0.6)
offen = param("Offene Felder", 0.75, 0, 1)
pal = palette(param("Palette", "nacht", options=palettes()))
kuppel = geodesic(teile, 290, True)
gitter = lattice(kuppel, steg, 16)
glas = [f for f in kuppel[1] if random() > offen]
glasfarben = [lerp_color(pal[1], pal[-1], random(0.1, 1), "oklab") for _ in glas]
sterne = [(random(width), random(height * 0.75), random(0.6, 2.4)) for _ in range(260)]
kern = conway("wD", 95)


def draw():
    background(linear_gradient(0, 0, 0, height, [pal[0], lerp_color(pal[0], pal[1], 0.35)]))
    no_stroke()
    for x, y, r in sterne:
        fill(color(pal[-1]).alpha(0.3 + 0.5 * wave(t, 1 + int(r), x)))
        circle(x, y, r)
    ambient_light(70)
    directional_light(color(170), 0.5, 0.8, -0.5)
    point_light(color("#ffc864"), width / 2, 500, 0)
    translate(width / 2, 620)
    rotate_x(-0.24)
    rotate_y(TWO_PI * t / 5)               # nach einem Fünftel sieht die Kuppel wieder gleich aus
    fill(lerp_color(pal[0], pal[1], 0.6))
    with push():
        translate(0, 14)
        cylinder(350, 24, 60)
    with push():
        translate(0, -110 - 14 * sin(TWO_PI * t))
        fill("#ffd27a")
        mesh(*kern, True)
    mesh(kuppel[0], glas, False, glasfarben)
    fill("#e9edf2")
    mesh(*gitter, True)
