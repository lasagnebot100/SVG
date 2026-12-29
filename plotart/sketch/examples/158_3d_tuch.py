"""3D: Ein Tuch fällt über Kugeln"""
# Teilchen, die durch Federn verbunden sind: Das Tuch fällt, legt sich in Falten oder weht im Wind
# (wie mit der verletphysics von toxiclibs). 🎮 Interaktiv: ziehen = drehen, Mausrad = Zoom.
# Verfahren: Thomas Jakobsen, Advanced Character Physics (2001)
size(800, 800)
animation(frames=240, fps=30)

szene = param("Szene", "kugeln", options=[("kugeln", "über Kugeln"), ("fahne", "Fahne im Wind"), ("zelt", "Zelt (vier Ecken fest)")])
fein = param("Feinheit", 26, 12, 44)
steif = param("Steifigkeit", 0.9, 0.2, 1.0)
wind = param("Wind", 0.35, 0.0, 1.0)
pal = palette(param("Palette", "terrakotta", options=palettes()))

welt = Physics3D(gravity=(0, 0.35, 0), iterations=6, friction=0.5)
if szene == "kugeln":
    welt.cloth(560, 560, fein, fein, y=-230, stiffness=steif)
    welt.floor = 215
    for x, z, r in ((-95, -70, 120), (115, 60, 95), (-60, 150, 60)):
        welt.sphere(x, 215 - r, z, r)
elif szene == "fahne":
    reihen = welt.cloth(560, 360, fein, max(8, fein * 2 // 3), stiffness=steif)
    for reihe in reihen:                   # das Tuch aufrecht stellen und links festhalten
        for nr in reihe:
            x, y, z = welt.points[nr]
            welt.points[nr][:] = welt._old[nr][:] = [x, z, 0]
        welt.pinned[reihe[0]] = True
else:
    welt.cloth(620, 620, fein, fein, y=-150, pin="corners", stiffness=steif)
    welt.sphere(0, 20, 0, 90)


def boeen(x, y, z):
    s = noise(x * 0.004 + frame_count * 0.05, y * 0.006, frame_count * 0.02)
    return (0.5 * wind, 0, (s - 0.5) * 5 * wind)


def draw():
    if szene == "fahne":
        welt.wind(lambda x, y, z: (1.6 * wind + 0.2, -0.25, boeen(x, y, z)[2]))
    welt.step(2 if frame_count < 40 else 1)
    background(pal[0])
    orbit_control()
    translate(width / 2, height / 2)
    if szene == "fahne":
        rotate_y(0.35)
    else:
        scale(0.82)
        rotate_x(-0.5)                     # leicht von oben
        rotate_y(0.6)
    ambient_light(110)
    directional_light(255, 250, 240, -0.5, 1, -0.6)
    no_stroke()
    fill(pal[1])
    punkte, flaechen = welt.mesh()
    mesh(punkte, flaechen)
    fill(pal[3])
    for x, y, z, r in welt.spheres:        # etwas kleiner, damit sie nicht durch das Tuch schauen
        push()
        translate(x, y, z)
        sphere(r - 13, 36, 24)
        pop()
