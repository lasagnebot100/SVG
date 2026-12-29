"""Webcam: Punktspiegel"""
# Die Kamera wird zum Raster aus Punkten: Helles wird groß, Dunkles klein. Kamera einschalten unter „Eingänge“,
# dann unter dem Bild „Interaktiv“. Ohne Kamera zeigt die Skizze ein Beispielbild.
size(800, 600)
animation(frames=300, fps=30)

spalten = param("Spalten", 56, 20, 120)
form = param("Form", "punkte", options=[("punkte", "Punkte"), ("striche", "Striche"), ("quadrate", "Quadrate")])
kontrast = param("Kontrast", 1.4, 0.5, 3.0)
farbe = param("Farbe", "palette", options=[("palette", "Palette"), ("kamera", "Farben der Kamera")])
pal = palette(param("Palette", "nacht", options=palettes()))


def draw():
    background(pal[0])
    bild = webcam()
    zeilen = round(spalten * height / width)
    k = width / spalten
    # Ausschnitt mit dem Seitenverhältnis der Leinwand, damit nichts verzerrt
    faktor = min(bild.width / width, bild.height / height)
    bw, bh = width * faktor / bild.width, height * faktor / bild.height
    no_stroke()
    for j in range(zeilen):
        for i in range(spalten):
            u = 0.5 + ((i + 0.5) / spalten - 0.5) * bw
            v = 0.5 + ((j + 0.5) / zeilen - 0.5) * bh
            hell = constrain((bild.brightness_at(u, v) - 0.5) * kontrast + 0.5, 0, 1)
            d = k * (0.12 + 0.95 * hell)
            fill(bild.sample(u, v) if farbe == "kamera" else color_ramp(pal[1:], hell, "oklab"))
            x, y = (i + 0.5) * k, (j + 0.5) * k
            if form == "punkte":
                circle(x, y, d)
            elif form == "quadrate":
                rect(x - d / 2, y - d / 2, d, d)
            else:
                rect(x - k * 0.5, y - d * 0.35, k * 1.02, d * 0.7)
