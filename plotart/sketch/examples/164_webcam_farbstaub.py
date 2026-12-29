"""Webcam: Farbstaub aus Bewegung"""
# Wer sich vor der Kamera bewegt, wirbelt Farbe auf: webcam_motion() liefert Ort und Stärke der Bewegung.
# Ohne Kamera folgt der Staub der Maus („Interaktiv“) oder einer eigenen Bahn.
size(800, 800)
animation(frames=300, fps=30)

menge = param("Teilchen je Bild", 14, 2, 40)
schwerkraft = param("Schwerkraft", 0.05, -0.2, 0.4)
nachleuchten = param("Nachleuchten", 0.12, 0.02, 0.5)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))
staub = []


def quelle():
    if webcam_on():
        return webcam_motion()
    if mouse_is_pressed:
        return mouse_x, mouse_y, min(1, dist(mouse_x, mouse_y, pmouse_x, pmouse_y) / 60)
    a = frame_count / 300 * TWO_PI
    return width * (0.5 + 0.32 * sin(2 * a)), height * (0.5 + 0.3 * sin(3 * a + 1)), 0.45


def draw():
    background(pal[0], 255 * nachleuchten if frame_count > 1 else 255)
    x, y, stark = quelle()
    if stark > 0.02:
        for _ in range(int(menge * (0.4 + stark))):
            w = random(TWO_PI)
            tempo = random(0.5, 2 + 9 * stark)
            staub.append([x, y, cos(w) * tempo, sin(w) * tempo, 1.0, random(3, 14)])
    no_stroke()
    for p in staub:
        zug = noise(p[0] / 180, p[1] / 180, frame_count / 90) * TWO_PI * 2
        p[2] = p[2] * 0.95 + cos(zug) * 0.18
        p[3] = p[3] * 0.95 + sin(zug) * 0.18 + schwerkraft
        p[0] += p[2]
        p[1] += p[3]
        p[4] -= 0.012
        fill(color_ramp(pal[1:], 1 - max(0, p[4]), "oklab"))
        circle(p[0], p[1], p[5] * max(0, p[4]))
    staub[:] = [p for p in staub if p[4] > 0]
