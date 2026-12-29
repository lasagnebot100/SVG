"""Farbe: Streifen aus der eigenen Palette"""
# Unter „Farben“ entsteht aus einem Foto eine eigene Palette. Hier taucht sie im Regler „Palette“ neben den eingebauten auf.
# Die Streifen zeigen, wie viel Platz jede Farbe verträgt: eine Hauptfarbe, wenige Akzente.
size(800, 1000)

name = param("Palette", "terrakotta", options=palettes())
streifen = param("Streifen", 34, 6, 90)
ruhe = param("Ruhe", 2.2, 0.0, 5.0)
versatz = param("Versatz", 0.35, 0.0, 1.0)
pal = palette(name)
background(pal[0])

# Je weiter hinten eine Farbe steht, desto seltener kommt sie vor
gewichte = [1 / (i + 1) ** (ruhe / 2) for i in range(len(pal))]
hoehen = [random(0.3, 1) ** 2 + 0.05 for _ in range(streifen)]
summe = sum(hoehen)
no_stroke()
y, vorher = 60, None
for h in hoehen:
    h = h / summe * (height - 120)
    x = 60
    while x < width - 60:
        b = min(random(0.25, 1) * width * (1.3 - versatz), width - 60 - x)
        if width - 60 - x - b < 40:                    # keine schmalen Reste am Rand
            b = width - 60 - x
        auswahl = [i for i in range(len(pal)) if i != vorher]
        vorher = random_choice(auswahl, [gewichte[i] for i in auswahl])
        fill(pal[vorher])
        rect(x, y, b + 0.6, h + 0.6)
        x += b
    y += h
