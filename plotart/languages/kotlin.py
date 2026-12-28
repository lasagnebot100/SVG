"""Kotlin in plotart: run pieces written with gȧrt (https://github.com/igr/gart, BSD 2-Clause, see
kotlin_src/GART-LICENSE) or directly with Skia. Only a Java 21+ runtime has to be installed.

The first run sets everything up in a cache folder: the Kotlin compiler and Skia (Maven Central) and gȧrt's
fonts are downloaded with fixed versions and checksums, then gȧrt and a small helper program are compiled.
After that no internet is needed. The helper (kotlin_src/Host.kt) stays open between runs, so only the first run
waits for the compiler to start. Windows, films and saved images of a piece become frames for the Studio.
"""
from __future__ import annotations

import atexit
import glob
import hashlib
import json
import os
import platform
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from .processing import _png_size

SRC = Path(__file__).resolve().parent / "kotlin_src"
MAX_FRAMES = 600
MIN_JAVA = 21

MAVEN = "https://repo1.maven.org/maven2/"
KOTLIN, SKIKO, GART = "2.4.21", "0.158.0", "9e58a2208309b104f533d188cacd4f3177d33cca"
COMPILER_JARS = {
    f"org/jetbrains/kotlin/kotlin-compiler-embeddable/{KOTLIN}/kotlin-compiler-embeddable-{KOTLIN}.jar":
        "ef19419c765e7ac8404465fa026ca8fc4dbb8a822de0fc79aa53c8dce29f1d02",
    f"org/jetbrains/kotlin/kotlin-daemon-embeddable/{KOTLIN}/kotlin-daemon-embeddable-{KOTLIN}.jar":
        "7b3ef24674e5bcffcadfc4e43202ea314194939ecbcdd90a4770b2f1b04e0d07",
    f"org/jetbrains/kotlin/kotlin-script-runtime/{KOTLIN}/kotlin-script-runtime-{KOTLIN}.jar":
        "a658cf5902a1525a06c264a5e42b437e97a6679ddeef8ca641246f270cf6a013",
    f"org/jetbrains/kotlin/kotlin-stdlib/{KOTLIN}/kotlin-stdlib-{KOTLIN}.jar":
        "bd8250210584cb659847dce9cda660f8e9906e5def7fbebcea93dc6dcb6a88a3",
    "org/jetbrains/kotlin/kotlin-reflect/1.6.10/kotlin-reflect-1.6.10.jar":
        "3277ac102ae17aad10a55abec75ff5696c8d109790396434b496e75087854203",
    "org/jetbrains/kotlinx/kotlinx-coroutines-core-jvm/1.10.2/kotlinx-coroutines-core-jvm-1.10.2.jar":
        "5ca175b38df331fd64155b35cd8cae1251fa9ee369709b36d42e0a288ccce3fd",
    "org/jetbrains/annotations/23.0.0/annotations-23.0.0.jar":
        "7b0f19724082cbfcbc66e5abea2b9bc92cf08a1ea11e191933ed43801eb3cd05",
    f"org/jetbrains/skiko/skiko-awt/{SKIKO}/skiko-awt-{SKIKO}.jar":
        "724b38b41eaf586527bed1ea48d46dd6905eba6631f4fd81d1c2c707e4936c64",
}
SKIA_NATIVE = {
    "windows-x64": "002c3bc8f26ccca7041ab148fa2647d3d7e7f4639ac5260d37833d1d2ca89ac8",
    "windows-arm64": "23d21a1931b9fe8a43a92469933942c626cb4bea3d6f2859c40e3b040491219a",
    "macos-x64": "f6cff0f2da96f339acab2986550074b95467686d6071c9fe43413cad98fc2c67",
    "macos-arm64": "03ef59b95a6678149a469f4fcf0c0f365a3c8a59f9d44688e10d219f545d6756",
    "linux-x64": "2788d7e545f0d52786f5bb61730339f9f297a6d1aed5e8afcf34b7171ad02ac3",
    "linux-arm64": "a14ce5659b90d69d2f7361fc13a96db0a3a77537e484e779197178e7f2fed8d1",
}
FONT_URL = f"https://raw.githubusercontent.com/igr/gart/{GART}/gart/src/main/resources/fonts/"
FONTS = {
    "Alice-Regular": "0e356f25124d41667fce9b4bf421e97fbaaeb68f678d6be073ef7bb9bcf9ece9",
    "IBMPlexMono-Bold": "ca403c56931baef307d20ba64b69acb71abcad61f75e66414661d57484b690ec",
    "IBMPlexMono-Regular": "fe11304a5fe956d5744e9b6a246cc83d90425245e75a62230044966ca96a7f50",
    "JetBrainsMono-Bold": "40deaaa71dc6d71bf26b8ba80710246ba7bcea1af594740b974df4fd1ae7e204",
    "JetBrainsMono-Regular": "3c5fb9d71ef1e2363ba27503f0b80907b34138c31a09c99cb5355171c62bc810",
    "Literata-Regular": "7a3127b8aee7ac1f50419a45fd6c9dd19071060a7a6b31194a6b72446ff253b1",
    "NotoSans-Bold": "379bda1de5ceb6c81a6e0b7f8346d36e12b3202757fcba90a42dc5a7f8d5df38",
    "NotoSans-Regular": "fe8c022f48d8dd29f17b744d16f9346f4357e16f7d4f7be58b000ae7c291b614",
    "OdibeeSans-Regular": "987a98501277ad5082580df5d50c6a5d65c78150665da937864cad7df6d1945c",
    "RethinkSans-Regular": "62884bb184fd154c5cc9409a940d46a30a079cae8170621ba2e4c541c589a139",
    "SpaceMono-Bold": "1d36265a139d549efca59711072bbf67f39ae51ae1c94315f0bdc3bb77c8c0eb",
    "SpaceMono-Regular": "4c322514d265062aa3f7fbd81f5b79391ccb74268e6a20600061e0ce33234f41",
}

