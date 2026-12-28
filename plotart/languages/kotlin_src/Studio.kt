// plotart for Kotlin: sliders and seed for the piece, and the collector for its pictures.
package plotart

import org.jetbrains.skia.Color
import org.jetbrains.skia.EncodedImageFormat
import org.jetbrains.skia.Image
import java.io.File

/** The seed chosen in the Studio. kotlin.random.Random and Math.random() already follow it. */
val seed: Long get() = Studio.seed

/** Sliders: param("Anzahl", 60, 5, 400) – also with decimals, true/false, text or a list to choose from. */
fun param(name: String, default: Int, min: Int? = null, max: Int? = null, step: Int? = null): Int =
    Studio.number(name, "int", default, min, max, step).toInt()

fun param(name: String, default: Double, min: Double? = null, max: Double? = null, step: Double? = null): Double =
    Studio.number(name, "float", default, min, max, step).toDouble()

fun param(name: String, default: Float, min: Float? = null, max: Float? = null, step: Float? = null): Float =
    Studio.number(name, "float", default, min, max, step).toFloat()

fun param(name: String, default: Boolean): Boolean = Studio.value(name, "bool", default) == "true"
fun param(name: String, default: String, options: List<String>? = null): String = Studio.text(name, default, options)

/** Colour picker: colorParam("Farbe", "#1f5fbf") → colour as Int, as Skia and gȧrt expect it. */
fun colorParam(name: String, default: String): Int {
    val hex = Studio.value(name, "color", default).removePrefix("#")
    val rgb = hex.toIntOrNull(16) ?: throw IllegalArgumentException("Farbe \"$name\": \"#$hex\" ist kein Wert wie \"#1f5fbf\"")
    return Color.makeRGB(rgb shr 16 and 255, rgb shr 8 and 255, rgb and 255)
}

/** Used by the host (through reflection) and by the replaced parts of gȧrt. */
object Studio {
    @JvmField var seed = 1L
    @JvmField var out = File(".")
    @JvmField var wanted = 120
    @JvmField var deadline = Long.MAX_VALUE
    @JvmField var values: Map<String, String> = emptyMap()
    @JvmField var animation: (() -> Unit)? = null
    private val specs = LinkedHashMap<String, String>()
    private val stills = mutableListOf<ByteArray>()
    private var fps = 30
    private var count = 0
    private var firstTwo = arrayOfNulls<ByteArray>(2)
    private var film: List<Image>? = null

    internal fun value(name: String, kind: String, default: Any, min: Any? = null, max: Any? = null,
                       step: Any? = null, options: List<String>? = null): String {
        fun clean(x: Any?) = (x ?: "").toString().replace('\t', ' ').replace('\n', ' ')
        specs.getOrPut(name) {
            listOf(name, kind, default, min, max, step, options?.joinToString("\u001f")).joinToString("\t") { clean(it) }
        }
        return values[name] ?: default.toString()
    }

    internal fun number(name: String, kind: String, default: Number, min: Number? = null, max: Number? = null,
                        step: Number? = null): Number =
        value(name, kind, default, min, max, step).toDoubleOrNull() ?: default

    internal fun text(name: String, default: String, options: List<String>? = null): String =
        value(name, if (options != null) "choice" else if (Regex("#[0-9a-fA-F]{6}").matches(default)) "color" else "text",
              default, options = options)

    private fun png(image: Image): ByteArray =
        image.encodeToData(EncodedImageFormat.PNG)?.bytes ?: error("Das Bild konnte nicht als PNG gespeichert werden.")

    internal fun still(image: Image) {
        if (stills.size >= wanted) return
        val data = png(image)
        if (stills.none { it.contentEquals(data) }) stills.add(data)    // saved and shown: only one picture
    }

    internal fun movie(images: List<Image>, fps: Int) {
        film = images
        this.fps = fps
    }

    private fun file(i: Int) = File(out, "frame-%05d.png".format(i))
    internal fun frameCount() = count
    internal fun firstTwoEqual() = firstTwo[0].contentEquals(firstTwo[1])
    internal fun wantsFrame(): Boolean {
        if (count > 0 && count < wanted && System.nanoTime() > deadline) {
            println("Zeitgrenze erreicht: $count von $wanted Bildern gerendert.")
            return false
        }
        return count < wanted
    }

    internal fun frame(image: Image, fps: Int) {
        this.fps = fps
        val data = png(image)
        if (count < 2) firstTwo[count] = data
        count++
        file(count).writeBytes(data)
    }

    internal fun keepFirst() {
        file(2).delete()
        count = 1
    }

    /** After main(): draw the animation, otherwise the film, otherwise the still images. */
    fun finish() {
        animation?.invoke()
        val images = film
        if (count == 0 && images != null) for (image in images.take(wanted)) frame(image, fps)
        // a window that only shows a finished picture: keep all saved pictures instead of one
        if (count == 0 || (count == 1 && stills.size > 1)) stills.forEachIndexed { i, data -> file(i + 1).writeBytes(data) }
    }

    fun writeInfo() {
        File(out, "params.tsv").writeText(specs.values.joinToString("") { it + "\n" })
        File(out, "fps.txt").writeText(fps.toString())
    }
}
