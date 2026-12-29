"""Live: Bild aus cables wird Linie
Was cables oder TouchDesigner gerade zeigt, wird hier zu Schraffur. Jede Zeile ist eine einzige Linie, die im Dunkeln stärker ausschlägt; das Ergebnis lässt sich als SVG sichern oder mit dem Stift zeichnen.

Ohne Verbindung dient ein Beispielbild als Vorlage.
"""
# cables: Patch „5-bild-an-plotart“. TouchDesigner: ein TOP in den Eingang „Bild“ stecken.
# live_image() liefert das neueste Bild, egal von wem; live_image("cables") nur das aus cables.
size(800, 800)
animation(frames=240, fps=15)

zeilen = param("Zeilen", 74, 20, 140)
ausschlag = param("Ausschlag", 1.5, 0.2, 3.0)
frequenz = param("Frequenz", 1.0, 0.3, 3.0)
rand = param("Rand", 60, 0, 160)
tinte = param("Tinte", "#1c2b4a")


def draw():
    background("#f6f2e8")
    vorlage = live_image().cover(200, 200)
    no_fill()
    stroke(tinte)
    stroke_weight(1.3)
    feld = width - 2 * rand
    abstand = feld / zeilen
    for r in range(zeilen):
        v = (r + 0.5) / zeilen
        phase = 0.0
        punkte = []
        for i in range(301):
            u = i / 300
            dunkel = 1 - vorlage.brightness_at(u, v)
            phase += frequenz * (0.15 + 1.1 * dunkel)
            punkte.append((rand + u * feld, rand + v * feld + sin(phase) * dunkel * abstand * 0.5 * ausschlag))
        polyline(punkte)
