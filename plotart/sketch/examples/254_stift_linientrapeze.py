"""Stift: Gefächerte Farbbänder"""
# Trapeze aus geraden Linien in drei Farben. Zur Mitte hin werden sie flach und dicht, zu den Rändern öffnen sie sich
# und liegen übereinander: Aus Blau und Gelb wird Grün, aus Rot und Blau Violett. Die Farben mischt erst das Auge.
size("A5")
baender = param("Bänder", 23, 7, 41, step=2)
linien = param("Linien je Band", 10, 4, 20)
offen = param("Öffnung", 1.0, 0.2, 2.0)
einzug = param("Einzug (mm)", 12.0, 0.0, 40.0)
stifte = [color("#1fa9dc"), color("#e4405a"), color("#f4c91a")]
start = random_int(0, 2)

background("#fbf8ee")
no_fill()
stroke_weight(0.4)
blend_mode(MULTIPLY)

abstand = 160 / baender
for i in range(baender):
    lage = (i - (baender - 1) / 2) / ((baender - 1) / 2)          # -1 oben … 1 unten
    y = height / 2 + lage * 80
    hoehe = (1.2 + 19 * offen * abs(lage) ** 1.5) * (-1 if lage > 0 else 1)
    stroke(stifte[(i + start) % 3])
    for k in range(linien):
        u = k / (linien - 1)
        x1, x2 = 20 + einzug * u, width - 20 - einzug * u
        if k % 2:                                                # hin und zurück spart Leerfahrten
            x1, x2 = x2, x1
        line(x1, y + hoehe * u, x2, y + hoehe * u)
