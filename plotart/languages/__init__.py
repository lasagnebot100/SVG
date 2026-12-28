"""Other languages in the Studio: Processing (.pde), p5.js (runs in the browser), R and Kotlin.

processing.py  run .pde sketches with an installed Processing
pde_convert.py convert simple Processing sketches to plotart Python
r.py           run R scripts with an installed R
kotlin.py      run Kotlin pieces (gȧrt, Skia) with an installed Java; Kotlin files in kotlin_src/
examples/      bundled examples: *.pde (Processing), *.js (p5.js), *.R, *.kt
"""
from __future__ import annotations

from pathlib import Path

EXAMPLES_DIR = Path(__file__).resolve().parent / "examples"


def list_examples(ext: str) -> list[dict]:
    """Bundled examples with this file extension: {"name", "title", "source"}; title = first // comment line."""
    out = []
    for path in sorted(EXAMPLES_DIR.glob(f"*{ext}")):
        src = path.read_text(encoding="utf-8")
        first = src.lstrip().splitlines()[0] if src.strip() else ""
        marker = "#" if ext.lower() == ".r" else "//"           # R comments start with "#"
        title = first[len(marker):].strip() if first.startswith(marker) else path.stem
        out.append({"name": path.stem, "title": title, "source": src})
    return out
