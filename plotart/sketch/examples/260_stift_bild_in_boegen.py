"""Stift: Bild in Bogenlinien"""
# Ein Bild in vier Helligkeitsstufen: Jede dunklere Stufe bekommt eine weitere Lage gebogener Striche in anderer Richtung.
# Das eigene Bild wählst du beim Regler „Bild“ (Datei im Ordner der Skizze).
size("A5")
datei = param("Bild", "beispiel:portrait")
abstand = param("Abstand (mm)", 1.0, 0.5, 3.0)
bogen = param("Wölbung", 0.35, -1.0, 1.0)
kontrast = param("Kontrast", 1.0, 0.5, 2.5)
stifte = ["#f2b632", "#e2603a", "#8b2f6b", "#1f2a5a"]

foto = load_image(datei)
background("#fbf8ef")
no_fill()
stroke_weight(0.4)
blend_mode(MULTIPLY)
breit = width - 24
hoch = min(height - 24, breit * foto.height / foto.width)
x0, y0 = 12, (height - hoch) / 2


def dunkel(x, y):
    u, v = (x - x0) / breit, (y - y0) / hoch
    hell = foto.brightness(int(constrain(u, 0, 0.999) * foto.width), int(constrain(v, 0, 0.999) * foto.height))
    return 0.5 + (0.5 - hell) * kontrast


for i, farbe in enumerate(stifte):
    stroke(farbe)
    grenze = 0.25 + i * 0.2
    for linie in bow_hatch(lambda x, y: dunkel(x, y) > grenze, abstand, bogen * (-1) ** i, angle=-0.5 + i * 0.75,
                           box=(x0, y0, x0 + breit, y0 + hoch)):
        polyline(linie)
