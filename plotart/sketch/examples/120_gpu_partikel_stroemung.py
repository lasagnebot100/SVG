"""GPU: Eine halbe Million Teilchen in der Strömung"""
# Jedes Teilchen folgt einem Wirbelfeld und leuchtet kurz nach. Die Farbe zeigt das Tempo.
# 🎮 Interaktiv: gedrückte Maus zieht die Teilchen an, mit gedrückter Taste „d“ drehen sie sich um den Zeiger.
# Rechnet auf der Grafikkarte (WebGPU), am Computer: pip install wgpu. Sonst übernimmt der Prozessor mit weniger.
size(800, 800)
animation(frames=300, fps=30)

anzahl = param("Teilchen", 500_000, 50_000, 4_000_000, 50_000)
start = param("Start", "zufall", options=[("zufall", "Zufall"), ("kreis", "Kreis"), ("ring", "Ring"), ("mitte", "Mitte")])
wirbel = param("Wirbelgröße", 220, 60, 600)
pal = sorted(palette(param("Palette", "ozean", options=palettes())), key=lambda c: color(c).r + color(c).g + color(c).b)       # dunkel = langsam

teilchen = create_gpu_particles(anzahl, start=start, life=240)
print(gpu_info())


def draw():
    teilchen.clear_forces()
    teilchen.curl(param("Strömung", 0.08, 0.0, 0.4), scale=wirbel, speed=param("Wandel", 0.4, 0.0, 3.0))
    if mouse_is_pressed:
        if key_is_pressed and key == "d":
            teilchen.swirl(mouse_x, mouse_y, 0.6, radius=120)
        else:
            teilchen.attract(mouse_x, mouse_y, 0.6, radius=120)
    teilchen.step(2)
    draw_gpu_particles(teilchen, pal, background=lerp_color(pal[0], color(0), 0.6),
                       trail=param("Nachleuchten", 0.85, 0.0, 0.98),
                       brightness=param("Helligkeit", 0.2, 0.05, 2.0), glow=param("Glühen", 0.05, 0.0, 1.0), speed=6)
