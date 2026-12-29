"""Kunstdruck: Morgenlicht – weiche Verläufe für den Fine-Art-Druck

Verläufe sind der härteste Test für einen Druck: Mit 8 Bit zerfallen sie leicht in sichtbare Streifen. Im Fenster
„Kunstdruck“ (Bereich Export) wird dieses Bild mit 16 Bit neu berechnet, dort bleiben sie glatt. Probier dort auch
die Ansicht „Mit Papierton“ und einen Rand von 40 mm auf 30 × 40 cm aus.
"""
size(300, 400, "mm")

huegel = param("Hügelketten", 9, 3, 16)
unruhe = param("Unruhe", 0.55, 0.1, 1.0)
stimmung = param("Stimmung", "morgen", options=["morgen", "abend", "nebel"])

himmel, sonne, vorne, hinten = {
    "morgen": (["#f4d9c0", "#efb9a0", "#c98f97"], "#fff1d6", "#1f2c42", "#d9a3a0"),
    "abend": (["#2a2f55", "#8a4f6d", "#e58b5b"], "#ffd9a0", "#14121f", "#b0606a"),
    "nebel": (["#e9ebe8", "#d5dad8", "#b9c3c4"], "#fbfaf5", "#33454b", "#c3cccc"),
}[stimmung]

background(linear_gradient(0, 0, 0, height * 0.75, himmel))
no_stroke()

# Sonne mit weichem Schein
sx, sy = width * random(0.3, 0.7), height * 0.34
schein = color(sonne)
fill(radial_gradient(sx, sy, 150, [schein.alpha(0.9), schein.alpha(0.25), schein.alpha(0)]))
circle(sx, sy, 300)
fill(sonne)
circle(sx, sy, 46)

# Hügel: hinten hell und ruhig, vorne dunkel; jeder läuft nach unten in Dunst aus
for i in range(huegel):
    k = i / max(1, huegel - 1)
    basis = height * lerp(0.46, 0.93, k)
    farbe = lerp_color(hinten, vorne, k ** 1.2)
    dunst = lerp_color(farbe, himmel[-1], 0.55 * (1 - k))
    fill(linear_gradient(0, basis - 40, 0, basis + 90, [farbe, dunst]))
    begin_shape()
    vertex(-20, height + 20)
    for x in range(-20, int(width) + 21, 2):
        n = noise(x * 0.008 * (1 + k), i * 7.3) - 0.5
        fein = noise(x * 0.05, i * 3.1 + 50) - 0.5
        vertex(x, basis - n * 150 * unruhe * (0.5 + 0.5 * k) - fein * 14 * unruhe)
    vertex(width + 20, height + 20)
    end_shape(CLOSE)
