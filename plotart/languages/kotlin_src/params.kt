// plotart: replaces io/params.kt of gȧrt (BSD 2-Clause, see GART-LICENSE). The knobs become sliders in the Studio.
package dev.oblac.gart.io

import plotart.Studio

fun pi(k: String, d: Int): Int = if (k == "seed") Studio.seed.toInt() else Studio.number(k, "int", d).toInt()
fun pl(k: String, d: Long): Long = if (k == "seed") Studio.seed else Studio.number(k, "int", d).toLong()
fun pf(k: String, d: Float): Float = Studio.number(k, "float", d).toFloat()
fun ps(k: String, d: String): String = Studio.text(k, d)
fun pi(k: String, d: Int, range: IntRange): Int =
    if (k == "seed") Studio.seed.toInt().coerceIn(range) else Studio.number(k, "int", d, range.first, range.last).toInt()
fun pf(k: String, d: Float, range: ClosedFloatingPointRange<Float>): Float =
    Studio.number(k, "float", d, range.start, range.endInclusive).toFloat()
