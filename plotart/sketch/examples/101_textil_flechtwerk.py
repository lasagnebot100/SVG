"""Textil: Flechtwerk"""
# Bänder laufen über- und untereinander. weave() sagt für jede Kreuzung, welcher Faden oben liegt.
# Angeregt von „Weave“ auf linjal.app, eigener Code. Reine Vektoren.
size(800, 800)

bindung = param("Bindung", "fischgrat", options=[("leinwand", "Leinwand"), ("koeper", "Köper"), ("fischgrat", "Fischgrat"),
                                                 ("korb", "Korb"), ("atlas", "Atlas")])
faeden = param("Fäden", 24, 6, 60)
breite = param("Bandbreite", 0.88, 0.4, 1.0)
fasern = param("Fasern", 5, 0, 10)
winkel = param("Drehung", 0, 0, 45)
pal = palette(param("Palette", "terrakotta", options=palettes()))
farben = sorted(pal, key=lambda c: sum(color(c).rgba[:3]))
background(farben[0])
s = 800 / faeden
n = faeden + 2 * int(faeden * 0.22 + 1)           # Überstand für die Drehung
translate(400, 400)
rotate(radians(winkel))
translate(-n * s / 2, -n * s / 2)
plan = weave(n, n, bindung)
stroke_cap(PROJECT)


def band(fest, von, bis, senkrecht, ton):
    """Ein sichtbares Stück Band: Es taucht an beiden Enden unter den Nachbarn."""
    b = s * breite
    lang = bis - von
    laeufe = [(0, darker(ton, 0.35)), (0.12, ton), (0.5, lighter(ton, 0.16)), (0.88, ton), (1, darker(ton, 0.35))]
    a = fest + (s - b) / 2
    no_stroke()
    if senkrecht:
        fill(linear_gradient(a, von, a, bis, laeufe))
        rect(a, von, b, lang)
    else:
        fill(linear_gradient(von, a, bis, a, laeufe))
        rect(von, a, lang, b)
    stroke(color(darker(ton, 0.4)).alpha(0.35))
    stroke_weight(max(0.4, s * 0.03))
    for k in range(fasern):
        q = a + b * (k + 1) / (fasern + 1) + random(-0.02, 0.02) * b
        if senkrecht:
            line(q, von + 1, q, bis - 1)
        else:
            line(von + 1, q, bis - 1, q)


def darker(c, k):
    return lerp_color(c, "#000000", k)


def lighter(c, k):
    return lerp_color(c, "#ffffff", k)


kette = [lerp_color(farben[-1], farben[-2], random(0, 0.35)) for _ in range(n)]
schuss = [lerp_color(farben[len(farben) // 2], farben[-2], random(0, 0.35)) for _ in range(n)]
for i in range(n):
    for senkrecht in (True, False):
        k = 0
        while k < n:
            oben = plan[k][i] if senkrecht else not plan[i][k]
            if not oben:
                k += 1
                continue
            m = k
            while m < n and (plan[m][i] if senkrecht else not plan[i][m]):
                m += 1
            rand = s * (1 - breite) / 2
            band(i * s, k * s - rand, m * s + rand, senkrecht, (kette if senkrecht else schuss)[i])
            k = m