NO_WINDOW = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}


class KotlinError(RuntimeError):
    pass


# ---------------------------------------------------------------------------- finding Java
def _java_candidates() -> list[str]:
    exe = "java.exe" if sys.platform == "win32" else "java"
    homes: list[str] = []
    if sys.platform == "win32":
        user, local = os.path.expanduser("~"), os.environ.get("LOCALAPPDATA", "")
        scoop = os.environ.get("SCOOP") or os.path.join(user, "scoop")
        homes += glob.glob(os.path.join(scoop, "apps", "*", "current", "IDE", "jbr"))      # IntelliJ IDEA (scoop)
        homes += glob.glob(os.path.join(scoop, "apps", "*", "current", "jbr"))
        homes += glob.glob(os.path.join(scoop, "apps", "*", "current"))
        for base in {os.environ.get("ProgramFiles", r"C:\Program Files"), os.path.join(local, "Programs") if local else ""}:
            if base:
                for pattern in (r"Java\*", r"Eclipse Adoptium\*", r"Microsoft\jdk-*", r"Zulu\*", r"Amazon Corretto\*",
                                r"BellSoft\*", r"JetBrains\*\jbr", r"IntelliJ*\jbr", r"Android\Android Studio\jbr"):
                    homes += glob.glob(os.path.join(base, pattern))
    elif sys.platform == "darwin":
        homes += glob.glob("/Library/Java/JavaVirtualMachines/*/Contents/Home")
        homes += glob.glob("/Applications/*.app/Contents/jbr/Contents/Home")
        homes += glob.glob("/opt/homebrew/opt/openjdk*") + glob.glob("/usr/local/opt/openjdk*")
    else:
        homes += glob.glob("/usr/lib/jvm/*")
    homes += glob.glob(os.path.join(os.path.expanduser("~"), ".jdks", "*"))                # downloaded by IntelliJ
    return [p for p in (os.path.join(h, "bin", exe) for h in homes) if os.path.isfile(p)]


