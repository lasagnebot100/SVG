"""Typografie: Plakat in Linienschrift"""
# Eine eingebaute Schrift aus einzelnen Strichen: ein Linienzug je Bogen, keine Schriftdatei nötig.
# Die Zeilen folgen einer Welle; weil es echte Linien sind, eignet sich das Blatt für Plotter und Gravur.
size(700, 1000)

wort = param("Text", "FORM & FARBE")
zeilen = param("Zeilen", 17, 4, 40)
welle = param("Welle", 46, 0, 120)
stauchen = param("Stauchung", 0.65, 0.0, 0.95)
echo = param("Echo-Linien", 5, 1, 9)
staerke = param("Strichstärke", 1.3, 0.3, 4.0)
pal = palette(param("Palette", "risograph", options=palettes()))

background(pal[0])
no_fill()
stroke_cap(ROUND)
stroke_join(ROUND)

# Zeilenhöhen schwellen an und ab, zusammen füllen sie das Blatt
hoehen = [1 - stauchen * oscillate(j / zeilen, phase=0.5) for j in range(zeilen)]
faktor = (height - 180) / sum(hoehen)
phase = random(TWO_PI)
y = 90
for j, h in enumerate(hoehen):
    h *= faktor
    farbe = color(pal[1 + j % 2])
    text_linien = line_text(wort, 0, 0, 100)
    breite = max(p[0] for linie in text_linien for p in linie)
    for e in range(echo):
        stroke(farbe.alpha(1 - 0.8 * e / echo))
        stroke_weight(staerke)
        for linie in text_linien:
            punkte = []
            for px, py in resample(linie, 4):
                u = px / breite
                versatz = welle * sin(u * PI * 1.5 + j * 0.35 + phase)
                punkte.append((70 + u * (width - 140) + e * 2.4, y + h * (1 + py / 72 * 0.72) + versatz + e * 2.4))
            polyline(punkte)
    y += h
