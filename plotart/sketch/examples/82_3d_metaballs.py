"""3D: Verschmelzende Kugeln (Metaballs)"""
# Kugeln ziehen ihre Kreise und verschmelzen, sobald sie einander nahe kommen, wie in einer Lavalampe.
# „Gyroid“ zeigt dieselbe Technik mit einer Formel statt mit Kugeln. Nahtlose Schleife.
import numpy as np

size(800, 800)
animation(frames=180, fps=30)

form = param("Form", "kugeln", options=[("kugeln", "Kugeln"), ("gyroid", "Gyroid in einer Kugel")])
anzahl = param("Kugeln", 12, 2, 20)
verschmelzen = param("Verschmelzen", 1.9, 1.1, 3.5)
feinheit = param("Feinheit", 13, 8, 30)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))

# Jede Kugel: Bahnradius, Tempo (ganze Umläufe), Startwinkel, Höhe, Größe
bahnen = [(random(30, 215), random_choice([-2, -1, 1, 2]), random(TWO_PI), random(TWO_PI), random(50, 105))
          for _ in range(anzahl)]


def koerper():
    if form == "gyroid":
        k, dreh = 0.028, TWO_PI * t

        def dicke(x, y, z):
            """Wände entlang der Gyroid-Fläche, von einer Kugel begrenzt."""
            g = (np.sin(k * x + dreh) * np.cos(k * y) + np.sin(k * y) * np.cos(k * z)
                 + np.sin(k * z) * np.cos(k * x + dreh))
            return np.minimum((0.6 - np.abs(g)) * 18, 240 - np.sqrt(x * x + y * y + z * z))
        return isosurface(dicke, 500, detail=int(700 / feinheit))
    kugeln = []
    for r, tempo, start, hoehe, gross in bahnen:
        w = start + TWO_PI * t * tempo
        kugeln.append((cos(w) * r, sin(hoehe + TWO_PI * t) * 200, sin(w) * r, gross))
    return metaballs(kugeln, cell=feinheit, blend=verschmelzen)


def draw():
    background(pal[0])
    ambient_light(90)
    directional_light(color(255), 0.5, 0.8, -0.7)
    directional_light(pal[1], -0.8, -0.3, -0.2)
    no_stroke()
    translate(width / 2, height / 2)
    rotate_x(-0.25)
    rotate_y(0.5)
    punkte, flaechen = koerper()
    farben = []
    for f in flaechen:                     # Farbe nach der Höhe
        y = sum(punkte[i][1] for i in f) / len(f)
        farben.append(color_ramp(pal[2:], constrain(0.5 - y / 520, 0, 1), "oklab"))
    mesh(punkte, flaechen, True, farben)