def _java_version(java: str) -> int:
    """Main version of a java program (0 = does not run). Asks the `release` file first, that is much faster."""
    try:
        text = (Path(java).resolve().parent.parent / "release").read_text(encoding="utf-8", errors="replace")
        m = re.search(r'JAVA_VERSION="(?:1\.)?(\d+)', text)
        if m:
            return int(m.group(1))
    except OSError:
        pass
    try:
        p = subprocess.run([java, "-version"], capture_output=True, timeout=20, **NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        return 0
    m = re.search(rb'version "(?:1\.)?(\d+)', p.stderr + p.stdout)
    return int(m.group(1)) if m else 0


def find_java() -> tuple[str | None, int]:
    """(path of java, version). Order: PLOTART_JAVA, JAVA_HOME, PATH, then installed ones, newest first.
    Without a new enough Java the path is None and the version that of the newest one found (0 = none)."""
    exe = "java.exe" if sys.platform == "win32" else "java"
    env = os.environ.get("PLOTART_JAVA")
    if env and os.path.isdir(env):
        env = os.path.join(env, "bin", exe)
    home = os.environ.get("JAVA_HOME")
    first = [env, os.path.join(home, "bin", exe) if home else None, shutil.which("java")]
    newest = 0
    for java in first:
        if java and os.path.isfile(java):
            version = _java_version(java)
            if version >= MIN_JAVA:
                return java, version
            newest = max(newest, version)
    found = sorted(((_java_version(j), j) for j in _java_candidates()), reverse=True)
    if found and found[0][0] >= MIN_JAVA:
        return found[0][1], found[0][0]
    return None, max([newest, *(v for v, _ in found)])


# ---------------------------------------------------------------------------- setup (once)
def cache_dir() -> Path:
    env = os.environ.get("PLOTART_KOTLIN_DIR")
    if env:
        return Path(env)
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Caches"
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    return base / "plotart" / "kotlin"


def _target() -> str:
    system = {"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")
    arm = platform.machine().lower() in ("arm64", "aarch64")
    return f"{system}-{'arm64' if arm else 'x64'}"


def _downloads() -> dict[str, tuple[str, str]]:
    """file in the cache folder → (address, SHA-256)."""
    files = {"lib/" + path.rsplit("/", 1)[1]: (MAVEN + path, sha) for path, sha in COMPILER_JARS.items()}
    native = f"skiko-awt-runtime-{_target()}"
    files[f"lib/{native}-{SKIKO}.jar"] = (f"{MAVEN}org/jetbrains/skiko/{native}/{SKIKO}/{native}-{SKIKO}.jar",
                                          SKIA_NATIVE[_target()])
    for name, sha in FONTS.items():
        files[f"res/fonts/{name}.ttf"] = (f"{FONT_URL}{name}.ttf", sha)
    return files


def _fetch(url: str, sha: str, target: Path, tries: int = 6):
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(f"{target.name}.{os.getpid()}.teil")
    try:
        for attempt in range(tries):
            try:
                digest = hashlib.sha256()
                with urllib.request.urlopen(url, timeout=60) as r, open(part, "wb") as f:
                    while chunk := r.read(1 << 18):
                        digest.update(chunk)
                        f.write(chunk)
                if digest.hexdigest() != sha:
                    raise KotlinError(f"Die Prüfsumme von {target.name} stimmt nicht. Die Datei wurde verworfen.")
                os.replace(part, target)
                return
            except OSError as exc:                      # includes URLError; 429 = too many requests, try again
                if attempt == tries - 1 or (isinstance(exc, urllib.error.HTTPError) and exc.code in (403, 404)):
                    raise KotlinError(f"{target.name} konnte nicht geladen werden ({exc}). "
                                      "Für die Einrichtung von Kotlin braucht es einmal Internet.") from exc
                time.sleep(3 * (attempt + 1))
    finally:
        part.unlink(missing_ok=True)


def _source_id() -> str:
    """Changes when our Kotlin files, gȧrt or the versions change – then the two jars are compiled again."""
    h = hashlib.sha256(f"{KOTLIN} {SKIKO}".encode())
    for p in sorted(SRC.iterdir()):
        if p.suffix in (".kt", ".zip"):
            h.update(p.name.encode() + p.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]


def _jars(cache: Path) -> tuple[Path, Path]:
    sid = _source_id()
    return cache / f"gart-{sid}.jar", cache / f"host-{sid}.jar"


def is_ready() -> bool:
    cache = cache_dir()
    return all((cache / f).is_file() for f in _downloads()) and all(j.is_file() for j in _jars(cache))


def _classpath(cache: Path) -> str:
    return os.pathsep.join(str(cache / f) for f in _downloads() if f.endswith(".jar"))


def _java_env() -> dict:
    # these variables make Java print a line on every start and are not meant for our helper
    return {k: v for k, v in os.environ.items() if k not in ("JAVA_TOOL_OPTIONS", "_JAVA_OPTIONS", "CLASSPATH")}


def _compile(java: str, cache: Path, files: list[Path], jar: Path):
    # java reads its long options from a file: Windows limits the length of a command
    tmp = jar.with_name(f"{jar.stem}.{os.getpid()}.jar")
    with tempfile.TemporaryDirectory(prefix="plotart_kt_") as folder:
        args = Path(folder, "args.txt")
        options = ["-no-stdlib", "-no-reflect", "-nowarn", "-jvm-target", "21", "-cp", _classpath(cache),
                   "-d", str(tmp), *map(str, files)]
        args.write_text("\n".join('"' + o.replace("\\", "\\\\").replace('"', '\\"') + '"' for o in options), encoding="utf-8")
        p = subprocess.run([java, "-Xmx1500m", "-Dfile.encoding=UTF-8", "-cp", _classpath(cache),
                            "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler", f"@{args}"],
                           capture_output=True, env=_java_env(), timeout=900, **NO_WINDOW)
    if p.returncode != 0 or not tmp.is_file():
        tmp.unlink(missing_ok=True)
        text = (p.stdout + p.stderr).decode("utf-8", errors="replace")
        raise KotlinError("gȧrt konnte nicht übersetzt werden:\n" + text[-1500:])
    os.replace(tmp, jar)


_setup_lock = threading.Lock()


def setup(java: str, report=lambda text: None) -> Path:
    """Download and compile what is missing → the cache folder. Fast when everything is there."""
    with _setup_lock:
        cache = cache_dir()
        missing = [(f, *src) for f, src in _downloads().items() if not (cache / f).is_file()]
        for i, (name, url, sha) in enumerate(missing, 1):
            report(f"lädt {i} von {len(missing)}: {name.rsplit('/', 1)[1]}")
            _fetch(url, sha, cache / name)
        gart, host = _jars(cache)
        if not gart.is_file():
            report("übersetzt gȧrt (dauert etwa eine Minute)")
            with tempfile.TemporaryDirectory(prefix="plotart_gart_") as folder:
                with zipfile.ZipFile(SRC / "gart-src.zip") as z:
                    z.extractall(folder)
                ours = [p for p in SRC.glob("*.kt") if p.name != "Host.kt"]
                _compile(java, cache, [Path(folder), *ours], gart)
        if not host.is_file():
            report("übersetzt das Hilfsprogramm")
            _compile(java, cache, [SRC / "Host.kt"], host)
        for old in cache.glob("*.jar"):                          # jars of earlier plotart versions
            if old not in (gart, host) and re.fullmatch(r"(gart|host)-[0-9a-f]{12}\.jar", old.name):
                try:
                    old.unlink()
                except OSError:
                    pass                                         # still open in another plotart (Windows)
        return cache


# ---------------------------------------------------------------------------- the helper process
class _Host:
    """One JVM for all runs of this plotart process. A run that takes too long ends it; the next one starts a new one."""

    def __init__(self):
        self.proc: subprocess.Popen | None = None
        self.lines: queue.Queue = queue.Queue()
        self.lock = threading.Lock()

    def _start(self, java: str, cache: Path, folder: Path):
        gart, host = _jars(cache)
        self.log = tempfile.TemporaryFile()
        self.proc = subprocess.Popen(
            [java, "-Djava.awt.headless=true", "-Dfile.encoding=UTF-8", "-Dstdin.encoding=UTF-8",
             "-XX:+IgnoreUnrecognizedVMOptions", "--sun-misc-unsafe-memory-access=allow",
             "--enable-native-access=ALL-UNNAMED",
             "--add-opens", "java.base/java.lang=ALL-UNNAMED", "--add-opens", "java.base/java.util=ALL-UNNAMED",
             "-cp", os.pathsep.join([str(host), _classpath(cache)]), "plotart.host.HostKt", str(gart), str(cache / "res")],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log, env=_java_env(),
            cwd=folder,                       # our own temporary folder, never the one the user works in
            **NO_WINDOW)
        self.lines = queue.Queue()
        threading.Thread(target=self._read, args=(self.proc, self.lines), daemon=True).start()
        if not self._wait("bereit", 60):
            self.log.seek(0)
            text = self.log.read().decode("utf-8", errors="replace").strip()
            self.stop()
            raise KotlinError("Das Kotlin-Hilfsprogramm startet nicht." + (f"\n{text[-1500:]}" if text else ""))

    @staticmethod
    def _read(proc, lines):
        for raw in iter(proc.stdout.readline, b""):
            lines.put(raw.decode("utf-8", errors="replace").strip())
        lines.put(None)

    def _wait(self, word: str, timeout: float) -> bool:
        end = time.monotonic() + timeout
        while True:
            try:
                line = self.lines.get(timeout=max(0.01, end - time.monotonic()))
            except queue.Empty:
                return False
            if line is None:
                return False
            if line == word:
                return True

    def run(self, java: str, cache: Path, job: Path, timeout: float) -> str:
        """→ "ok", "timeout" or "ended" (the piece ended the JVM, e.g. with exitProcess())."""
        if self.proc is None or self.proc.poll() is not None:
            self.stop()
            self._start(java, cache, job.parent)
        try:
            self.proc.stdin.write(f"{job}\n".encode("utf-8"))
            self.proc.stdin.flush()
        except OSError:
            self.stop()
            return "ended"
        if self._wait("fertig", timeout):
            return "ok"
        ended = self.proc.poll() is not None or self._closed()
        self.stop()
        return "ended" if ended else "timeout"

    def _closed(self) -> bool:
        try:
            self.proc.wait(0.2)
            return True
        except subprocess.TimeoutExpired:
            return False

    def stop(self):
        proc, self.proc = self.proc, None
        if proc is None:
            return
        if proc.poll() is None:
            proc.kill()
        proc.wait(10)
        for stream in (proc.stdin, proc.stdout, self.log):
            try:
                stream.close()
            except OSError:
                pass


_host = _Host()
_jobs: str | None = None                                         # folder for the runs of this process


@atexit.register
def shutdown():
    """End the helper process and remove its files."""
    global _jobs
    _host.stop()
    if _jobs is not None:
        shutil.rmtree(_jobs, ignore_errors=True)
        _jobs = None


# ---------------------------------------------------------------------------- running a piece
AUTO_IMPORTS = ("plotart.*", "dev.oblac.gart.*", "dev.oblac.gart.color.*", "dev.oblac.gart.gfx.*", "dev.oblac.gart.math.*",
                "dev.oblac.gart.noise.*", "dev.oblac.gart.angle.*", "dev.oblac.gart.brush.*", "dev.oblac.gart.flow2.*",
                "dev.oblac.gart.marbling.*", "dev.oblac.gart.smooth.*", "org.jetbrains.skia.*", "kotlin.math.*", "kotlin.random.Random")


def add_imports(source: str) -> str:
    """A piece without any import of gȧrt gets the usual ones. They go into an existing line, so that the line
    numbers in error messages stay right. Complete gȧrt pieces are not touched."""
    if re.search(r"^\s*import\s+dev\.oblac\.gart\b", source, re.M):
        return source
    line = "; ".join(f"import {name}" for name in AUTO_IMPORTS) + "; "
    m = re.search(r"^[ \t]*package[ \t]+[\w.`]+[ \t]*;?", source, re.M)
    if m:
        return source[:m.end()] + "; " + line + source[m.end():]
    # after leading comments and @file: annotations, in front of the first real code
    m = re.match(r"(?:\s+|//[^\n]*(?:\n|$)|/\*.*?\*/|@file:[^\n]*(?:\n|$))*", source, re.S)
    return source[:m.end()] + line + source[m.end():]


_progress = ""


def _report(text: str):
    global _progress
    _progress = text


def status() -> dict:
    """For the Studio: is everything there, and what is the first setup doing right now?"""
    java, version = find_java()
    if java is None:
        return {"ready": False, "message": _no_java(version)}
    if is_ready():
        return {"ready": True, "java": version, "message": "Kotlin rechnet …"}
    return {"ready": False, "java": version, "message": "Kotlin wird einmalig eingerichtet, das dauert ein paar Minuten: "
            + (_progress or "lädt rund 75 MB") + " …"}


def _no_java(found: int) -> str:
    have = f"Gefunden wurde nur Java {found}. " if found else ""
    return (f"Kotlin braucht Java {MIN_JAVA} oder neuer. {have}Installieren von https://adoptium.net oder den Pfad zu "
            "java in der Umgebungsvariable PLOTART_JAVA angeben.")


def run_kotlin(source: str, params: dict | None = None, seed: int = 1, frames: int | None = None,
               timeout: float = 120.0, report=_report) -> dict:
    """Run a Kotlin piece → {"frames": [png …], "width", "height", "fps", "log", "error", "params", "ms"}.
    Animations stop after `frames` pictures (default 120) or when the time runs out, with the pictures so far."""
    global _jobs
    java, version = find_java()
    if java is None:
        raise KotlinError(_no_java(version))
    from .r import _parse_specs
    frames = max(1, min(MAX_FRAMES, int(frames or 120)))
    values = {k: v for k, v in (params or {}).items() if not k.startswith("__")}
    with _host.lock:
        cache = setup(java, report)
        if _jobs is None:
            _jobs = tempfile.mkdtemp(prefix="plotart_kotlin_")
        job = Path(tempfile.mkdtemp(prefix="lauf_", dir=_jobs))
        try:
            (job / "skizze.kt").write_text(add_imports(source), encoding="utf-8", newline="\n")
            (job / "job.txt").write_text(f"{int(seed)} {frames} {int(timeout * 700)}", encoding="utf-8")
            lines = [f"{k}\t{json.dumps(v) if isinstance(v, bool) else v}" for k, v in values.items()]
            (job / "values.tsv").write_text("\n".join(re.sub(r"[\r\n]", " ", l) for l in lines), encoding="utf-8")
            t0 = time.perf_counter()
            state = _host.run(java, cache, job, timeout)
            ms = round((time.perf_counter() - t0) * 1000)
            log_file, error_file = job / "log.txt", job / "error.txt"
            log = log_file.read_text(encoding="utf-8", errors="replace") if log_file.exists() else ""
            result = {"frames": [], "width": None, "height": None, "fps": 30, "log": log.strip()[-20000:], "error": None,
                      "params": _parse_specs(job / "params.tsv"), "ms": ms}
            if state == "timeout":
                result["error"] = {"message": f"Abgebrochen: Das Programm lief länger als {timeout:g} s.", "line": None}
                return result
            if state == "ended":
                result["error"] = {"message": "Das Programm hat Java beendet (exitProcess() oder Absturz). "
                                              "Im Studio reicht es, main() normal enden zu lassen.", "line": None}
                return result
            if error_file.exists():
                line, _, message = error_file.read_text(encoding="utf-8", errors="replace").partition("\n")
                result["error"] = {"message": message.strip(), "line": int(line) if line.isdigit() else None}
            pngs = [p.read_bytes() for p in sorted(job.glob("frame-*.png"))]
            if pngs:
                result["frames"] = pngs
                result["width"], result["height"] = _png_size(pngs[0])
                result["fps"] = int((job / "fps.txt").read_text())
            elif result["error"] is None:
                result["error"] = {"message": "Das Programm hat kein Bild gezeigt oder gespeichert, "
                                              "z. B. mit gart.window().showImage(g).", "line": None}
            return result
        finally:
            shutil.rmtree(job, ignore_errors=True)
