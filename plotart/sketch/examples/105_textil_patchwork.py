"""Textil: Patchworkdecke"""
# Jeder Block besteht aus halben Quadraten und wird viermal gedreht: So entstehen Sterne und Windräder.
# Angeregt von „Quilt“ auf linjal.app; das Prinzip der Blöcke stammt aus der Quilt-Tradition.
size(800, 800)

bloecke = param("Blöcke", 4, 1, 10)
teile = param("Teile je Viertel", 2, 1, 4)
arten = param("Verschiedene Blöcke", 3, 1, 12)
leer = param("Leere Felder", 0.2, 0.0, 0.8)
naht = param("Nähte", True)
pal = palette(param("Palette", "bauhaus", options=palettes()))
background(pal[0])
s = 800 / bloecke / (2 * teile)


def entwurf():
    """Ein Viertelblock: je Feld (Drehung, Farbe vorne, Farbe hinten)."""
    farben = shuffle(pal[1:])[:3]
    return [[(random_int(5), random_choice(farben), pal[0] if chance(leer) else random_choice(farben + [pal[0]]))
             for _ in range(teile)] for _ in range(teile)]


vorlagen = [entwurf() for _ in range(arten)]
for by in range(bloecke):
    for bx in range(bloecke):
        block = random_choice(vorlagen)
        for viertel in range(4):
            with push():
                translate((bx + 0.5) * 800 / bloecke, (by + 0.5) * 800 / bloecke)
                rotate(HALF_PI * viertel)
                for j in range(teile):
                    for i in range(teile):
                        dreh, vorne, hinten = block[j][i]
                        ecken = [(i * s, j * s), (i * s + s, j * s), (i * s + s, j * s + s), (i * s, j * s + s)]
                        no_stroke()
                        fill(hinten)
                        polygon(ecken)
                        fill(vorne)
                        if dreh < 4:              # 4 = ganzes Feld
                            ecken = [ecken[(dreh + k) % 4] for k in range(3)]
                        polygon(ecken)
                        if naht:
                            no_fill()
                            stroke(color(pal[1]).alpha(0.45))
                            stroke_weight(1)
                            mx, my = sum(e[0] for e in ecken) / len(ecken), sum(e[1] for e in ecken) / len(ecken)
                            innen = [(lerp(x, mx, 0.16), lerp(y, my, 0.16)) for x, y in ecken]
                            for st in dashes(innen + innen[:1], 5, 4):
                                polyline(st)
