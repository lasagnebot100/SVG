"""Automaten: Regel-Zoo"""
# Jede Zelle schaut nur auf ihre Nachbarn, und doch entstehen Spiralen, Käfer, Waldbrände und chemische Wellen.
# Eigene Regeln als Text: B2/S/C3 (Geburt, Überleben, Zustände) oder R3/T5/C8/M (Reichweite, Schwelle, Zustände im Kreis).
size(800, 800)
animation(frames=400, fps=30)

regel = param("Regel", "wellen", options=automaton_rules())
eigene = param("Eigene Regel", "")
feinheit = param("Zellen", 260, 40, 500)
pal = palette(param("Palette", "nacht", options=palettes()))
welt = Automaton(feinheit, feinheit, eigene or regel)
welt.step(param("Vorlauf", 60, 0, 500))
schritte = param("Schritte je Bild", 1, 1, 10)


def draw():
    if mouse_is_pressed:
        welt.paint(mouse_x / width * feinheit, mouse_y / height * feinheit, feinheit * 0.03)
    welt.step(schritte)
    image(colorize(welt.field(), pal), 0, 0, width, height, smooth=False)
