"""Stift: Text in der Spirale"""
# stroke_text_paths() liefert Buchstaben als einfache Striche. Hier läuft ein Text als Spirale nach innen,
# jeder Buchstabe wird einzeln an die Kurve gedreht. Der Stift schreibt, statt Umrisse nachzufahren.
size("A4")
schrift = param("Schrift", "sans", options=stroke_fonts())
gross = param("Schriftgröße (mm)", 6.0, 3.5, 12.0)
text_ = param("Text", "Der Stift zieht los, biegt ab, kommt wieder und findet langsam in die Mitte. ")

background("#fbf8f0")
no_fill()
stroke("#26324a")
stroke_weight(0.35)

mx, my = width / 2, height / 2
zeile = gross * 1.55                               # Abstand der Windungen
radius = width / 2 - 14
winkel = -HALF_PI + random(-0.6, 0.6)
anfang = stroke_text_paths("|", 0, 0, gross, schrift)[0][0][0]
i = 0
while radius > gross * 1.8:
    zeichen = text_[i % len(text_)]
    # Ein Hilfsstrich „|“ danach zeigt, wo das nächste Zeichen beginnt; gezeichnet wird er nicht.
    *striche, ende = stroke_text_paths(zeichen + "|", 0, 0, gross, schrift)
    breite = ende[0][0] - anfang
    mitte = winkel + breite / 2 / radius
    c, s = cos(mitte + HALF_PI), sin(mitte + HALF_PI)
    px, py = mx + cos(mitte) * radius, my + sin(mitte) * radius
    for st in striche:
        polyline([(px + (x - breite / 2) * c - y * s, py + (x - breite / 2) * s + y * c) for x, y in st])
    winkel += breite / radius
    radius -= zeile * breite / radius / TWO_PI
    i += 1

stroke("#b9452c")
fill_lines(circle_shape(mx, my, radius * 1.1), "spirale", 0.8)
circle(mx, my, radius * 1.1)
