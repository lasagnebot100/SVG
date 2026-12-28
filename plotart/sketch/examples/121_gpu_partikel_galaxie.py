"""GPU: Teilchen-Galaxie"""
# Zwei Kerne ziehen eine Scheibe aus Teilchen auseinander: Anziehung und Drehung zusammen ergeben Spiralarme.
size(800, 800)
animation(frames=300, fps=30)

pal = sorted(palette(param("Palette", "sonnenuntergang", options=palettes())), key=lambda c: color(c).r + color(c).g + color(c).b)       # dunkel = langsam
teilchen = create_gpu_particles(param("Teilchen", 600_000, 50_000, 4_000_000, 50_000), start="kreis",
                                drag=0.97, bounds="offen", life=180)


def draw():
    zug = param("Anziehung", 0.1, 0.0, 0.3)
    drehung = param("Drehung", 0.07, -0.2, 0.2)
    abstand = param("Abstand der Kerne", 150, 0, 350)
    w = frame_count * 0.012
    teilchen.clear_forces()
    for seite in (0, PI):
        x, y = width / 2 + cos(w + seite) * abstand, height / 2 + sin(w + seite) * abstand
        teilchen.attract(x, y, zug, radius=90)
        teilchen.swirl(x, y, drehung, radius=140)
    teilchen.step(2)
    draw_gpu_particles(teilchen, pal, background="#07060d", trail=param("Nachleuchten", 0.6, 0.0, 0.98),
                       brightness=param("Helligkeit", 0.3, 0.05, 2.0), glow=0.08, speed=7)
