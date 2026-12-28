// Kotlin: Kreise mit Reglern
// param() erzeugt einen Regler, colorParam() eine Farbauswahl. Random folgt dem Seed im Studio.
// Ohne eigene import-Zeilen sind die wichtigsten Teile von gȧrt und Skia schon eingebunden.
fun main() {
    val anzahl = param("Anzahl", 90, 5, 400)
    val radius = param("Größe", 110f, 10f, 250f)
    val farbe = colorParam("Farbe", "#1f5fbf")

    val gart = Gart.of("kreise", 800, 800)
    val g = gart.gartvas()
    val c = g.canvas
    c.clear(0xFFF6F3EC.toInt())
    repeat(anzahl) {
        val x = Random.nextFloat() * 800f
        val y = Random.nextFloat() * 800f
        // nach unten hin werden die Kreise größer und dichter
        val r = radius * (y / 800f) * Random.nextFloat()
        c.drawCircle(x, y, r, fillOf(farbe.alpha(28)))
        c.drawCircle(x, y, r, strokeOf(farbe, 1.5f))
    }
    println("Kreise: $anzahl")
    gart.window().showImage(g)
}
