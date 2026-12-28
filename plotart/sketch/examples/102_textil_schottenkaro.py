"""Textil: Schottenkaro"""
# Ein Tartan entsteht aus einer einzigen Farbfolge: Sie färbt Kette und Schuss, die Köperbindung mischt beide.
# Die Folge wird aus dem Seed gewürfelt und an den Enden gespiegelt. Angeregt von „Plaid“ auf linjal.app.
size(800, 800)

faeden = param("Fäden", 200, 60, 300)
streifen = param("Streifen", 6, 2, 12)
bindung = param("Bindung", "koeper", options=[("koeper", "Köper"), ("leinwand", "Leinwand"), ("fischgrat", "Fischgrat")])
spiegeln = param("Gespiegelt", True)
pal = palette(param("Palette", "wald", options=palettes()))

folge, vorher = [], None
for k in range(streifen):
    farbe = random_choice([c for c in pal if c != vorher])
    folge.append((farbe, random_int(10, 26) if k % 2 == 0 else random_int(1, 6)))
    vorher = farbe
farben = thread_colors(folge, faeden, spiegeln)
plan = weave(faeden, faeden, bindung)
background(pal[0])
no_stroke()
s = 800 / faeden
for i, farbe in enumerate(farben):                # zuerst alle Kettfäden, dann der sichtbare Schuss darüber
    fill(farbe)
    rect(i * s, 0, s + 0.3, 800)
for j, farbe in enumerate(farben):
    fill(farbe)
    begin_shape()
    k, erstes = 0, True
    while k < faeden:
        m = k
        while m < faeden and not plan[j][m]:
            m += 1
        if m > k:
            if not erstes:
                begin_contour()
            for x, y in ((k, j), (k, j + 1), (m, j + 1), (m, j)):
                vertex(x * s, y * s)
            if not erstes:
                end_contour()
            erstes = False
        k = max(m, k + 1)
    end_shape(CLOSE)
