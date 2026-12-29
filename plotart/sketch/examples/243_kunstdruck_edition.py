"""Kunstdruck: Edition – ein ruhiges Blatt für eine nummerierte Auflage

Überlagerte, halb durchsichtige Flächen auf warmem Papierton. Gedacht als kleine Auflage: im Fenster „Kunstdruck“ bei
„Exemplar“ etwa 1/25 eintragen, „Gedruckt“ oder „Platz für Bleistift“ wählen und Zertifikat, Probedruck und Verzeichnis
dazu erstellen lassen. Der Seed steht im Zertifikat, dasselbe Bild lässt sich also jederzeit wieder berechnen.
"""
size(300, 400, "mm")

formen = param("Formen", 7, 3, 14)
deckung = param("Deckkraft", 0.72, 0.3, 1.0, 0.02)
farben = param("Farben", "ton", options=["ton", "meer", "graphit"])
pal = {"ton": ["#b5532f", "#d99a5b", "#2e3f4c", "#7d8b6f", "#e3c9a4"],
       "meer": ["#17384a", "#2f6f7e", "#8db7b0", "#d8a35d", "#efe2c6"],
       "graphit": ["#232426", "#55585c", "#8f9296", "#c4c3be", "#a8432f"]}[farben]
feature("Farben", farben)

background("#f3eee3")
no_stroke()
for i in range(formen):
    farbe = color(random(pal)).alpha(deckung)
    x, y = random(70, width - 70), random(90, height - 90)
    r = random(38, 92) * (1 - 0.35 * i / formen)
    fill(farbe)
    art = random(["kreis", "halb", "bogen"])
    with push():
        translate(x, y)
        rotate(random([0, 1, 2, 3]) * HALF_PI)
        if art == "kreis":
            circle(0, 0, r * 2)
        elif art == "halb":
            arc(0, 0, r * 2, r * 2, 0, PI, CHORD)
        else:
            rect(-r * 0.32, -r, r * 0.64, r * 2, r * 0.32)

# eine feine Linie hält das Blatt zusammen
stroke("#232426")
stroke_weight(0.35)
yl = height * random(0.35, 0.65)
line(48, yl, width - 48, yl)
