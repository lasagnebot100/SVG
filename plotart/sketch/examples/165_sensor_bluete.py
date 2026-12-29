"""Sensor: Blüte am Drehregler"""
# Ein Arduino steuert die Blüte: „licht“ öffnet sie, „drehung“ dreht sie, „taste“ wechselt die Farben.
# Verbinden unter „Eingänge“, dann „Interaktiv“. Ohne Board gibt es dort Testwerte; ganz ohne laufen die Ersatzwerte.
# Programm für das Board: docs/sensoren.md
size(800, 800)
animation(frames=240, fps=30)

blaetter = param("Blätter", 13, 5, 34)
ringe = param("Ringe", 7, 2, 12)
schmal = param("Schmal", 0.42, 0.15, 0.9)
pal = palette(param("Palette", "bauhaus", options=palettes()))
stand = {"offen": 0.5, "dreh": 0.0}


def draw():
    background(pal[0])
    a = t * TWO_PI
    offen = sensor("licht", default=0.5 + 0.4 * sin(a), low=0, high=1023)
    dreh = sensor("drehung", default=0.5 + 0.5 * sin(a), low=0, high=1)
    wechsel = 1 if sensor("taste") > 0 else 0
    # Messwerte zittern: jedes Bild nur ein Stück in Richtung des neuen Werts gehen
    stand["offen"] = lerp(stand["offen"], offen, 0.15)
    stand["dreh"] = lerp(stand["dreh"], dreh, 0.15)

    translate(width / 2, height / 2)
    farben = pal[1:]
    stroke(pal[0])
    stroke_weight(2)
    for r in range(ringe, 0, -1):
        lang = 360 * r / ringe * (0.35 + 0.65 * stand["offen"])
        breit = lang * schmal * (0.4 + 0.6 * stand["offen"])
        fill(farben[(r + wechsel) % len(farben)])
        for i in range(blaetter):
            push()
            rotate(TWO_PI * (i + 0.5 * (r % 2)) / blaetter + stand["dreh"] * PI * (r % 2 * 2 - 1) / 2)
            begin_shape()
            vertex(0, 0)
            bezier_vertex(lang * 0.3, -breit, lang * 0.85, -breit * 0.7, lang, 0)
            bezier_vertex(lang * 0.85, breit * 0.7, lang * 0.3, breit, 0, 0)
            end_shape(CLOSE)
            pop()
    fill(farben[wechsel % len(farben)])
    circle(0, 0, 70)
