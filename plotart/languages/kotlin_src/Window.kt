// plotart: replaces Window.kt, GartView.kt, ActiveWindow.kt and Screen.kt of gȧrt (BSD 2-Clause, see GART-LICENSE).
// Same API, but no window opens: what a piece shows is rendered into frames for the Studio.
package dev.oblac.gart

import org.jetbrains.skia.Canvas
import org.jetbrains.skia.Color
import org.jetbrains.skia.Image
import plotart.Studio
import java.awt.event.MouseEvent

open class Window(
    val d: Dimension,
    val fps: Int,
    internal val printFps: Boolean,
    internal val fullScreen: Boolean = false
) {
    fun showImage(gartvas: Gartvas): WindowView = still(gartvas.snapshot())
    fun showImage(image: Image): WindowView = still(image)
    fun showImage(image: () -> Image): WindowView = show { c, _, _ -> c.drawImage(image(), 0f, 0f) }
    fun show(g: Gartvas): WindowView = show { c, _, _ -> g.snapshotTo(c) }

    private fun still(image: Image): WindowView {
        Studio.still(image)
        return WindowView(this) { c, _, _ -> c.drawImage(image, 0f, 0f) }
    }

    /** Rendered after main() has returned, like the real window that draws in the background. */
    open fun show(drawFrame: DrawFrame): WindowView {
        val view = WindowView(this, drawFrame)
        Studio.animation = { renderFrames(view) }
        return view
    }

    internal var closed = false
    internal val onCloseHandlers: MutableList<() -> Unit> = mutableListOf()
    protected open fun onClose() = onCloseHandlers.reversed().forEach { it() }

    fun close() {
        closed = true
    }

    private fun renderFrames(view: WindowView) {
        val g = Gartvas(d)
        val frames = StudioFrames(fps)
        view.frames = frames
        while (!closed && Studio.wantsFrame()) {
            frames.next()
            g.canvas.save()
            g.canvas.clear(Color.WHITE)
            view.drawFrame(g.canvas, d, frames)
            g.canvas.restoreToCount(1)
            Studio.frame(g.snapshot(), fps)
            // a piece that never asks for the time and draws the same picture again is a still image
            if (Studio.frameCount() == 2 && !frames.used && Studio.firstTwoEqual()) {
                Studio.keepFirst()
                break
            }
        }
        onClose()
    }
}

class WindowView(private val w: Window, internal var drawFrame: DrawFrame) {
    internal var frames: StudioFrames? = null

    /** Keyboard and mouse do not exist while rendering; the handlers are accepted and never called. */
    fun onKey(keyboardHandler: (Key) -> Unit): WindowView = this
    fun onMouse(mouseHandler: (MouseEvent) -> Unit): WindowView = this
    fun onMouseMotion(mouseMotionHandler: (MouseEvent) -> Unit): WindowView = this

    private var start = 0L
    fun skipTo(frame: Long) {
        start = frame
        frames?.frameNumber = frame
    }

    fun resetFrames() = skipTo(0)
    fun onClose(onClose: () -> Unit) {
        w.onCloseHandlers.add(onClose)
    }
}

/** Frame clock without real time: every frame is new, so the same seed always gives the same animation. */
internal class StudioFrames(override val fps: Int) : Frames {
    var used = false
    var frameNumber = 0L

    fun next() {
        frameNumber += 1
    }

    override val frameDurationNanos = 1_000_000_000L / fps
    override val frameDurationSeconds = 1f / fps
    override val frame: Long get() { used = true; return frameNumber }
    override val new: Boolean get() { used = true; return true }
    override val time: Long get() { used = true; return frameNumber * frameDurationNanos }
}

object KeyHandlers {
    val showKey: (Key) -> Unit = { println("Key: $it") }
}

/** A fixed screen size, so that full-screen pieces look the same on every computer. */
object Screen {
    fun resolution(): Dimension = Dimension(1920, 1080)
    fun dimension(): Dimension = resolution()
}
