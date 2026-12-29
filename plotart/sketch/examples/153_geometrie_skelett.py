"""Geometrie: Skelett und Rippen"""
# Das Skelett ist die Linie genau in der Mitte einer Form. Der Abstand zum Rand ist überall bekannt, deshalb
# passen Kreise und Rippen genau hinein. Auch für den Plotter geeignet.
size(800, 800)

form = param("Form", "wesen", options=[("wesen", "Weiches Wesen"), ("wurzel", "Wurzel"), ("ring", "Form mit Loch")])
aeste = param("Weniger Äste", 1.7, 1.0, 8.0)
fuellung = param("Füllung", "rippen", options=[("rippen", "Rippen"), ("kreise", "Kreise"), ("linie", "Nur Skelett")])
pal = palette(param("Palette", "terrakotta", options=palettes()))
background(pal[0])


def klecks(cx, cy, radius, arme, tiefe, dreh=0.0):
    """Runde Form mit weichen Armen."""
    r = []
    versatz = random(100)
    for i in range(300):
        a = i * TWO_PI / 300
        k = 1 + tiefe * sin(arme * a + dreh) * (0.7 + 0.6 * noise(versatz + cos(a), sin(a) + 5))
        k += 0.35 * (noise(versatz + 2 * cos(a), 9 + 2 * sin(a)) - 0.5)
        r.append((cx + radius * k * cos(a), cy + radius * k * sin(a)))
    return r


if form == "wesen":
    ringe = [klecks(400, 400, 235, 7, 0.5, random(6))]
elif form == "wurzel":
    ringe = [klecks(400, 400, 215, 13, 0.62, random(6))]
else:
    ringe = [klecks(400, 400, 290, 5, 0.16), klecks(400, 400, 130, 3, 0.25)]
mitte = skeleton(ringe, 5, aeste)

fill(lerp_color(pal[0], pal[1], 0.2))
stroke(pal[1])
stroke_weight(2)
begin_shape()
for x, y in ringe[0]:
    vertex(x, y)
for loch in ringe[1:]:
    begin_contour()
    for x, y in loch:
        vertex(x, y)
    end_contour()
end_shape(CLOSE)

groesste = max(max(a[2], b[2]) for a, b in mitte)
no_fill()
if fuellung == "kreise":
    belegt = []
    for a, _ in sorted(mitte, key=lambda s: -s[0][2]):          # große zuerst, ohne Überlappung
        x, y, r = a
        if r > 3 and all(dist(x, y, u, v) > r + q - 1 for u, v, q in belegt):
            belegt.append((x, y, r))
    for x, y, r in belegt:
        stroke(color_ramp(pal[1:], r / groesste, "oklab"))
        for k in range(1, int(r / 5) + 1):
            stroke_weight(1.6)
            circle(x, y, 2 * (r - 2) * k / int(r / 5))
elif fuellung == "rippen":
    stroke_weight(1.6)
    for (x0, y0, r0), (x1, y1, r1) in mitte:
        d = dist(x0, y0, x1, y1)
        if d < 0.2 or max(r0, r1) > 0.7 * groesste:             # in der Mitte würden sich die Rippen kreuzen
            continue
        nx, ny = (y1 - y0) / d, (x0 - x1) / d
        r = (r0 + r1) / 2 * 0.86
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        stroke(color_ramp(pal[1:], r / groesste, "oklab"))
        line(x - nx * r, y - ny * r, x + nx * r, y + ny * r)
if fuellung == "rippen":                                       # dort sitzt stattdessen eine Spirale aus Kreisen
    x, y, r = max((a for a, _ in mitte), key=lambda a: a[2])
    stroke(pal[1])
    for k in range(1, 12):
        circle(x, y, 2 * r * 0.66 * k / 11)
stroke(lerp_color(pal[1], "#000000", 0.45))
stroke_weight(3)
for (x0, y0, r0), (x1, y1, r1) in mitte:
    line(x0, y0, x1, y1)
print("Dickste Stelle:", round(2 * groesste), "Pixel")
