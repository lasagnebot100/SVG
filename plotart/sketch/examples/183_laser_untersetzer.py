"""Laser: Untersetzer"""
# Drei Farben, drei Vorgänge: Rot wird geschnitten, Blau geritzt, Schwarz graviert.
# Als Datei: python -m plotart sketch 183 --laser. Durchbrüche werden vor dem Umriss geschnitten,
# damit das Teil bis zuletzt fest im Material sitzt.
size(100, 100, "mm")
teile = param("Strahlen", 12, 5, 24)
steg = param("Stegbreite (mm)", 2.5, 1.5, 6.0)
background("#ead9b8")
translate(50, 50)


def bogenfeld(r1, r2, w1, w2, n=24):
    """Stück eines Kreisrings, seitlich um die halbe Stegbreite schmäler."""
    aussen = [(cos(lerp(w1 + steg / 2 / r2, w2 - steg / 2 / r2, i / n)) * r2,
               sin(lerp(w1 + steg / 2 / r2, w2 - steg / 2 / r2, i / n)) * r2) for i in range(n + 1)]
    innen = [(cos(lerp(w2 - steg / 2 / r1, w1 + steg / 2 / r1, i / n)) * r1,
              sin(lerp(w2 - steg / 2 / r1, w1 + steg / 2 / r1, i / n)) * r1) for i in range(n + 1)]
    return aussen + innen


no_stroke()                                        # gravieren
fill("#000000")
schritt = TWO_PI / teile
for i in range(teile):
    push()
    rotate(i * schritt)
    ellipse(0, -39.5, min(7, schritt * 24), 5)
    pop()
star = []
for i in range(teile * 2):
    r = 10 if i % 2 == 0 else 5
    star.append((cos(i * schritt / 2) * r, sin(i * schritt / 2) * r))
polygon(star)

no_fill()                                          # ritzen
stroke("#0000ff")
stroke_weight(0.3)
for d in (71, 87, 26):
    circle(0, 0, d)

stroke("#ff0000")                                  # schneiden
stufen = [15.5, random(20, 24), random(27, 30.5), 33.5]
for k in range(3):
    versatz = random_choice([0, 0.5]) * schritt
    for i in range(teile):
        feld = bogenfeld(stufen[k] + steg / 2, stufen[k + 1] - steg / 2, i * schritt + versatz, (i + 1) * schritt + versatz)
        polyline(feld + feld[:1])
circle(0, 0, 94)
