"""Material: Fotogramm"""
# Gitterkörper liegen auf Fotopapier und werden belichtet. Was weit vom Papier entfernt ist, wird unscharf,
# helle Stellen bekommen einen Lichthof, dazu Korn, Staub und eine zweite, versetzte Belichtung.
# Angeregt von der Serie „Photogram“ von adventurecapitalist (r/generative). Jeder Seed ergibt ein neues Blatt.
size(800, 800)

form = param("Form", "schnecke", options=[("schnecke", "Schneckenhaus"), ("ring", "Ringkette"), ("sattel", "Sattelfläche")])
unschaerfe = param("Unschärfe", 0.05, 0.0, 0.2)
lichthof = param("Lichthof", 0.35, 0.0, 1.0)
korn = param("Korn", 0.5, 0.0, 1.5)
doppelt = param("Doppelbelichtung", True)
farben = {"violett": ("#1d1024", "#f6ecc9"), "gruen": ("#062a22", "#e9f3dc"), "braun": ("#24130f", "#f7e3d3"),
          "blau": ("#07203f", "#e8f1f7")}
dunkel, hell = farben[param("Ton", "violett", options=[("violett", "Violett"), ("gruen", "Grün"), ("braun", "Braun"),
                                                       ("blau", "Blau (Cyanotypie)")])]


def schnecke(u, v):                        # Kreis, der beim Umlauf wächst
    r = 0.35 + 0.65 * u / TWO_PI
    return (cos(u * 2) * r * (1 + 0.55 * cos(v)), sin(u * 2) * r * (1 + 0.55 * cos(v)), 0.8 * r * sin(v) - 0.5 * r)


def ring(u, v):
    return (cos(u) * (1 + 0.32 * cos(v)), sin(u) * (1 + 0.32 * cos(v)), 0.32 * sin(v))


def sattel(u, v):
    x, y = u / PI - 1, v / PI - 1
    return (x * 1.1, y * 1.1, 0.7 * (x * x - y * y) + 0.25 * sin(3 * u))


blatt = Photogram(width, height, focus=30, aperture=unschaerfe, halation=lichthof, grain=korn)
gitter = surface_lines({"schnecke": schnecke, "ring": ring, "sattel": sattel}[form], lines=(34, 13))
stueck = {"schnecke": 4, "ring": 6, "sattel": 1}[form]
kipp, dreh = random(0.4, 0.9), random(-0.5, 0.5)
seite = random_choice([-1, 1])
for i in range(stueck):
    s = i / max(1, stueck - 1) if stueck > 1 else 0.5
    gross = {"schnecke": lerp(135, 80, s), "ring": lerp(85, 135, s), "sattel": 270}[form]
    x = width / 2 + seite * (lerp(-90, 90, s) + 60 * sin(s * 5)) * (stueck > 1)
    y = height / 2 + lerp(-250, 250, s) * (stueck > 1)
    lage = (kipp + s * 0.5, dreh + s * 0.8 * (1 + (form == "ring")), random(-0.4, 0.4))
    blatt.expose(gitter, x, y, gross, rotate=lage, lift=lerp(60, -20, s))
    if doppelt:                            # schwach, größer und weiter weg
        blatt.expose(gitter, x + 14, y + 10, gross * 1.06, rotate=lage, lift=230, light=0.35)
image(blatt.image(dunkel, hell), 0, 0, width, height)
