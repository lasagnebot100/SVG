"""3D: Gewachsener Körper"""
# Eine Haut aus Zellen wächst ständig weiter. Weil der Platz nicht reicht, wirft sie Falten wie eine
# Hirnkoralle oder treibt Knospen. Angeregt von den „Cellular Forms“ von Andy Lomas.
size(800, 800)
animation(frames=240, fps=30)

art = param("Art", "falten", options=[("falten", "Falten"), ("knospen", "Knospen")])
zellen = param("Zellen", 4500, 500, 12000)
start = param("Startgröße (Zellen)", 3000, 200, 12000)
glaette = param("Glätte", 0.6, 0.05, 0.9)
drehen = param("Drehung je Bild", 0.6, 0.0, 3.0)
pal = palette(param("Palette", "terrakotta", options=palettes()))


def helligkeit(c):
    c = color(c)
    return 0.3 * c.r + 0.59 * c.g + 0.11 * c.b


stufen = sorted(pal[1:], key=helligkeit)   # Täler dunkel, Kuppen hell
koerper = SurfaceGrowth(radius=60, spacing=12, style=art, stiffness=glaette)
koerper.grow(min(start, zellen))


def draw():
    koerper.step(1, limit=zellen)
    background(pal[0])
    ambient_light(110)
    directional_light(color(255), 0.5, 0.7, -0.8)
    no_stroke()
    punkte, flaechen = koerper.mesh
    hoch = koerper.height
    farben = [color_ramp(stufen, constrain((hoch[a] + hoch[b] + hoch[c]) / 3, 0, 1), "oklab") for a, b, c in flaechen]
    mitte = [(min(p[k] for p in punkte) + max(p[k] for p in punkte)) / 2 for k in range(3)]
    punkte = [(x - mitte[0], y - mitte[1], z - mitte[2]) for x, y, z in punkte]
    weite = max(sqrt(x * x + y * y + z * z) for x, y, z in punkte)
    translate(width / 2, height / 2)
    scale(320 / weite)                     # füllt immer das Bild
    rotate_x(-0.4)
    rotate_y(radians(frame_count * drehen))
    mesh(punkte, flaechen, True, farben)
