"""GPU: Eigene Kraft in WGSL"""
# Die Funktion force() läuft für jedes Teilchen auf der Grafikkarte. Hier zieht sie alles auf eine Rosenkurve.
# „ersatz“ ist dieselbe Formel in numpy und springt ein, wenn es keine Grafikkarte über WebGPU gibt.
import numpy as np

size(800, 800)
animation(frames=300, fps=30)

blaetter = param("Blätter", 5, 2, 12)
KRAFT = f"""
fn force(pos: vec2f, vel: vec2f, time: f32, id: u32) -> vec2f {{
  let d = pos - vec2f(400.0);
  let r = length(d) + 0.001;
  let ziel = 230.0 + 110.0 * cos({blaetter}.0 * atan2(d.y, d.x) + time * 0.02);
  let innen = d / r;
  return innen * (ziel - r) * 0.004 + vec2f(-innen.y, innen.x) * 0.12;
}}
"""


def ersatz(x, y, vx, vy, time):
    dx, dy = x - 400, y - 400
    r = np.hypot(dx, dy) + 0.001
    zug = (230 + 110 * np.cos(blaetter * np.arctan2(dy, dx) + time * 0.02) - r) * 0.004
    return dx / r * zug - dy / r * 0.12, dy / r * zug + dx / r * 0.12


pal = sorted(palette(param("Palette", "wald", options=palettes())), key=lambda c: color(c).r + color(c).g + color(c).b)       # dunkel = langsam
teilchen = create_gpu_particles(400_000, drag=0.95, bounds="offen", wgsl=KRAFT, fallback=ersatz)
teilchen.curl(0.06, scale=120)


def draw():
    teilchen.step(2)
    draw_gpu_particles(teilchen, pal, background="#080b09", trail=param("Nachleuchten", 0.8, 0.0, 0.98),
                       brightness=param("Helligkeit", 0.3, 0.05, 2.0), glow=0.05, speed=5)
