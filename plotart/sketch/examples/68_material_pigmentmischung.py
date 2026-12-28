"""Material: Farben mischen wie Malfarbe"""
# Ein Gewebe aus zwei Farbreihen. Wo sich ein senkrechtes und ein waagrechtes Band kreuzen,
# wird gemischt: als Licht (RGB), gleichmäßig fürs Auge (OKLab) oder als Pigment. Nur beim
# Pigment wird aus Blau und Gelb ein Grün, so wie im Malkasten.
size(800, 800)

mischung = param("Mischung", "pigment", options=[("pigment", "Pigment"), ("oklab", "OKLab"), ("rgb", "RGB")])
farbe1 = param("Farbe 1", "#1f5fbf")
farbe2 = param("Farbe 2", "#f5b700")
farbe3 = param("Farbe 3", "#d8322a")
baender = param("Bänder", 9, 3, 24)
unruhe = param("Unruhe", 0.55, 0.0, 0.9)

farben = [farbe1, farbe2, farbe3, "#f7f3ea"]
rand = 60


def reihe():
    """Bänder unterschiedlicher Breite: (Anfang, Breite, Farbe)."""
    breiten = [random(1 - unruhe, 1 + unruhe) for _ in range(baender)]
    faktor = (width - 2 * rand) / sum(breiten)
    pos, out, start = rand, [], random_int(0, 3)
    for i, b in enumerate(breiten):
        out.append((pos, b * faktor, farben[(start + i) % 4]))
        pos += b * faktor
    return out


background("#f7f3ea")
no_stroke()
spalten, zeilen = reihe(), reihe()
for x, b, f1 in spalten:
    for y, h, f2 in zeilen:
        fill(lerp_color(f1, f2, 0.5, mischung))
        rect(x + 1.5, y + 1.5, b - 3, h - 3)
        # Innen ein zweites Feld mit anderem Anteil: der Übergang wird sichtbar
        fill(lerp_color(f1, f2, 0.25, mischung))
        rect(x + b * 0.3, y + h * 0.3, b * 0.4, h * 0.4)
