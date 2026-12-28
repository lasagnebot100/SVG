"""Material: Domain Warping (nahtloser Loop)"""
# Noise wird an verschobenen Stellen abgefragt, und die Verschiebung ist selbst wieder Noise.
# So entstehen Falten wie in Marmor, Rauch oder Seide. „Ebenen“ sagt, wie oft verschoben wird.
# Die Zeit läuft im Kreis durch das Noise, deshalb schließt sich die Animation ohne Sprung.
size(800, 800)
animation(frames=120, fps=24)

pal = palette(param("Palette", "nacht", options=palettes()))
mischung = param("Farbmischung", "oklab", options=[("rgb", "RGB"), ("oklab", "OKLab"), ("pigment", "Pigment")])
zoom = param("Zoom", 1.3, 0.5, 8.0)
staerke = param("Verzerrung", 1.8, 0.0, 6.0)
ebenen = param("Ebenen", 2, 0, 3)
wiederholung = param("Farbbänder", 1.2, 1.0, 6.0)
feinheit = param("Feinheit", 3, 1, 6)
aufloesung = param("Auflösung", 300, 100, 800)


def draw():
    # seed=seed: in jedem Bild dasselbe Noise, nur die Zeit t ändert sich
    feld = domain_warp(aufloesung, aufloesung, zoom, staerke, ebenen, feinheit, t=t, seed=seed)
    image(colorize(feld, pal, cycles=wiederholung, mode=mischung), 0, 0, width, height)
