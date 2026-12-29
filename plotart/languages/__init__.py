"""Other languages in the Studio: Processing (.pde), p5.js, TypeScript, Three.js and Hydra (run in the browser), R, Kotlin, OpenSCAD, openFrameworks.

processing.py  run .pde sketches with an installed Processing
pde_libs.py    find and install Processing libraries (packages in pde_imports.json)
pde_convert.py convert simple Processing sketches to plotart Python
r.py           run R scripts with an installed R
kotlin.py      run Kotlin pieces (gȧrt, Skia) with an installed Java; Kotlin files in kotlin_src/
scad.py        sliders of OpenSCAD models, compute them with an installed OpenSCAD
openframeworks.py  build C++ sketches with an installed openFrameworks; C++ parts in of_src/
desktop.py     commands of the desktop server for Processing, OpenSCAD and openFrameworks
examples/      bundled examples: *.pde (Processing), *.js (p5.js), *.hydra.js, *.R, *.kt, *.scad, *.cpp (openFrameworks),
               *.ts (TypeScript), *.three.js
"""
from __future__ import annotations

from pathlib import Path

EXAMPLES_DIR = Path(__file__).resolve().parent / "examples"


def list_examples(ext: str) -> list[dict]:
    """Bundled examples with this file extension: {"name", "title", "source"}; title = first // comment line."""
    out = []
    for path in sorted(EXAMPLES_DIR.glob(f"*{ext}")):
        if ext == ".js" and path.name.endswith((".hydra.js", ".three.js")):
            continue                                         # Hydra and Three.js, not p5.js
        src = path.read_text(encoding="utf-8")
        first = src.lstrip().splitlines()[0] if src.strip() else ""
        marker = "#" if ext.lower() == ".r" else "//"           # R comments start with "#"
        title = first[len(marker):].strip() if first.startswith(marker) else path.stem
        out.append({"name": path.name.removesuffix(ext), "title": title, "source": src})
    return out
