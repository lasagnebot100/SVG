"""Plakat: Messgeräte"""
# Karten mit erfundenen Instrumenten in feinen Linien. Die Zahlen darunter stammen aus den Zeichnungen selbst.
# Angeregt von „Readouts“ auf linjal.app, eigener Code. Nahtlose Schleife.
size(800, 800)
animation(frames=240, fps=30)

spalten = param("Karten je Zeile", 3, 1, 4)
grund = param("Grund", "#101214")
linie = param("Linien", "#e9e6dc")
akzent = param("Akzent", "#ff9d2e")
gemischt = param("Farbige Karten", 0.2, 0.0, 1.0)
s = 800 / spalten
echos = [(random(0.1, 0.95), random(TWO_PI), random(0.6, 1.6)) for _ in range(16)]
sterne = [(random_gaussian(0, 0.42), random_gaussian(0, 0.42), random(0.4, 2)) for _ in range(60)]
bahnen = [(0.2 + 0.19 * i, random_int(1, 5 - i), random(TWO_PI), random(0.03, 0.07)) for i in range(4)]
F, A, G = linie, akzent, grund


def strich(c=None, w=1.0, a=1.0):
    no_fill()
    stroke(color(c or F).alpha(a))
    stroke_weight(w)


def punkt(x, y, d, c=None):
    no_stroke()
    fill(c or F)
    circle(x, y, d)


def radar(r):
    for q in (0.25, 0.5, 0.75, 1):
        strich(a=0.4 if q < 1 else 1)
        circle(0, 0, 2 * r * q)
    for i in range(72):
        a = i * PI / 36
        k = 0.92 if i % 6 == 0 else 0.96
        line(r * k * cos(a), r * k * sin(a), r * cos(a), r * sin(a))
    w = TWO_PI * t
    no_stroke()
    for i in range(14):
        fill(color(A).alpha(0.3 * (1 - i / 14)))
        arc(0, 0, 2 * r, 2 * r, w - (i + 1) * 0.06, w - i * 0.06 + 0.004, PIE)
    strich(A, 1.8)
    line(0, 0, r * cos(w), r * sin(w))
    zahl = 0
    for d, a, g in echos:
        alter = ((w - a) % TWO_PI) / TWO_PI
        zahl += alter < 0.134
        punkt(r * d * cos(a), r * d * sin(a), r * 0.045 * g * (1.6 - alter), A if alter < 0.134 else F)
    return "RADAR", f"ECHOS {len(echos)}", f"IM SEKTOR {zahl:02d}"


def globus(r):
    strich()
    circle(0, 0, 2 * r)
    kipp = 0.4
    for i in range(1, 9):
        b = PI * i / 9 - HALF_PI
        strich(a=0.55)
        polyline([(r * cos(b) * sin(l), r * (sin(b) * cos(kipp) - cos(b) * cos(l) * sin(kipp))) for l in [k * PI / 24 for k in range(49)]
                  if cos(b) * cos(l) * cos(kipp) + sin(b) * sin(kipp) > -0.02] or [(0, 0), (0, 0)])
    for i in range(12):
        l = PI * i / 6 + TWO_PI * t / 12
        weg = [(r * cos(b) * sin(l), r * (sin(b) * cos(kipp) - cos(b) * cos(l) * sin(kipp))) for b in [k * PI / 36 - HALF_PI for k in range(37)]
               if cos(b) * cos(l) * cos(kipp) + sin(b) * sin(kipp) > 0]
        if len(weg) > 1:
            polyline(weg)
    return "GLOBUS", "LÄNGEN 12", "BREITEN 8"


def umlauf(r):
    innen = 0
    for d, n, a, g in bahnen:
        strich(a=0.5)
        ellipse(0, 0, 2 * r * d * 1.15, 2 * r * d * 0.8)
        w = a + TWO_PI * n * t
        punkt(r * d * 1.15 * cos(w), r * d * 0.8 * sin(w), r * g * 2.6, A if d < 0.3 else F)
        innen += cos(w) > 0
    punkt(0, 0, r * 0.16)
    return "UMLAUF", f"KÖRPER {len(bahnen)}", f"RECHTS {innen}"


