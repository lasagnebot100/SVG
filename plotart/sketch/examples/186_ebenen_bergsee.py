"""Ebenen – Bergsee
Vier Ebenen: Himmel, Berge, Nebel und Wasser. Jede entsteht mit with layer("Name"): und lässt sich im Studio unter
„Ebenen“ ausblenden, sperren, umordnen und mischen, ohne den Code zu ändern.

Der Nebel ist eine Ebene mit halber Deckkraft und eigenem Weichzeichner: filter() wirkt innerhalb einer Ebene nur
auf diese. Das Wasser spiegelt die Berge mit dem Mischmodus „Multiplizieren“.
"""
size(900, 900)
spitzen = param("Bergketten", 4, 2, 7)
dunst = param("Dunst", 14, 0, 40)
farben = ["#f3d9c3", "#d9a79a", "#9c7189", "#5b4a72", "#2c2b4b"]
see = height * 0.68


def kette(k, spiegeln=False):
    """Umriss einer Bergkette, am See gespiegelt oder nicht."""
    anteil = k / max(1, spitzen - 1)
    grund, hoch = lerp(height * 0.42, see - 30, anteil), lerp(230, 120, anteil)
    punkte = []
    for x in range(0, width + 1, 6):
        y = grund - hoch * (noise(x * 0.004 + k * 40, k * 7.3) - 0.35) - 26 * noise(x * 0.03, k * 3.1)
        y = min(y, see)
        punkte.append((x, 2 * see - y if spiegeln else y))
    return [(0, see)] + punkte + [(width, see)]


no_stroke()
with layer("Himmel"):
    background(linear_gradient(0, 0, 0, see, ["#35507a", "#c98f8e", "#f6dcb4"]))
    fill("#fff3d6")
    circle(width * 0.68, height * 0.27, 96)

with layer("Berge"):
    for k in range(spitzen):
        fill(color_ramp(farben, k / max(1, spitzen - 1), "oklab"))
        polygon(kette(k))

with layer("Wasser", blend="multiply"):
    fill("#c3cddd")
    rect(0, see, width, height - see)
    for k in range(spitzen):
        fill(color_ramp(farben, k / max(1, spitzen - 1), "oklab").alpha(0.55))
        polygon(kette(k, spiegeln=True))
    for i in range(70):
        y = see + (height - see) * random() ** 1.6
        x, w = random(width), random(20, 160) * (y - see) / 200 + 8
        stroke(255, 255, 255, 60)
        stroke_weight(1.5)
        line(x - w, y, x + w, y)

with layer("Nebel", opacity=0.55):
    no_stroke()
    fill("#ffffff")
    for i in range(26):
        ellipse(random(width), see - 20 + random_gaussian(0, 34), random(160, 420), random(8, 34))
    if dunst > 0:
        filter(BLUR, dunst)
