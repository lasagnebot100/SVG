"""Leben: Urzellen (Primordial Particles)"""
# Eine einzige Bewegungsregel: Jedes Teilchen dreht sich je nachdem, wie viele Nachbarn links und
# rechts von ihm sind. Daraus werden Sporen, die zu Zellen heranwachsen.
# Farbe = Zahl der Nachbarn. Modell: Schmickl, Stefanec und Crailsheim (Universität Graz, 2016)
size(800, 800)
animation(frames=400, fps=30)

dichte = param("Dichte", 2.5, 1.0, 5.0)
radius = param("Blickweite", 18, 12, 40)
vorlauf = param("Vorlauf", 300, 0, 1500)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))

zellen = PrimordialParticles(width, height, radius=radius, density=dichte)
zellen.step(vorlauf)


def draw():
    zellen.step(param("Schritte je Bild", 3, 1, 10))
    background(pal[0])
    no_stroke()
    for x, y, nachbarn in zellen:
        t = constrain(nachbarn / 36, 0, 1)
        fill(color_ramp(pal[1:], t, "oklab"))
        circle(x, y, 4 + 5 * t)
