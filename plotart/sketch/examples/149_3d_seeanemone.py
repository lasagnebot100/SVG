"""3D: Seeanemone aus gezogenen Flächen"""
# Aus jeder Fläche eines Vielflächners wächst Schritt für Schritt ein Arm: herausziehen, verjüngen, verdrehen.
# Danach wird die Form gerundet und zu einem Gitter aufgebrochen, wie in Mesh-Werkzeugen (HE_Mesh).
size(900, 900)
animation(frames=240, fps=30)

koerper = param("Grundkörper", "cD", options=[("cD", "Kugelig (cD)"), ("tO", "Grob (tO)"), ("wC", "Wirbel (wC)"),
                                              ("tI", "Fußball (tI)")])
glieder = param("Glieder", 4, 1, 7)
drehung = param("Verdrehung", 0.35, -1.0, 1.0)
art = param("Haut", "gitter", options=[("gitter", "Gitter"), ("glatt", "Glatt"), ("kantig", "Kantig")])
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))
netz = conway(koerper, 150)
felder = len(netz[1])
laenge = [random(26, 74) if chance(0.8) else 8 for _ in range(felder)]
for schritt in range(glieder):
    # nur die Deckel wachsen weiter; sie stehen immer ganz vorne in der Liste
    hoehe = [laenge[i] * 0.93 ** schritt if i < felder else 0 for i in range(len(netz[1]))]
    netz = extrude_faces(netz, hoehe, 0.74 if schritt else 0.6, drehung)
if art != "kantig":
    netz = subdivide_mesh(netz, 1)
if art == "gitter":
    netz = lattice(netz, 0.4, 5)
weit = max(sqrt(x * x + y * y + z * z) for x, y, z in netz[0])
netz = ([(x * 400 / weit, y * 400 / weit, z * 400 / weit) for x, y, z in netz[0]], netz[1])
farben = []
for f in netz[1]:
    x, y, z = (sum(netz[0][i][k] for i in f) / len(f) for k in range(3))
    farben.append(color_ramp(pal[1:], constrain(sqrt(x * x + y * y + z * z) / 330 - 0.25, 0, 1), "oklab"))


def draw():
    background(pal[0])
    ambient_light(95)
    directional_light(color(185), 0.5, 0.7, -0.7)
    translate(width / 2, height / 2)
    rotate_x(-0.45)
    rotate_y(TWO_PI * t)
    no_stroke()
    mesh(*netz, True, farben)
