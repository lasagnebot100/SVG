"""Automaten: Sandhaufen"""
# Liegen vier Körner auf einem Feld, kippt es um und gibt jedem Nachbarn eines. Zehntausende Körner auf einer Stelle
# ergeben ein geordnetes, fraktales Muster (Bak, Tang und Wiesenfeld 1987).
size(900, 900)
koerner = param("Körner", 60000, 1000, 150000, 1000)
stellen = param("Stellen", 1, 1, 5)
pal = palette(param("Palette", "terrakotta", options=palettes()))
N = 2 * int(sqrt(koerner) * 0.42) + 9
mitte = N // 2
spots = [(mitte, mitte)] if stellen == 1 else [(int(mitte + N * 0.2 * cos(TAU * k / stellen)), int(mitte + N * 0.2 * sin(TAU * k / stellen)))
                                              for k in range(stellen)]
haufen = sandpile(N, koerner // stellen, spots)
background(pal[0])
image(colorize(haufen / 3, [pal[0], pal[1], pal[2], pal[-1]]), 30, 30, 840, 840, smooth=False)
