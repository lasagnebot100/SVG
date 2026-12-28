// Kotlin: Pendelwelle (Animation)
// show { c, d, f -> … } zeichnet Bild für Bild. f.frame zählt die Bilder; nach 120 Bildern schließt sich die Schleife.
import dev.oblac.gart.*
import dev.oblac.gart.gfx.fillOf
import dev.oblac.gart.gfx.strokeOf
import kotlin.math.*
import plotart.*

fun main() {
    val pendel = param("Pendel", 36, 6, 80)
    val ausschlag = param("Ausschlag", 260f, 40f, 360f)
    val spuren = param("Spuren", 10, 1, 24)
    val farbe = colorParam("Farbe", "#ffb347")

    val gart = Gart.of("pendelwelle", 800, 800, fps = 30)
    gart.window().show { c, d, f ->
        c.clear(0xFF10151F.toInt())
        for (i in 0 until pendel) {
            val y = 60f + i * (d.hf - 120f) / (pendel - 1)
            c.drawLine(d.cx - ausschlag, y, d.cx + ausschlag, y, strokeOf(0x18FFFFFF, 1f))
            for (s in spuren - 1 downTo 0) {
                // zwei Schwingungen mit 2 und 1 ganzen Runden je 120 Bilder: So passt Bild 120 zu Bild 0
                val t = 2 * PI.toFloat() * (f.frame - s * 1.2f) / 120f
                val x = d.cx + ausschlag * sin(2 * t + i * 0.24f) * cos(t - i * 0.11f)
                val kraft = 1f - s / spuren.toFloat()
                c.drawCircle(x, y, 2f + 6f * kraft, fillOf(farbe and 0xFFFFFF or ((255 * kraft * kraft).toInt() shl 24)))
            }
        }
    }
}
