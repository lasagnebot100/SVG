"""Stift: Farbstrudel"""
# Flächen aus dicht gezogenen Finelinerstrichen in Cyan, Rot und Gelb. Wo zwei Farben übereinanderliegen, entsteht
# eine dritte: Grün, Orange, Violett, Braun. Jede Farbe hat ihr eigenes Muster aus Ringen und ausgesparten Ellipsen.
size("A5")
ringe = param("Ringe", 11, 4, 20)
flecken = param("Ellipsen je Ring", 9, 3, 20)
stift = param("Stiftbreite (mm)", 0.4, 0.2, 1.0)
kippen = param("Neigung", 0.72, 0.4, 1.0)
stifte = [("#ffd829", 0), ("#f25a62", 60), ("#4cc3e8", 120)]      # jede Farbe mit eigener Strichrichtung

background("#fcf9f0")
no_fill()
stroke_weight(stift * 1.15)                        # die Striche berühren einander gerade
blend_mode(MULTIPLY)
blatt = rect_shape(9, 9, width - 18, height - 18)
mx, my = width / 2 + random(-8, 8), height / 2 + random(-12, 12)
gross = 128


def ellipse_im_ring(r, w, breit, lang):
    """Ellipse, die sich an den Ring schmiegt: lang ist der halbe Winkel."""
    punkte = []
    for k in range(48):
        a = TWO_PI * k / 48
        rr, ww = r + sin(a) * breit, w + cos(a) * lang
        punkte.append((mx + cos(ww) * rr * kippen, my + sin(ww) * rr))
    return punkte


for nr, (farbe, winkel) in enumerate(stifte):
    formen = []
    dehnung = random(0.92, 1.08)
    for i in range(ringe):
        # Außen sind die Ringe breiter; ungerade Überlagerung zählt, deshalb sparen Ellipsen im Ring Papier aus.
        r1, r2 = (gross * dehnung * ((i + d + nr * 0.21) / ringe) ** 1.25 for d in (0.12, 0.72))
        formen.append([(mx + cos(TWO_PI * k / 180) * r2 * kippen, my + sin(TWO_PI * k / 180) * r2) for k in range(180)])
        formen.append([(mx + cos(TWO_PI * k / 180) * r1 * kippen, my + sin(TWO_PI * k / 180) * r1) for k in range(180)])
        phase = random(TWO_PI)
        for k in range(flecken):
            w = phase + TWO_PI * k / flecken + random(-0.12, 0.12)
            formen.append(ellipse_im_ring((r1 + r2) / 2 + random(-0.2, 0.5) * (r2 - r1), w,
                                          (r2 - r1) * random(0.3, 0.75), PI / flecken * random(0.45, 0.85)))
    no_stroke()                                    # erst rechnen, dann am Blattrand abschneiden, dann zeichnen
    striche = clip_lines(fill_lines(formen, "schraffur", stift, radians(winkel)), blatt)
    stroke(farbe)
    for strich in striche:
        polyline(strich)
