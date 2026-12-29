"""Find and start the drawing programs of this computer. Only the programs listed here are ever started."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

NAMES = {"inkscape": "Inkscape", "illustrator": "Adobe Illustrator", "affinity": "Affinity"}

_WINDOWS = {
    "inkscape": ["{pf}/Inkscape/bin/inkscape.exe", "{home}/scoop/apps/inkscape/current/bin/inkscape.exe"],
    "illustrator": ["{pf}/Adobe/Adobe Illustrator */Support Files/Contents/Windows/Illustrator.exe"],
    "affinity": ["{pf}/Affinity/Affinity/Affinity.exe", "{pf}/Affinity/Designer 2/Designer.exe",
                 "{local}/Microsoft/WindowsApps/Affinity.exe", "{local}/Microsoft/WindowsApps/AffinityDesigner2.exe",
                 "{pf}/Affinity/Designer/Designer.exe"],
}
_MAC = {
    "inkscape": ["{apps}/Inkscape.app"],
    "illustrator": ["{apps}/Adobe Illustrator */Adobe Illustrator.app", "{apps}/Adobe Illustrator*.app"],
    "affinity": ["{apps}/Affinity.app", "{apps}/Affinity Designer 2.app", "{apps}/Affinity Designer.app"],
}


def _newest(pattern: str) -> Path | None:
    """The last match in alphabetical order: "Adobe Illustrator 2027" before "… 2026"."""
    p = Path(pattern)
    parts = p.parts[1:]
    try:
        hits = sorted(Path(p.anchor).glob(str(Path(*parts))))
    except (OSError, ValueError):
        return None
    hits = [h for h in hits if os.path.lexists(h)]
    return hits[-1] if hits else None


def find(name: str, platform: str | None = None) -> str | None:
    platform = platform or sys.platform
    home = str(Path.home())
    if platform == "win32":
        roots = [os.environ.get(k) for k in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)")]
        for pattern in _WINDOWS.get(name, []):
            for pf in dict.fromkeys(r for r in roots if r):
                hit = _newest(pattern.format(pf=pf, home=home, local=os.environ.get("LOCALAPPDATA", home)))
                if hit:
                    return str(hit)
    elif platform == "darwin":
        for pattern in _MAC.get(name, []):
            for apps in ("/Applications", home + "/Applications"):
                hit = _newest(pattern.format(apps=apps))
                if hit:
                    return str(hit)
    return shutil.which("inkscape") if name == "inkscape" else None


def available() -> list[dict]:
    return [{"key": k, "name": n, "found": find(k) is not None} for k, n in NAMES.items()]


def start(name: str, file: Path) -> bool:
    """Opens the file in the program. False if the program is not there or does not start."""
    exe = find(name)
    if exe is None:
        return False
    cmd = ["open", "-a", exe, str(file)] if exe.endswith(".app") else [exe, str(file)]
    try:
        subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return False
    return True


def reveal(file: Path) -> bool:
    """Shows the file in Explorer, Finder or the file manager."""
    if sys.platform == "win32":
        cmd = ["explorer", f"/select,{file}"]
    elif sys.platform == "darwin":
        cmd = ["open", "-R", str(file)]
    elif shutil.which("xdg-open"):
        cmd = ["xdg-open", str(file.parent)]
    else:
        return False
    try:
        subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return False
    return True
