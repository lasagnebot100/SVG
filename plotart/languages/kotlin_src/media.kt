// plotart: replaces media.kt of gȧrt (BSD 2-Clause, see GART-LICENSE). Images and films go to the Studio, not to files.
package dev.oblac.gart

import org.jetbrains.skia.Canvas
import org.jetbrains.skia.Image
import plotart.Studio

internal fun saveImageToFile(gartvas: Gartvas, name: String) = saveImageToFile(gartvas.snapshot(), name)

fun saveImageToFile(canvas: Canvas, d: Dimension, name: String) {
    val gartvas = Gartvas(d)
    val bitmap = gartvas.createBitmap()
    canvas.readPixels(bitmap, 0, 0)
    gartvas.writeBitmap(bitmap)
    saveImageToFile(gartvas.snapshot(), name)
}

fun saveImageToFile(image: Image, name: String) = Studio.still(image)

enum class MovieFormat { MP4, GIF }

internal fun saveMovieToFile(movie: Movie, fps: Int, name: String) {
    val images = mutableListOf<Image>()
    movie.forEachFrame { _, image -> images.add(image) }
    Studio.movie(images, fps)
    movie.saved = true
}
