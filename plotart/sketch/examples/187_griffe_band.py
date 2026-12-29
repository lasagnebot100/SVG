"""Griffe – Band aus Linien
Fünf Punkte halten die Kurve, zwei weitere bestimmen, wohin sie sich auffächert. Schalte unter dem Bild „Bearbeiten“
ein (Taste E) und zieh die Punkte mit der Maus. Die neuen Orte merkt sich das Studio wie einen Regler.

handles("Kurve", [(x, y), …]) liefert eine Liste von Punkten, handle("Ziel", x, y) einen einzelnen mit .x und .y.
Doppelklick auf die Verbindungslinie setzt einen neuen Punkt, Entf löscht den gewählten.
"""
size(900, 900)
n = param("Linien", 90, 10, 240)
background("#10131f")
kurve = handles("Kurve", [(90, 640), (260, 230), (450, 560), (650, 250), (810, 620)])
oben = handle("Fächer oben", 450, 60)
unten = handle("Fächer unten", 450, 860)

no_fill()
blend_mode(SCREEN)
for i in range(n):
    s = i / (n - 1)
    ziel = oben if s < 0.5 else unten
    zug = abs(s - 0.5) * 1.5
    pts = [(lerp(p.x, ziel.x, zug * (0.35 + 0.65 * noise(k * 1.7, 3))), lerp(p.y, ziel.y, zug)) for k, p in enumerate(kurve)]
    stroke(color_ramp(["#ff5d73", "#ffc27a", "#7ae0d2", "#5a7dff"], s, "oklab").alpha(0.55))
    stroke_weight(lerp(2.6, 0.7, zug))
    curve(pts)
