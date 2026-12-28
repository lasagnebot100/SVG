// plotart: long-running helper process. It keeps the Kotlin compiler warm, so that only the first run is slow.
//
// Protocol: one line on stdin = one job folder with
//   skizze.kt, job.txt (seed, frames, milliseconds until rendering has to stop), values.tsv (slider values)
// The answer is one line "fertig" on stdout; pictures, params.tsv, log.txt and error.txt are in the job folder.
package plotart.host

import org.jetbrains.kotlin.cli.common.ExitCode
import org.jetbrains.kotlin.cli.common.arguments.K2JVMCompilerArguments
import org.jetbrains.kotlin.cli.common.messages.CompilerMessageSeverity
import org.jetbrains.kotlin.cli.common.messages.CompilerMessageSourceLocation
import org.jetbrains.kotlin.cli.common.messages.MessageCollector
import org.jetbrains.kotlin.cli.jvm.K2JVMCompiler
import org.jetbrains.kotlin.config.Services
import java.io.File
import java.io.FileOutputStream
import java.io.PrintStream
import java.lang.reflect.InvocationTargetException
import java.lang.reflect.Modifier
import java.net.URLClassLoader
import java.util.concurrent.LinkedBlockingQueue
import kotlin.concurrent.thread
import kotlin.random.Random

private class Problem(message: String, val line: Int?) : Exception(message)

private class Errors : MessageCollector {
    var first: Problem? = null
    override fun clear() {}
    override fun hasErrors() = first != null
    override fun report(severity: CompilerMessageSeverity, message: String, location: CompilerMessageSourceLocation?) {
        if (severity.isError && (first == null || (first!!.line == null && location != null)))
            first = Problem(message, location?.line?.takeIf { it > 0 })
    }
}

private fun compile(source: File, target: File, classpath: String) {
    val errors = Errors()
    val args = K2JVMCompilerArguments().apply {
        freeArgs = listOf(source.path)
        destination = target.path
        this.classpath = classpath
        noStdlib = true
        noReflect = true
        contextParameters = true
        jvmTarget = "21"
    }
    val code = K2JVMCompiler().exec(errors, Services.EMPTY, args)
    errors.first?.let { throw it }
    if (code != ExitCode.OK) throw Problem("Der Kotlin-Compiler ist mit $code ausgestiegen.", null)
}

/** Stands in for Kotlin's default generator. It is installed once and only its inside changes: the JVM treats the
 *  field behind Random.Default as constant, so exchanging the object itself later on would have no reliable effect. */
private object SeededRandom : Random() {
    @Volatile var source: Random = Random(1)
    override fun nextBits(bitCount: Int) = source.nextBits(bitCount)
}

@Suppress("DEPRECATION")
private fun installSeededRandom() {
    val field = Random.Default::class.java.enclosingClass.getDeclaredField("defaultRandom")
    val unsafe = Class.forName("sun.misc.Unsafe").getDeclaredField("theUnsafe").apply { isAccessible = true }.get(null) as sun.misc.Unsafe
    unsafe.putObject(unsafe.staticFieldBase(field), unsafe.staticFieldOffset(field), SeededRandom)
}

/** The JVM's hidden random generators: without this, Random.nextInt() or shuffled() would ignore the seed. */
private fun seedEverything(seed: Long) {
    SeededRandom.source = Random(seed * 0x9E3779B97F4A7C15uL.toLong())         // seeds next to each other differ clearly
    Math.random()                                                              // creates the generator
    val holder = Class.forName("java.lang.Math\$RandomNumberGeneratorHolder").getDeclaredField("randomNumberGenerator")
    holder.isAccessible = true
    (holder.get(null) as java.util.Random).setSeed(seed)
    val shuffle = java.util.Collections::class.java.getDeclaredField("r")
    shuffle.isAccessible = true
    shuffle.set(null, java.util.Random(seed))
}

private fun mainClass(classes: File, loader: ClassLoader): Pair<Class<*>, java.lang.reflect.Method> {
    for (file in classes.walkTopDown().filter { it.name == "SkizzeKt.class" }) {
        val type = loader.loadClass(file.relativeTo(classes).path.removeSuffix(".class").replace(File.separatorChar, '.'))
        val method = type.declaredMethods.filter { it.name == "main" && Modifier.isStatic(it.modifiers) }
            .minByOrNull { it.parameterCount }
        if (method != null) return type to method
    }
    throw Problem("Es fehlt die Funktion main(): fun main() { … }", null)
}

private class Runner(private val gart: File, private val resources: File) {
    private var compiledSource: String? = null
    private var classes: File? = null                          // never File(""): since Java 25 that is the current folder

    fun run(job: File) {
        val source = File(job, "skizze.kt")
        val text = source.readText()
        if (text != compiledSource) {                          // moving a slider needs no new compilation
            compiledSource = null
            val target = File(job.parentFile, "classes-" + job.name)
            compile(source, target, System.getProperty("java.class.path") + File.pathSeparator + gart.path)
            classes?.deleteRecursively()                       // only ever a folder "classes-…" that we made ourselves
            classes = target
            compiledSource = text
        }
        val compiled = classes!!
        val (seed, frames, limit) = File(job, "job.txt").readText().trim().split(' ').map { it.toLong() }
        val values = File(job, "values.tsv").readLines().filter { '\t' in it }.associate { it.substringBefore('\t') to it.substringAfter('\t') }
        // a fresh class loader per run: no state of the last run is left in gȧrt or in the piece
        URLClassLoader(arrayOf(compiled.toURI().toURL(), gart.toURI().toURL(), resources.toURI().toURL()), Runner::class.java.classLoader).use { loader ->
            Thread.currentThread().contextClassLoader = loader
            seedEverything(seed)
            val type = loader.loadClass("plotart.Studio")
            val studio = type.getField("INSTANCE").get(null)
            fun set(name: String, value: Any) = type.getField(name).set(null, value)
            set("seed", seed)
            set("out", job)
            set("wanted", frames.toInt())
            set("deadline", System.nanoTime() + limit * 1_000_000)
            set("values", values)
            try {
                val (_, main) = mainClass(compiled, loader)
                main.isAccessible = true
                if (main.parameterCount == 0) main.invoke(null) else main.invoke(null, emptyArray<String>())
                type.getMethod("finish").invoke(studio)
            } catch (e: InvocationTargetException) {
                val cause = generateSequence(e as Throwable) { it.cause }.first { it !is InvocationTargetException && it !is ExceptionInInitializerError }
                throw Problem(cause.toString(), cause.stackTrace.firstOrNull { it.fileName == "skizze.kt" }?.lineNumber)
            } finally {
                type.getMethod("writeInfo").invoke(studio)
            }
        }
    }
}

fun main(args: Array<String>) {
    val console = System.out
    val jobs = LinkedBlockingQueue<String>()
    thread(isDaemon = true) {
        for (line in System.`in`.bufferedReader().lineSequence()) jobs.put(line)
        Runtime.getRuntime().halt(0)                           // plotart is gone, even if a piece still loops
    }
    installSeededRandom()
    val runner = Runner(File(args[0]), File(args[1]))
    console.println("bereit")
    while (true) {
        val job = File(jobs.take())
        PrintStream(FileOutputStream(File(job, "log.txt")), true, "UTF-8").use { log ->
            System.setOut(log)
            System.setErr(log)
            try {
                runner.run(job)
            } catch (e: Throwable) {
                val line = (e as? Problem)?.line
                File(job, "error.txt").writeText("${line ?: ""}\n${if (e is Problem) e.message else e.toString()}")
            }
        }
        console.println("fertig")
    }
}
