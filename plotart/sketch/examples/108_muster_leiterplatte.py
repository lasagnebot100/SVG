"""Muster: Leiterplatte"""
# Jede Bahn sucht sich ihren Weg zwischen den anderen, ohne eine zu berühren. Lichtpunkte laufen als Signale.
# Angeregt von „Circuit board“ auf linjal.app; eigener Code mit A*-Wegsuche. Nahtlose Schleife.
size(800, 800)
animation(frames=180, fps=30)

raster = param("Raster", 72, 24, 100)
chips = param("Chips", 6, 0, 14)
bahnen = param("Bahnen", 160, 5, 300)
signale = param("Signale", True)
platte = param("Platte", "#0c3b2e")
kupfer = param("Kupfer", "#d9b45b")
k = 800 / raster
plan = circuit_board(raster, raster, chips, bahnen)
start = [random() for _ in plan["traces"]]


def ort(p):
    return (p[0] + 0.5) * k, (p[1] + 0.5) * k


wege = [[ort(p) for p in w] for w in plan["traces"]]


def draw():
    background(platte)
    no_fill()
    stroke_join(ROUND)
    stroke_cap(ROUND)
    for weg in wege:
        stroke(lerp_color(platte, "#000000", 0.45))
        stroke_weight(k * 0.62)
        polyline(weg)
    for weg in wege:
        stroke(lerp_color(platte, kupfer, 0.75))
        stroke_weight(k * 0.26)
        polyline(weg)
    for p in plan["pads"]:
        x, y = ort(p)
        no_stroke()
        fill(kupfer)
        circle(x, y, k * 0.95)
        fill(lerp_color(platte, "#000000", 0.5))
        circle(x, y, k * 0.4)
    for nr, (x, y, b, h) in enumerate(plan["chips"]):
        fill("#15181c")
        stroke("#3a4047")
        stroke_weight(1.5)
        rect(x * k + 1, y * k + 1, (b + 1) * k - 2, (h + 1) * k - 2, k * 0.25)
        no_stroke()
        fill("#5a626b")
        circle((x + 0.9) * k, (y + 0.9) * k, k * 0.5)
        text_size(k * 1.05)
        text_font("monospace")
        text_align(CENTER, CENTER)
        text(f"U{nr + 1}", (x + (b + 1) / 2) * k, (y + (h + 1) / 2) * k)
    if signale:
        for weg, s in zip(wege, start):
            lage = ((t + s) % 1) * (len(weg) - 1)
            i = min(int(lage), len(weg) - 2)
            x, y = lerp(weg[i][0], weg[i + 1][0], lage - i), lerp(weg[i][1], weg[i + 1][1], lage - i)
            fill(color("#fff3c4").alpha(0.25))
            circle(x, y, k * 1.5)
            fill("#fff3c4")
            circle(x, y, k * 0.55)
