"""Galaxie: Durch Millionen Sterne fliegen"""
# Im Live-Modus: ziehen = umkreisen, Mausrad = näher, W A S D = fliegen, Leertaste und C = hoch und runter, Q und E = rollen,
# Umschalttaste = schneller, Doppelklick = zu einem Stern fliegen, X = loslassen. Ohne Eingabe kreist die Kamera langsam.
# Die Arme sind Dichtewellen: Die Sterne laufen hindurch und stauen sich darin. Staub dämpft und rötet das Licht dahinter.
# Angeregt von Galaxcelerate (chrisbenjaminsen.com/labs/galaxcelerate), eigener Code.
size(900, 900)
animation(frames=480, fps=30)

art = param("Kamera", "umlauf", options=[("umlauf", "Kreist von selbst"), ("frei", "Nur Maus und Tasten")])
galaxie = create_galaxy(stars=param("Sterne", 1_000_000, 50_000, 4_000_000, 50_000), arms=param("Arme", 2, 1, 7),
                        twist=param("Windung", 3.2, 0.0, 7.0), strength=param("Deutlichkeit der Arme", 0.8, 0.0, 0.95),
                        bulge=param("Kern", 0.6, 0.0, 1.5), bar=param("Balken", 0.0, 0.0, 1.0),
                        thickness=param("Dicke", 1.0, 0.2, 4.0), young=param("Blaue Sterne", 0.5, 0.0, 1.5),
                        nebula=param("Rosa Nebel", 0.6, 0.0, 2.0), haze=param("Dunst", 0.5, 0.0, 2.0),
                        dust=param("Staub", 0.6, 0.0, 2.0))
galaxie.camera(1.9, 1.05, 0.6)
beruehrt = False


def draw():
    global beruehrt
    beruehrt = beruehrt or mouse_is_pressed or key_is_pressed
    galaxie.turn(param("Drehung", 0.006, 0.0, 0.05))
    if art == "umlauf" and not beruehrt:
        galaxie.camera(1.5 + 0.5 * cos(TAU * t), 1.05 - 0.35 * sin(TAU * t), 0.6 + TAU * t)
    galaxy_control(galaxie)
    draw_galaxy(galaxie, exposure=param("Belichtung", 1.4, 0.2, 4.0), auto=param("Automatisch belichten", True),
                bloom=param("Überstrahlen", 1.0, 0.0, 4.0), spikes=param("Sternstrahlen", 0.5, 0.0, 2.0),
                film=param("Filmlook", 0.4, 0.0, 1.0))
