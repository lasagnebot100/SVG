"""Material: Glaslichter"""
# Dunkle Glaskörper, die nur am Rand aufleuchten. Dort zerfällt das Licht in Farben wie in einer Seifenhaut.
# Angeregt von „Glass lights“ auf linjal.app, eigener Code mit glass_lights(). Braucht numpy. Nahtlose Schleife.
size(800, 800)
animation(frames=120, fps=30)

form = param("Form", "kugel", options=[("kugel", "Blasen"), ("stern", "Sterne"), ("herz", "Herzen"), ("tropfen", "Tropfen")])
anzahl = param("Anzahl", 8, 1, 30)
groesse = param("Größe", 150, 30, 300)
licht = param("Licht", "#ff9a4d")
farben = param("Farbzerlegung", 1.0, 0.0, 3.0)
hell = param("Helligkeit", 1.0, 0.2, 3.0)
aufloesung = param("Auflösung", 600, 200, 1000)
koerper = []
for k in range(3000):                             # dicht gepackt, nahe der Mitte
    if len(koerper) >= anzahl:
        break
    r = groesse * (1 if not koerper else random(0.3, 0.85))
    x, y = 400 + random_gaussian(0, 60 + k * 0.12), 400 + random_gaussian(0, 60 + k * 0.12)
    if r * 0.7 < x < 800 - r * 0.7 and r * 0.7 < y < 800 - r * 0.7 and all(dist(x, y, a, b) > (r + c) * 0.93 for a, b, c, _ in koerper):
        koerper.append((x, y, r, random()))


def draw():
    background(radial_gradient(560, 620, 620, [lerp_color("#050406", licht, 0.12), "#040305"]))
    blend_mode(SCREEN)
    s = aufloesung / 800
    lage = [((x + 9 * sin(TWO_PI * (t + p))) * s, (y + 12 * cos(TWO_PI * (t + p))) * s, r * s) for x, y, r, p in koerper]
    image(glass_lights(aufloesung, aufloesung, lage, form, licht, TWO_PI * t + 0.8, farben, hell), 0, 0, 800, 800)
    blend_mode(NORMAL)
    filter(GRAIN, 0.05)
