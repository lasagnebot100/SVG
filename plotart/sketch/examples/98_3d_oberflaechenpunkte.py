"""3D: Ringe auf organischen Körpern"""
# Punkte stoßen einander ab, bis sie gleichmäßig auf der Oberfläche verteilt sind. An jedem sitzt ein kleiner
# Ring, der der Fläche folgt. Verfahren nach ts-surface-elements von Ane Johanson, dort mit WebGPU.
import numpy as np

size(800, 800)
animation(frames=240, fps=30)

form = param("Form", "arme", options=[("arme", "Verschmolzene Arme"), ("knoten", "Welliger Ring")])
anzahl = param("Ringe", 700, 50, 2500)
gross = param("Ringgröße", 0.42, 0.1, 0.6)
loch = param("Loch", 0.55, 0.0, 0.9)
pal = palette(param("Palette", "terrakotta", options=palettes()))


def arme(x, y, z):
    """Drei Arme aus Kugeln, weich verschmolzen."""
    summe = 0
    for k in range(3):
        for s in np.linspace(0, 1, 7):
            w = k * 2 * np.pi / 3 + 1.4 * s
            r, dicke = 165 * s, 78 - 38 * s
            summe = summe + np.exp(-((x - r * np.cos(w)) ** 2 + (z - r * np.sin(w)) ** 2
                                     + (y - 120 + 240 * s) ** 2) / dicke ** 2)
    return summe - 0.62


def knoten(x, y, z):
    w = np.arctan2(z, x)
    dick = 62 + 20 * np.sin(5 * w)
    return dick - np.sqrt((np.sqrt(x * x + z * z) - 165) ** 2 + (y - 40 * np.sin(3 * w)) ** 2)


f = {"arme": arme, "knoten": knoten}[form]
punkte = surface_points(f, anzahl, 560)
haut = isosurface(f, 560, 40)
naechster = min(60.0, 700 / sqrt(anzahl))
radius = gross * naechster

ringe, flaechen, farben, ecken = [], [], [], 12
for i, (x, y, z, nx, ny, nz) in enumerate(punkte):
    a = np.cross((nx, ny, nz), (0, 1, 0) if abs(ny) < 0.9 else (1, 0, 0))
    a = a / np.linalg.norm(a)
    b = np.cross((nx, ny, nz), a)
    start = len(ringe)
    for r in (radius, radius * loch):
        for k in range(ecken):
            w = TWO_PI * k / ecken
            ringe.append(tuple(np.array((x + nx * 4, y + ny * 4, z + nz * 4)) + r * (cos(w) * a + sin(w) * b)))
    for k in range(ecken):
        m = (k + 1) % ecken
        flaechen.append((start + k, start + m, start + ecken + m, start + ecken + k))
        farben.append(color_ramp(pal[1:], constrain(0.5 - y / 420, 0, 1), "oklab"))


def draw():
    background(pal[0])
    ambient_light(130)
    directional_light(color(255), 0.5, 0.7, -0.8)
    no_stroke()
    translate(width / 2, height / 2)
    scale(1.35)
    rotate_x(-0.5)
    rotate_y(TWO_PI * t + 0.4)
    fill(lerp_color(pal[0], pal[1], 0.12))
    mesh(*haut, True)
    mesh(ringe, flaechen, True, farben)
