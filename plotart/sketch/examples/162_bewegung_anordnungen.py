"""Bewegung: Anordnungen im Wechsel"""
# Dieselben Teile ordnen sich immer neu: Raster, Sonnenblume, Herz, Welle. Jedes startet ein wenig
# versetzt und bremst weich ab (wie mit den Bibliotheken HYPE und Ani). Nahtlose Schleife.
size(800, 800)
animation(frames=300, fps=30)

anzahl = param("Teile", 240, 20, 600)
folge = param("Folge", "ruhig", options=[("ruhig", "Raster, Sonnenblume, Ringe, Welle"), ("herz", "Kreis, Herz, Waben, Spirale")])
uebergang = param("Übergang", "sanft", options=[("sanft", "sanft"), ("zurueck", "schwungvoll"), ("elastisch", "federnd"), ("sprung", "hüpfend")])
versatz = param("Versatz", 0.35, 0.0, 0.9)
groesse = param("Größe", 22, 4, 60)
pal = palette(param("Palette", "nacht", options=palettes()))

arten = {"ruhig": ["raster", "sonnenblume", "ringe", "welle"], "herz": ["kreis", "herz", "waben", "spirale"]}[folge]
plaetze = [arrange(anzahl, a, width / 2, height / 2, 290) for a in arten]
farben = sort_colors(pal[1:], "weg")
no_stroke()


def draw():
    background(pal[0])
    t = (frame_count - 1) / 300 * len(arten)
    k = int(t) % len(arten)
    lauf = constrain((t - int(t)) * 1.5 - 0.25, 0, 1)       # vor und nach jedem Wechsel kurz ruhen
    von, nach = plaetze[k], plaetze[(k + 1) % len(arten)]
    for i in range(anzahl):
        s = stagger(lauf, i, anzahl, 1 - versatz, uebergang)
        x = lerp(von[i][0], nach[i][0], s)
        y = lerp(von[i][1], nach[i][1], s)
        unterwegs = 4 * s * (1 - s) if 0 < s < 1 else 0
        puls = oscillate((frame_count - 1) / 60 + i / anzahl * 3, 0.55, 1.0)
        fill(color_ramp(farben + farben[:1], i / anzahl, "oklab"))
        d = groesse * puls * (1 - 0.35 * unterwegs)
        push()
        translate(x, y)
        rotate(lerp(von[i][2], nach[i][2], s) + s * PI)
        rect(-d / 2, -d / 4, d, d / 2, d / 4)
        pop()
