"""Simulation: Langtons Ameise und ihre Verwandten"""
# Eine Ameise läuft über ein Gitter, färbt jedes Feld um und dreht sich je nach Farbe nach links oder rechts.
# Aus dieser einen Regel entstehen Chaos, „Autobahnen“ und symmetrische Teppiche.
# Christopher Langton (1986); Übersicht: https://en.wikipedia.org/wiki/Turmite
size(800, 800)
animation(frames=240, fps=30)

spirale = [[(1, "N", 1), (1, "L", 0)], [(1, "R", 1), (0, "N", 0)]]   # Tabelle mit zwei Zuständen
regeln = {"teppich": "RLLR", "klassisch": "RL", "gehirn": "LLRR", "keile": "RRLLLRLLLRRR", "spirale": spirale}
regel = param("Regel", "teppich", options=[("teppich", "Teppich (RLLR)"), ("klassisch", "Langton (RL)"),
                                           ("gehirn", "Gehirn (LLRR)"), ("keile", "Keile (RRLLLRLLLRRR)"),
                                           ("spirale", "Spirale (zwei Zustände)")])
felder = param("Felder", 200, 50, 400)
tempo = param("Schritte je Bild", 3000, 1, 20000)
vorlauf = param("Vorlauf", 400000, 0, 2000000)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))


def helligkeit(c):
    c = color(c)
    return 0.3 * c.r + 0.59 * c.g + 0.11 * c.b


kontrast = max(pal[1:], key=lambda c: abs(helligkeit(c) - helligkeit(pal[0])))
farben = [pal[0], kontrast] if regel in ("klassisch", "spirale") else pal

ameise = Turmite(felder, felder, regeln[regel])
ameise.step({"klassisch": min(vorlauf, 11500), "spirale": min(vorlauf, 60000)}.get(regel, vorlauf))


def draw():
    ameise.step(min(tempo, 20) if regel == "klassisch" else tempo)
    image(colorize(ameise.field(), farben), 0, 0, width, height, smooth=False)