def phasen(r):
    m = r * 0.4
    voll = 0
    for i in range(20):
        x, y = (i % 5 - 2) * m, (i // 5 - 1.5) * m
        p = (i / 20 + t) % 1
        voll += abs(p - 0.5) < 0.05
        d = m * 0.38
        strich(A if abs(p - 0.5) < 0.05 else F, a=0.7)
        circle(x, y, 2 * d)
        k = cos(TWO_PI * p)
        seite = 1 if p < 0.5 else -1
        no_stroke()
        fill(A if abs(p - 0.5) < 0.05 else F)
        polygon([(x + seite * d * cos(a), y + d * sin(a)) for a in [j * PI / 16 - HALF_PI for j in range(17)]]
                + [(x + seite * k * d * cos(a), y + d * sin(a)) for a in [HALF_PI - j * PI / 16 for j in range(17)]])
    return "PHASEN", "TAGE 20", f"VOLL {voll}"


def karte(r):
    strich(a=0.5)
    circle(0, 0, 2 * r)
    line(-r, 0, r, 0)
    line(0, -r, 0, r)
    drin = [(x, y, g) for x, y, g in sterne if x * x + y * y < 0.92]
    hell = sorted(drin, key=lambda p: -p[2])[:7]
    strich(A, 1.1)
    if len(hell) > 2:
        for i, j in delaunay_edges([(x * r, y * r) for x, y, _ in hell])[:8]:
            line(hell[i][0] * r, hell[i][1] * r, hell[j][0] * r, hell[j][1] * r)
    for i, (x, y, g) in enumerate(drin):
        punkt(x * r, y * r, r * 0.022 * g * (1 + 0.4 * sin(TWO_PI * (t + i * 0.37))))
    return "STERNE", f"SICHTBAR {len(drin)}", f"HELL {len(hell)}"


def spur(r):
    spitze = 0
    for j in range(13):
        weg = []
        for i in range(61):
            u = i / 30 - 1
            h = exp(-6 * (u - 0.3 * sin(TWO_PI * t + j * 0.5)) ** 2) * (loop_noise(i * 0.16, j * 0.7, t) * 1.5)
            spitze = max(spitze, h)
            weg.append((u * r, (j - 5.5) * r * 0.14 - h * r * 0.36))
        no_stroke()
        fill(G)
        polygon(weg + [(r, weg[-1][1] + r * 0.14), (-r, weg[0][1] + r * 0.14)])
        strich(A if j == 6 else F, 1.8 if j == 6 else 1.1)
        polyline(weg)
    return "BEBEN", "SPUREN 13", f"SPITZE {spitze:.2f}"


def nadeln(r):
    weit = 0
    for i in range(9):
        for j in range(9):
            x, y = (i - 4) * r * 0.23, (j - 4) * r * 0.23
            a = TWO_PI * 1.5 * loop_noise(i * 0.22, j * 0.22, t)
            ab = abs(sin(a))
            weit += ab > 0.9
            strich(A if ab > 0.9 else F, 1.4)
            line(x - r * 0.09 * cos(a), y - r * 0.09 * sin(a), x + r * 0.09 * cos(a), y + r * 0.09 * sin(a))
    return "FELD", "NADELN 81", f"SENKRECHT {weit:02d}"


def zeiger(r):
    strich()
    arc(0, r * 0.25, 2 * r, 2 * r, PI, TWO_PI)
    wert = 0.5 + 0.38 * sin(TWO_PI * t) + 0.08 * sin(3 * TWO_PI * t)
    for i in range(51):
        a = PI + PI * i / 50
        k = 0.86 if i % 10 == 0 else 0.94
        strich(A if i > 40 else F, 1.6 if i % 10 == 0 else 0.8)
        line(r * k * cos(a), r * 0.25 + r * k * sin(a), r * cos(a), r * 0.25 + r * sin(a))
    a = PI + PI * wert
    strich(A, 2.4)
    line(0, r * 0.25, r * 0.8 * cos(a), r * 0.25 + r * 0.8 * sin(a))
    punkt(0, r * 0.25, r * 0.12)
    return "DRUCK", "SKALA 0–50", f"WERT {wert * 50:.1f}"


def blende(r):
    strich()
    circle(0, 0, 2 * r)
    q = 0.42 + 0.3 * sin(TWO_PI * t)
    for i in range(9):
        a = TWO_PI * i / 9
        line(r * q * cos(a), r * q * sin(a), r * cos(a + 1.05), r * sin(a + 1.05))
    strich(A, 1.8)
    polygon([(r * q * cos(TWO_PI * i / 9), r * q * sin(TWO_PI * i / 9)) for i in range(9)])
    return "BLENDE", "LAMELLEN 9", f"OFFEN {q * q * 100:.0f} %"


geraete = shuffle([radar, globus, umlauf, phasen, karte, spur, nadeln, zeiger, blende])
while len(geraete) < spalten * spalten:
    geraete += geraete[:spalten * spalten - len(geraete)]
bunt = [random() < gemischt for _ in range(spalten * spalten)]


def draw():
    global F, A, G
    background(grund)
    for i in range(spalten * spalten):
        F, A, G = (grund, lerp_color(akzent, grund, 0.25), linie) if bunt[i] else (linie, akzent, grund)
        with push():
            translate(i % spalten * s, i // spalten * s)
            no_stroke()
            fill(G)
            rect(s * 0.03, s * 0.03, s * 0.94, s * 0.94)
            strich(w=1.2)
            for x, y in ((0, 0), (1, 0), (0, 1), (1, 1)):
                px, py, ex, ey = s * (0.06 + 0.88 * x), s * (0.06 + 0.88 * y), s * 0.05 * (1 - 2 * x), s * 0.05 * (1 - 2 * y)
                polyline([(px + ex, py), (px, py), (px, py + ey)])
            with push():
                translate(s / 2, s * 0.5)
                titel, links, rechts = geraete[i](s * 0.29)
            no_stroke()
            text_font("monospace")
            text_size(s * 0.042)
            fill(F)
            text_align(LEFT, TOP)
            text(f"{i + 1:02d}  {titel}", s * 0.1, s * 0.09)
            text_align(LEFT, BOTTOM)
            text(links, s * 0.1, s * 0.92)
            fill(A)
            text_align(RIGHT, BOTTOM)
            text(rechts, s * 0.9, s * 0.92)
