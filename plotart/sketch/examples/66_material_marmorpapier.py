"""Material: Marmorpapier"""
# Farbe tropft auf Wasser: Jeder neue Tropfen schiebt alle anderen flächentreu zur Seite.
# Danach ziehen Kämme und ein Wirbel die Farben in Bögen. Alles sind exakte Umrisse, das
# Muster bleibt daher auch als SVG in jeder Größe scharf.
size(800, 800)

pal = palette(param("Palette", "terrakotta", options=palettes()))
tropfen = param("Tropfen", 110, 10, 250)
radius = param("Tropfengröße", 46, 10, 100)
muster = param("Muster", "bogen", options=[("tropfen", "nur Tropfen (Battal)"), ("gelgit", "Hin und her (Gel-Git)"),
                                           ("bogen", "Kamm (Bögen)"), ("wirbel", "Wirbel")])
zug = param("Zugstärke", 90, 0, 250)
abstand = param("Kammabstand", 50, 16, 160)

m = Marbling(detail=5)
# Zuerst große Tropfen als Grund, dann die eigentlichen; der Papierton kommt seltener vor
farben = pal[1:] * 2 + pal[:1]
m.drops(24, width, height, 120, farben)
m.drops(tropfen, width, height, (radius * 0.4, radius * 1.3), farben)
if muster != "tropfen":
    m.comb(0, abstand * 2, zug, width=abstand * 0.6, alternate=True)
if muster == "bogen":
    m.comb(90, abstand, zug, width=abstand * 0.35)
elif muster == "wirbel":
    m.swirl(width * 0.5, height * 0.5, 130, turns=zug / 150)

background(pal[0])
no_stroke()
for farbe, punkte in m.shapes:
    fill(farbe)
    polygon(punkte)
