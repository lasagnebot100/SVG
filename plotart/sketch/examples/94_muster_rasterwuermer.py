"""Muster: Rasterwürmer"""
# Würmer füllen ein Raster, ohne einander zu berühren. Lange Würmer sind anders gefärbt als kurze.
# Angeregt von den „Worms“ in Maksim Vasilyevs p5-experiments; eigener Algorithmus. Reine Vektoren.
size(800, 800)
animation(frames=180, fps=30)

raster = param("Raster", 26, 6, 60)
laenge = param("Länge", 30, 1, 200)
art = param("Art", "schnecke", options=[("schnecke", "Schnecken"), ("zufall", "Zufall"), ("gerade", "Gerade")])
dicke = param("Dicke", 0.72, 0.1, 0.95)
kern = param("Kern", 0.35, 0.0, 0.9)
kriechen = param("Bewegung", True)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))
k = 740 / raster
wuermer = [[(30 + (x + 0.5) * k, 30 + (y + 0.5) * k) for x, y in w] for w in grid_worms(raster, raster, laenge, art)]
laengster = max(len(w) for w in wuermer)


def stueck(weg, teil):
    """Der Anfang eines Wegs, teil = 0 … 1."""
    s = teil * (len(weg) - 1)
    i = min(int(s), len(weg) - 2)
    (a, b), (c, d) = weg[i], weg[i + 1]
    return weg[:i + 1] + [(lerp(a, c, s - i), lerp(b, d, s - i))]


def draw():
    background(pal[0])
    no_fill()
    stroke_join(ROUND)
    stroke_cap(ROUND)
    teil = constrain(1.25 * sin(PI * ((t + 0.4) % 1)), 0.02, 1) if kriechen else 1
    for w in wuermer:
        weg = stueck(w, teil) if len(w) > 1 else [w[0], (w[0][0] + 0.01, w[0][1])]
        stroke(color_ramp(pal[1:], len(w) / laengster, "oklab"))
        stroke_weight(k * dicke)
        polyline(weg)
        if kern:
            stroke(pal[0])
            stroke_weight(k * dicke * kern)
            polyline(weg)
