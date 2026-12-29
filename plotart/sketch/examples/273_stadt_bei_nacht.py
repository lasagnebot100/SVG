"""Stadt: Hafen bei Tag und Nacht"""
# Dieselbe Stadt als farbige Flächen: teil.tone ist die Helligkeit einer Fläche, bei Fenstern der Zufall, ob Licht brennt.
size(1000, 1000)

zeit = param("Tageszeit", "nacht", options=[("tag", "Tag"), ("abend", "Abend"), ("nacht", "Nacht")])
stadt = City(param("Größe", 60, 14, 80), param("Straßen", "stern", options=["raster", "gewachsen", "stern"]),
             height=param("Höhe", 11.0, 1.0, 20.0), harbour=param("Hafen", 0.3, 0.0, 0.6), neon=0.6,
             traffic=param("Verkehr", 0.7, 0.0, 1.0))
himmel, wasser, dunkel, waende, licht, gruen, boden = {
    "tag": (["#cfe6ee", "#f6efe0"], "#4f9dbd", "#46506b", ["#f2e3cd", "#e8b48c", "#dc8a6a", "#f7f2e8", "#a9c0c9"], "#7d9fb5", "#6fa267", "#d9d3c7"),
    "abend": (["#2d2a55", "#e9785a", "#ffc98a"], "#5a4a78", "#2b2347", ["#d9826b", "#b8627a", "#8c5a86", "#f0a878", "#6f5f94"], "#ffe2a0", "#5d6b57", "#6d5674"),
    "nacht": (["#05070f", "#16203d"], "#0d1c33", "#070a16", ["#27345a", "#2f2c54", "#1f3f57", "#3a3560", "#24405f"], "#ffd479", "#1f3d35", "#141b30"),
}[zeit]
no_stroke()
fill(linear_gradient(0, 0, 0, height, himmel))
rect(0, 0, width, height)
if zeit == "nacht":
    for _ in range(260):
        fill(color("#ffffff").alpha(random(0.1, 0.8)))
        circle(random(width), random(height * 0.6), random(0.6, 2.2))
farbe = waende[0]
for teil in stadt.view(width, height, angle=radians(param("Blickrichtung", 45, 0, 360)), pitch=radians(param("Blickhöhe", 34, 15, 80)),
                       shading=0.5, margin=0.03, zoom=param("Ausschnitt", 3.3, 1.0, 6.0)):
    if teil.kind in ("schatten", "ziegel"):
        continue
    if not teil.closed:
        no_fill()
        stroke_weight(2.2 if teil.kind == "neon" else 1)
        stroke({"neon": "#ff4f9a", "welle": lerp_color(wasser, "#ffffff", 0.3), "strasse": lerp_color(boden, licht, 0.5)}.get(teil.kind, dunkel))
        polyline(teil.points)
        if teil.kind == "neon" and zeit != "tag":     # Schein der Leuchtschrift
            stroke(color("#ff4f9a").alpha(0.2))
            stroke_weight(7)
            polyline(teil.points)
        continue
    no_stroke()
    if teil.kind == "fenster":
        an = teil.tone > {"tag": 2.0, "abend": 0.5, "nacht": 0.6}[zeit]
        fill(licht if an else lerp_color(farbe, dunkel, 0.6))
    elif teil.kind == "wand":
        farbe = random_choice(waende) if chance(0.14) else farbe
        fill(lerp_color(dunkel, farbe, 0.35 + 0.65 * teil.tone))
    elif teil.kind == "dach":
        fill(lerp_color(farbe, "#ffffff" if zeit != "nacht" else "#8fa3d9", 0.28 * teil.tone))
    elif teil.kind == "neon":
        fill(licht)
    elif teil.kind == "auto":
        fill(lerp_color(dunkel, licht if zeit != "tag" else "#c9543f", 0.3 + 0.6 * teil.tone))
    elif teil.kind in ("schiff", "deck"):
        fill(lerp_color(dunkel, "#c9543f" if teil.kind == "schiff" else "#d9c3a0", 0.25 + 0.6 * teil.tone * (0.5 if zeit == "nacht" else 1)))
    else:
        grund = {"wasser": wasser, "park": lerp_color(gruen, boden, 0.35), "baum": lerp_color(gruen, dunkel, 0.6 - 0.6 * teil.tone)}
        fill(grund.get(teil.kind, boden))
    polygon(teil.points)
