"""Stadt: Stadtplan von oben"""
# Blickhöhe 90 Grad macht aus der Stadt einen Schwarzplan: Häuser dunkel, Straßen hell, wie auf Plänen von Architekturbüros.
size(800, 1000)
stadt = City(param("Größe", 60, 20, 110), param("Straßen", "stern", options=["raster", "gewachsen", "stern"]),
             harbour=param("Hafen", 0.25, 0.0, 0.6), buildings={"park": param("Parks", 0.5, 0.0, 3.0)}, neon=0, traffic=0)
tinte, wasser, gruen, papier = param("Tinte", "#23252b"), "#a9c9d6", "#bccfa6", "#f5f1e7"
background(papier)
for teil in stadt.view(width, 800, angle=0, pitch=HALF_PI, margin=0.07, shading=0.6, detail=0):
    if teil.kind in ("dach", "schiff", "deck"):
        stroke(papier)
        stroke_weight(0.4)
        fill(tinte)
    elif teil.kind in ("wasser", "park", "boden", "baum"):
        no_stroke()
        fill({"wasser": wasser, "park": gruen, "boden": papier, "baum": lerp_color(gruen, "#4f7a48", 0.5)}[teil.kind])
    elif teil.kind == "welle":
        no_fill()
        stroke("#7fabbd")
        stroke_weight(0.8)
        polyline(teil.points)
        continue
    else:
        continue
    if teil.closed:
        polygon(teil.points)
name = random_choice(["Neu", "Alt", "Süd", "Hoch", "Stein", "Linden"]) + random_choice(["hafen", "brück", "werder", "münde", "stadt"])
fill(tinte)
no_stroke()
text_align(LEFT, BASELINE)
text_size(56)
text(name, 56, 870)
text_size(17)
text(f"Stadtplan · {len(stadt.solids)} Grundstücke · {len(stadt.streets)} Straßen", 58, 906)
stroke(tinte)
stroke_weight(2)
line(58, 930, 258, 930)
for k in range(5):
    line(58 + 50 * k, 924, 58 + 50 * k, 936)
