"""Ornament: Chladnische Klangfiguren"""
# Streut man Sand auf eine Metallplatte und bringt sie zum Klingen, sammelt er sich dort, wo die
# Platte ruht. Jeder Ton (n, m) hat sein eigenes Muster; die Animation wechselt durch vier Töne.
size(800, 800)
animation(frames=480, fps=30)

darstellung = param("Darstellung", "Sand", options=["Sand", "Linien"])
n = param("n", 3, 1, 12)
m = param("m", 7, 1, 12)
koerner = param("Körner", 7000, 1000, 15000)
pal = palette(param("Palette", "sonnenuntergang", options=palettes()))

if n == m:
    m = n + 1                              # gleiche Zahlen löschen einander aus
toene = [(n, m), (n + 1, m + 2), (n + 2, m + 1), (n, m + 3)]


def helligkeit(c):
    c = color(c)
    return 0.3 * c.r + 0.59 * c.g + 0.11 * c.b


# Sand in der Farbe, die sich am stärksten vom Grund abhebt
sand = max(pal, key=lambda c: abs(helligkeit(c) - helligkeit(pal[0])))
rand = 40
seite = width - 2 * rand
platte = ChladniSand(koerner, seite, seite, toene[0])
platte.step(60)


def draw():
    ton = toene[int(frame_count / 120) % 4]
    if frame_count % 120 == 0:
        platte.play(ton)
    background(pal[0])
    translate(rand, rand)
    if darstellung == "Linien":
        no_fill()
        stroke(sand)
        stroke_weight(3)
        for linie in contour_lines(chladni(200, 200, ton), 0, 0, 0, seite / 199):
            polyline(linie)
        return
    platte.step(param("Schritte je Bild", 2, 1, 6))
    no_stroke()
    fill(color(sand).alpha(0.8))
    for x, y in platte.grains:
        circle(x, y, 2.4)
