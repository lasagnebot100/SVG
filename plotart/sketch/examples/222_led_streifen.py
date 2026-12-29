"""Verbinden: LED-Streifen und Sensoren, für Arduino und ESP32
Ein Glutband läuft über 60 LEDs. Oben siehst du, was der Streifen zeigt, darunter die letzten Sekunden als Teppich: Jede Zeile ist ein Augenblick. Ein Lichtsensor am Board macht das Feuer ruhiger oder wilder.
"""
# Zahnrad > „Verbindungen“ > „Arduino, ESP32, LED-Streifen“ öffnen und den Anschluss eintragen (usb:COM5 oder wled:Adresse).
size(960, 720)
animation(frames=360, fps=30)

anzahl = param("LEDs", 60, 8, 144)
hell = param("Helligkeit", 0.4, 0.05, 1.0)
tempo = param("Tempo", 1.0, 0.1, 4.0)
art = param("Farben", "feuer", options=["feuer", *palettes()])
pal = ["#0a0302", "#6b0d08", "#e23c14", "#ffae2b", "#fff2c2"] if art == "feuer" else palette(art)
zeilen, zeit = [], 0.0


def draw():
    global zeit
    background("#0b0b0d")
    unruhe = sensor("licht", default=0.5 + 0.3 * sin(TAU * t))
    zeit += 0.02 * tempo * (0.5 + 1.5 * unruhe)
    farben = []
    for i in range(anzahl):
        w = noise(i * (0.04 + 0.1 * unruhe), zeit) * 0.75 + noise(i * 0.3, zeit * 3 + 50) * 0.4
        farben.append(color_ramp(pal, constrain(w * 1.5 - 0.35, 0, 1), "oklab"))
    leds(farben, brightness=hell)

    zeilen.insert(0, farben)
    del zeilen[56:]
    b = (width - 80) / anzahl
    no_stroke()
    for i, f in enumerate(farben):
        x = 40 + (i + 0.5) * b
        fill(f.alpha(0.22))
        circle(x, 90, b * 3.2)
    for i, f in enumerate(farben):
        fill(f)
        circle(40 + (i + 0.5) * b, 90, b * 0.7)
    for n, zeile in enumerate(zeilen):
        for i, f in enumerate(zeile):
            fill(f.alpha(1 - n / 60))
            rect(40 + i * b, 170 + n * 9, b + 0.4, 8)
