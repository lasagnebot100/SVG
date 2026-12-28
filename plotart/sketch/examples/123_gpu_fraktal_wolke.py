"""GPU: Fraktal aus einer Million Lichtpunkten"""
# Das Chaos-Spiel setzt jeden Punkt durch 32 zufällige Verkleinerungen auf das Fraktal. Ein Gitter aus Würfeln
# misst, wie dicht es rundherum ist, daraus entstehen Schatten und dunkle Winkel. Nahtlose Schleife zwischen zwei Formen.
# Idee: „Point Cloud Fractals“ von Acerola, github.com/ipechman/Particles-WebGPU (hier neu geschrieben).
size(800, 800)
animation(frames=240, fps=30)

FORMEN = [("tetraeder", "Tetraeder"), ("oktaeder", "Oktaeder"), ("schwamm", "Menger-Schwamm"),
          ("kreuz", "Kreuz (Vicsek)"), ("zufall", "Zufall")]
teile = param("Teile (Zufall)", 5, 2, 12)
von = create_fractal_form(param("Form A", "zufall", options=FORMEN), maps=teile)
nach = create_fractal_form(param("Form B", "schwamm", options=FORMEN), maps=teile)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))


def draw():
    welle = ease_in_out(constrain(ping_pong(t) * 1.5 - 0.25, 0, 1))        # an beiden Enden kurz stehen bleiben
    draw_fractal_cloud(von, nach, morph=welle, count=param("Punkte", 1_000_000, 50_000, 8_000_000, 50_000),
                       rotate=(-0.45, TWO_PI * t, 0), zoom=param("Zoom", 1.0, 0.5, 6.0),
                       colors=pal[1:], background=lerp_color(pal[0], color(0), 0.7),
                       ao=param("Dunkle Winkel", 1.0, 0.0, 3.0), shadow=param("Schatten", 1.0, 0.0, 3.0))
