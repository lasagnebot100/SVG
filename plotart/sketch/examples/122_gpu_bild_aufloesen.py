"""GPU: Ein Bild zerstäubt und setzt sich zusammen"""
# Jedes Teilchen startet auf einem Bildpunkt und behält dessen Farbe. Die Strömung trägt es fort, eine Feder holt es heim.
# 🎮 Interaktiv: gedrückte Maus bläst die Teilchen weg.
size(800, 800)
animation(frames=240, fps=30)

quelle = param("Bild", "beispiel:kugeln", options=["beispiel:kugeln", "beispiel:portrait", "beispiel:schrift"])
teilchen = create_gpu_particles(param("Teilchen", 800_000, 50_000, 4_000_000, 50_000), start=load_image(quelle),
                                drag=0.93, bounds="offen")


def draw():
    phase = frame_count % 240                          # 1,5 s Bild, 3 s Sturm, dann zurück
    sturm = 45 <= phase < 135
    teilchen.clear_forces()
    teilchen.go_home(0.0005 if sturm else 0.012)
    if sturm:
        teilchen.curl(param("Sturm", 0.5, 0.1, 2.0), scale=param("Wirbelgröße", 260, 60, 600), speed=2)
    if mouse_is_pressed:
        teilchen.attract(mouse_x, mouse_y, -3, radius=60)
    teilchen.step()
    draw_gpu_particles(teilchen, background=param("Hintergrund", "#0b0b10"), brightness=param("Dichte", 2.5, 0.2, 6.0))
