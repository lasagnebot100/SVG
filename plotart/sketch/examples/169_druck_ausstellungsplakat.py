"""Druck: Ausstellungsplakat mit Beschnitt"""
# Ein Plakat in A3, dessen Formen über den Rand laufen. Beim Export „Druck-PDF“ (Bereich Export) kommen 3 mm Beschnitt und
# Schnittmarken dazu, damit nach dem Schneiden kein weißer Rand bleibt. Maße in mm.
size("A3")

titel = param("Titel", "FORMEN")
zeile = param("Zeile", "Ausstellung · 12. bis 30. März")
raster = param("Raster", 4, 2, 8)
pal = palette(param("Palette", "bauhaus", options=palettes()))

background(pal[0])
no_stroke()
k = width / raster
reihen = int((height - 95) / k)
oben = height - 95 - reihen * k
farben = pal[1:]
for j in range(-1, reihen):
    for i in range(raster):
        x, y = i * k, oben + j * k
        farbe, zweite = shuffle(farben)[:2] if len(farben) > 1 else (farben[0], pal[0])
        art = random_choice(["viertel", "kreis", "halb", "dreieck", "leer"], [5, 2, 3, 2, 1])
        if art == "leer":
            continue
        fill(farbe)
        rect(x, y, k + 0.2, k + 0.2)
        fill(zweite)
        if art == "kreis":
            circle(x + k / 2, y + k / 2, k * 0.72)
        elif art == "halb":
            arc(x + k / 2, y + k, k, k, PI, TWO_PI, PIE)
        elif art == "dreieck":
            triangle(x, y + k, x + k, y + k, x + (0 if random() < 0.5 else k), y)
        else:
            ex, ey, start = random_choice([(x, y, 0), (x + k, y, HALF_PI), (x + k, y + k, PI), (x, y + k, PI + HALF_PI)])
            arc(ex, ey, 2 * k, 2 * k, start, start + HALF_PI, PIE)

fill(pal[0])
rect(-5, height - 95, width + 10, 100)


def helligkeit(c):
    c = color(c)
    return 0.3 * c.r + 0.6 * c.g + 0.1 * c.b


fill(max(pal, key=lambda c: abs(helligkeit(c) - helligkeit(pal[0]))))       # gut lesbar auf dem Grund
text_font("sans-serif")
text_style(BOLD)
text_align(LEFT, BASELINE)
text_size(min(58, (width - 40) / max(1, len(titel)) / 0.72))
text(titel, 20, height - 42)
text_style(NORMAL)
text_size(10)
text(zeile, 21, height - 22)
