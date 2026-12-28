// Kotlin: Marmorpapier (gekämmt)
// Farbtropfen verdrängen einander, dann ziehen Kämme durch das Bad. Berechnet mit dem Paket marbling von gȧrt.
import dev.oblac.gart.*
import dev.oblac.gart.angle.Degrees
import dev.oblac.gart.marbling.Marbling
import kotlin.random.Random
import plotart.*

fun main() {
    val tropfen = param("Tropfen", 130, 20, 300)
    val zug = param("Kamm-Zug", 90f, 0f, 220f)
    val zinken = param("Zinken-Abstand", 70f, 25f, 200f)
    val wirbel = param("Wirbel", 2, 0, 6)
    val farben = listOf("Farbe 1" to "#16324f", "Farbe 2" to "#c8553d", "Farbe 3" to "#f2c078", "Farbe 4" to "#f4ede0")
        .map { (name, wert) -> colorParam(name, wert) }

    val gart = Gart.of("marmorpapier", 900, 900)
    val g = gart.gartvas()
    val bad = Marbling(farben.last())
    repeat(tropfen) { i ->
        bad.drop(Random.nextFloat() * 900f, Random.nextFloat() * 900f, 30f + Random.nextFloat() * 45f, farben[i % farben.size])
    }
    val reihen = (1100 / zinken).toInt()
    if (zug > 0f) {
        bad.comb(450f, 450f, Degrees(90f), zug, 14f, reihen, zinken)
        bad.comb(450f, 450f, Degrees(270f), zug, 14f, reihen, zinken * 1.03f)
        bad.comb(450f, 450f, Degrees(0f), zug * 0.7f, 10f, reihen * 2, zinken / 2)
    }
    repeat(wirbel) {
        bad.whirl(150f + Random.nextFloat() * 600f, 150f + Random.nextFloat() * 600f, 60f, 160f, 40f)
    }
    bad.render(g, aa = 2)
    gart.saveImage(g)
}
