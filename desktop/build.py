"""Baut den Installer der Windows-App: desktop/build/plotart-setup.exe

    pip install pefile
    python desktop/build.py

Läuft nur unter Windows und braucht das .NET SDK und Inno Setup 6; auf GitHub erledigt das .github/workflows/desktop.yml.
Was hineinkommt: plotart.exe (desktop/host), ein eigenes Python mit den Paketen aus requirements.txt und plotart selbst.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BUILD = HERE / "build"
APP = BUILD / "app"
PYTHON = "3.13.17"            # SpoutGL gibt es nur bis 3.13; das NuGet-Paket ist das offizielle Python von python.org
PYTHON_SHA256 = "dce409744b088f94c6e37ba41f8100c384c27e029e843237364c602d30d475e5"
WEBVIEW = "https://go.microsoft.com/fwlink/p/?LinkId=2124703"      # „Evergreen Bootstrapper“, für Computer ohne WebView2
RUNTIME = re.compile(r"(msvcp|vcruntime|concrt|vcomp|vccorlib)\d", re.I)       # gehört nicht zu Windows, muss also dabei sein


def run(*cmd, **kw):
    print(">", *cmd, flush=True)
    subprocess.run([str(c) for c in cmd], check=True, **kw)


def version() -> str:
    return re.search(r'__version__ = "([^"]+)"', (ROOT / "plotart/__init__.py").read_text(encoding="utf-8"))[1]


def python():
    """Python samt Paketen nach app/python."""
    data = urllib.request.urlopen(f"https://api.nuget.org/v3-flatcontainer/python/{PYTHON}/python.{PYTHON}.nupkg", timeout=120).read()
    if hashlib.sha256(data).hexdigest() != PYTHON_SHA256:
        raise SystemExit("Das Python-Paket hat eine andere Prüfsumme als erwartet")
    archive = BUILD / "python.zip"
    archive.write_bytes(data)
    home = APP / "python"
    with zipfile.ZipFile(archive) as z:
        for m in z.infolist():
            if m.filename.startswith("tools/") and not m.is_dir() and not m.filename.startswith(("tools/include/", "tools/libs/")):
                target = home / m.filename[len("tools/"):]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(z.read(m))
    exe = home / "python.exe"
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("PYTHON")} | {"PYTHONNOUSERSITE": "1"}
    pip = [exe, "-m", "pip", "install", "--no-compile", "--disable-pip-version-check", "--no-warn-script-location"]
    run(*pip, "--no-deps", "--require-hashes", "--only-binary", ":all:", "-r", HERE / "requirements.txt", env=env)
    run(*pip, "--no-deps", ROOT, env=env)
    run(exe, "-m", "pip", "check", env=env)                      # fehlt ein Paket, das ein anderes braucht?
    shutil.rmtree(home / "Scripts", ignore_errors=True)          # Startdateien mit dem Pfad dieses Rechners
    return exe, env


def runtime_dlls(home: Path):
    """Die C++-Laufzeit ist kein Teil von Windows. Auf dem Bau-Rechner ist sie installiert, fehlt sie also hier, merkt es sonst niemand."""
    import pefile
    program_files = [Path(os.environ[k]) for k in ("ProgramFiles", "ProgramFiles(x86)") if k in os.environ]
    found = sorted(p for base in program_files
                   for p in base.glob("Microsoft Visual Studio/*/*/VC/Redist/MSVC/*/x64/Microsoft.VC*.CRT/msvcp140*.dll"))
    for p in found:                                              # die neueste Fassung bleibt stehen
        shutil.copy2(p, home / p.name)
    have = {p.name.lower() for p in home.rglob("*.dll")}
    missing: dict[str, set[str]] = {}
    for p in [*home.rglob("*.pyd"), *home.rglob("*.dll")]:
        pe = pefile.PE(str(p), fast_load=True)
        pe.parse_data_directories([pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
        for entry in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []):
            name = entry.dll.decode().lower()
            if RUNTIME.match(name) and name not in have:
                missing.setdefault(name, set()).add(p.name)
        pe.close()
    if missing:
        raise SystemExit(f"Diese DLLs fehlen im Paket: {missing}")
    print("C++-Laufzeit vollständig:", ", ".join(sorted(n for n in have if RUNTIME.match(n))))


def iscc() -> str:
    for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles")):
        if base and (Path(base) / "Inno Setup 6/ISCC.exe").is_file():
            return str(Path(base) / "Inno Setup 6/ISCC.exe")
    raise SystemExit("Inno Setup 6 fehlt: https://jrsoftware.org/isdl.php")


def main():
    if sys.platform != "win32":
        raise SystemExit("Der Installer lässt sich nur unter Windows bauen")
    compiler = iscc()
    shutil.rmtree(BUILD, ignore_errors=True)
    APP.mkdir(parents=True)
    exe, env = python()
    runtime_dlls(exe.parent)
    run("dotnet", "build", HERE / "host", "-c", "Release", "-o", BUILD / "host", f"-p:Version={version()}")
    for p in (BUILD / "host").rglob("*"):
        rel = p.relative_to(BUILD / "host")
        if p.is_file() and p.suffix in (".exe", ".dll", ".config") and "Wpf" not in p.name and not (rel.parts[0] == "runtimes" and rel.parts[1] != "win-x64"):
            (APP / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, APP / rel)
    # .pyc mit Prüfart „unchecked“: gilt unabhängig von der Uhrzeit, die der Installer den Dateien gibt
    run(exe, "-m", "compileall", "-q", "-j", "0", "--invalidation-mode", "unchecked-hash", exe.parent / "Lib", env=env)
    (BUILD / "webview2.exe").write_bytes(urllib.request.urlopen(WEBVIEW, timeout=120).read())
    run(compiler, "/Qp", f"/DVersion={version()}", HERE / "plotart.iss")
    setup = BUILD / "plotart-setup.exe"
    print(f"✓ {setup} ({setup.stat().st_size / 1e6:.0f} MB)")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
