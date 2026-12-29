"""Kunstdruck: Farbprobe – welche Farben schafft das Papier?

Ein Kreis aus kräftigen Farben, nach innen blasser, nach außen dunkler. Am Bildschirm leuchtet alles, gedruckt nicht:
Grün, Cyan und Violett verlieren am meisten. Im Fenster „Kunstdruck“ ein Papier wählen und „Farbwarnung“ drücken, dann
siehst du, welche Felder sich sichtbar ändern. Mit dem Regler „Sättigung“ holst du sie in den druckbaren Bereich.
"""
size(300, 300, "mm")

sektoren = param("Farbtöne", 36, 12, 72, 12)
ringe = param("Ringe", 9, 4, 14)
saettigung = param("Sättigung", 1.0, 0.3, 1.0, 0.05)

background("#ffffff")
no_stroke()
color_mode(HSB)
mx, my, r0, r1 = width / 2, height / 2, 26, 132
for j in range(ringe):
    k = j / (ringe - 1)
    a, b = lerp(r0, r1, j / ringe), lerp(r0, r1, (j + 1) / ringe) - 1.1
    s = min(1, 0.25 + k * 1.5) * saettigung
    v = 1 if k < 0.55 else 1 - (k - 0.55) * 1.7
    for i in range(sektoren):
        w0, w1 = i / sektoren * TAU, (i + 1) / sektoren * TAU
        spalt = 0.55 / a
        fill(i / sektoren * 360, s * 100, max(0, v) * 100)
        begin_shape()
        for t in range(9):
            w = lerp(w0, w1 - spalt, t / 8)
            vertex(mx + cos(w) * b, my + sin(w) * b)
        for t in range(9):
            w = lerp(w1 - spalt, w0, t / 8)
            vertex(mx + cos(w) * a, my + sin(w) * a)
        end_shape(CLOSE)

# Graustufen in der Mitte zeigen einen Farbstich sofort
for i in range(8):
    fill(0, 0, i / 7 * 100)
    w0, w1 = i / 8 * TAU, (i + 1) / 8 * TAU
    triangle(mx, my, mx + cos(w0) * 21, my + sin(w0) * 21, mx + cos(w1) * 21, my + sin(w1) * 21)
