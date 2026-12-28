// Kotlin: Strömung mit Buntstift
// Gleichmäßig verteilte Strömungslinien (flow2), gezeichnet mit einem Buntstift-Pinsel (brush) aus gȧrt.
import dev.oblac.gart.*
import dev.oblac.gart.brush.Brushes
import dev.oblac.gart.brush.drawBrush
import dev.oblac.gart.flow2.VectorField
import dev.oblac.gart.flow2.streamlines
import dev.oblac.gart.noise.OpenSimplexNoise
import kotlin.random.Random
import org.jetbrains.skia.BlendMode
import plotart.*

fun main() {
    val abstand = param("Abstand", 14f, 7f, 40f)
    val massstab = param("Maßstab", 420f, 120f, 1200f)
    val drehung = param("Drehung", 3.2f, 0.5f, 8f)
    val stift = param("Stift", "colorPencil", listOf("colorPencil", "pencil2B", "pen", "crayon", "charcoal"))
    val farben = listOf(colorParam("Farbe 1", "#23395b"), colorParam("Farbe 2", "#b5483a"), colorParam("Farbe 3", "#d99a2b"))

    val gart = Gart.of("stiftlinien", 900, 900)
    val g = gart.gartvas()
    g.canvas.clear(0xFFF7F3EA.toInt())
    val rauschen = OpenSimplexNoise(seed)
    val feld = VectorField.angles { x, y -> rauschen.random2D(x / massstab, y / massstab) * drehung }
    val linien = feld.streamlines(gart.d, Random, dSep = abstand, step = 2f, minLength = 40f)
    for (linie in linien) {
        val ort = linie.points[linie.points.size / 2]
        // die Farbe folgt einem zweiten, ruhigeren Rauschen und bildet so Flächen
        val t = (rauschen.random2D(ort.x / 500f + 90f, ort.y / 500f) + 1f) / 2f
        val farbe = farben[(t * farben.size).toInt().coerceIn(0, farben.size - 1)]
        g.canvas.drawBrush(linie.points, Brushes.of(stift), farbe, size = 3f, rnd = Random, blend = BlendMode.MULTIPLY)
    }
    println("Linien: ${linien.size}")
    gart.window().showImage(g)
}
