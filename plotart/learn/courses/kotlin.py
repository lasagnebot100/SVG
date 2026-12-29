"""Kurs: Kotlin mit gȧrt. Braucht am Computer Java; das Studio richtet den Rest ein."""
from ..model import Course

COURSE = Course("kotlin-grundlagen", "Kotlin: zeichnen mit gȧrt", "kotlin", 2, "Eine moderne Sprache mit klaren Typen und schneller Grafik. Gut, wenn du Java kennst.",
                goal="Du zeichnest mit Skia, schreibst eigene Funktionen und nutzt Regler und Zufall.", order=80)

HEAD = '''fun main() {
    val gart = Gart.of("uebung", 800, 800)
    val g = gart.gartvas()
    val c = g.canvas
    c.clear(0xFFF6F3EC.toInt())
'''
END = '''    gart.window().showImage(g)
}
'''

COURSE.lesson("start", "Leinwand und Kreis", "val, drawCircle", """
`fun main()` ist der Start. `val` legt einen festen Wert an, `var` einen veränderlichen. Den Typ erkennt Kotlin selbst.
Kommazahlen für die Grafik enden mit `f`, zum Beispiel `400f`. `fillOf(farbe)` füllt, `strokeOf(farbe, 2f)` zeichnet nur die Kontur.
Farben sind Zahlen: `0xFF1F5FBF.toInt()` ist deckendes Blau. Die ersten beiden Stellen `FF` sind die Deckkraft.
""", HEAD + '''    c.drawCircle(400f, 400f, 200f, fillOf(0xFF1F5FBF.toInt()))
''' + END, "Zeichne einen zweiten Kreis als Kontur und mach die Größe mit einem Regler einstellbar.",
"val radius = param(\"Größe\", 200f, 20f, 390f) und strokeOf(0xFFE63946.toInt(), 6f)", HEAD + '''    val radius = param("Größe", 200f, 20f, 380f)
    c.drawCircle(400f, 400f, radius, fillOf(0xFF1F5FBF.toInt()))
    c.drawCircle(400f, 400f, radius + 15f, strokeOf(0xFFE63946.toInt(), 6f))
''' + END, [("Ein Bild ist da", lambda k: k.drawn()), ("Ein Regler", lambda k: k.params() >= 1), ("Eine Kontur", lambda k: k.code(r"strokeOf\("))])

COURSE.lesson("wiederholen", "Wiederholen und Zufall", "repeat, for, Random", """
`repeat(100) { … }` wiederholt etwas hundertmal. `for (x in 0 until 800 step 40)` zählt in Schritten.
`Random.nextFloat()` liefert eine Zahl zwischen 0 und 1 und folgt dem Seed. `listOf(…).random()` greift einen Eintrag heraus.
""", HEAD + '''    val farben = listOf(0xFF1F5FBF.toInt(), 0xFFE63946.toInt(), 0xFFF2A541.toInt())
    c.drawCircle(400f, 400f, 30f, fillOf(farben[0]))
''' + END, "Fülle die Leinwand mit einem Raster aus Kreisen in zufälliger Größe und Farbe.",
"for (y in 20 until 800 step 40) for (x in 20 until 800 step 40) c.drawCircle(x.toFloat(), y.toFloat(), 4f + Random.nextFloat() * 18f, fillOf(farben[Random.nextInt(3)]))", HEAD + '''    val farben = listOf(0xFF1F5FBF.toInt(), 0xFFE63946.toInt(), 0xFFF2A541.toInt())
    for (y in 20 until 800 step 40) {
        for (x in 20 until 800 step 40) {
            c.drawCircle(x.toFloat(), y.toFloat(), 4f + Random.nextFloat() * 18f, fillOf(farben[Random.nextInt(3)]))
        }
    }
''' + END, [("Zwei Schleifen", lambda k: k.count(r"\bfor\s*\(|\brepeat\s*\(|\.forEach\b") >= 2), ("Zufall", lambda k: k.code(r"Random\.|\.random\(")), ("Ein Bild ist da", lambda k: k.drawn())])

COURSE.lesson("funktionen", "Eigene Funktionen und Rekursion", "fun, drawLine", """
```
fun ast(c: Canvas, x: Float, y: Float, laenge: Float, winkel: Float) { … }
```
Hinter jedem Namen steht der Typ. Ruft sich die Funktion selbst auf, wächst ein Baum. Wichtig ist die Bedingung zum Aufhören.
`cos` und `sin` rechnen im Bogenmaß, `-PI / 2` zeigt nach oben. `PI.toFloat()` macht daraus die passende Zahl.
""", '''
fun ast(c: Canvas, x: Float, y: Float, laenge: Float, winkel: Float) {
    val x2 = x + cos(winkel) * laenge
    val y2 = y + sin(winkel) * laenge
    c.drawLine(x, y, x2, y2, strokeOf(0xFF2F3E2E.toInt(), laenge * 0.06f))
}

''' + HEAD + '''    ast(c, 400f, 780f, 190f, -PI.toFloat() / 2)
''' + END, "Lass den Ast sich selbst zweimal aufrufen, sodass ein Baum entsteht.",
"Vor dem Zeichnen: if (laenge < 6f) return. Danach ast(c, x2, y2, laenge * 0.75f, winkel - 0.45f) und dasselbe mit + 0.4f.", '''
fun ast(c: Canvas, x: Float, y: Float, laenge: Float, winkel: Float) {
    if (laenge < 7f) return
    val x2 = x + cos(winkel) * laenge
    val y2 = y + sin(winkel) * laenge
    c.drawLine(x, y, x2, y2, strokeOf(0xFF2F3E2E.toInt(), laenge * 0.06f))
    ast(c, x2, y2, laenge * (0.68f + Random.nextFloat() * 0.12f), winkel - 0.45f)
    ast(c, x2, y2, laenge * (0.68f + Random.nextFloat() * 0.12f), winkel + 0.4f)
}

''' + HEAD + '''    ast(c, 400f, 780f, 190f, -PI.toFloat() / 2)
''' + END, [("Die Funktion ruft sich zweimal selbst auf", lambda k: k.count(r"\bast\s*\(") >= 4), ("Eine Bedingung beendet sie", lambda k: k.code(r"\bif\s*\([^)]*(<|>)")), ("Ein Bild ist da", lambda k: k.drawn())])
