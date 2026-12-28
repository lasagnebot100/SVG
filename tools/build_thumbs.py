"""Vorschaubilder für die Beispiel-Galerie im Studio (plotart/static/thumbs/*.webp).

    python tools/build_thumbs.py               # nur fehlende Bilder
    python tools/build_thumbs.py 146 147       # diese Beispiele neu
    python tools/build_thumbs.py --alle        # alle neu

Animationen zeigen ein Bild aus der ersten Hälfte. Fehlt ein Bild, rechnet das Studio die Vorschau selbst,
sobald die Kachel sichtbar wird; der Lauf ist nach neuen Beispielen also sinnvoll, aber nicht zwingend.
Braucht Pillow und numpy (und moderngl/wgpu für Shader- und GPU-Beispiele).
"""
from __future__ import annotations

import argparse
import io
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
EXAMPLES = ROOT / "plotart" / "sketch" / "examples"
OUT = ROOT / "plotart" / "static" / "thumbs"
SIZE = 320                 # lange Seite in Pixeln
FRAME = 60                 # höchstens bis zu diesem Bild vorspulen …
BUDGET = 25.0              # … oder so viele Sekunden lang


def render(path: Path) -> Path:
    from PIL import Image

    from plotart.sketch.animation import Animation
    from plotart.sketch.export import make_canvas

    anim = Animation(path.read_text(encoding="utf-8"), seed=1)
    if anim.error:
        raise RuntimeError(anim.error["message"])
    canvas = make_canvas(anim.sk, SIZE / max(anim.width, anim.height), "pillow")
    # Mausbewegung vortäuschen, sonst bleiben interaktive Skizzen leer
    target, start = min(anim.total - 1, FRAME) if anim.animated else 0, time.monotonic()
    while True:
        if anim.animated:
            k = anim.frame / 12
            from math import cos, sin
            anim.set_input({"mouse_x": anim.width * (0.5 + 0.3 * cos(k)), "mouse_y": anim.height * (0.5 + 0.3 * sin(2 * k)),
                            "mouse_is_pressed": True, "mouse_button": "left"})
        fr = anim.next_frame()
        if fr is None:
            break
        if fr.error:
            raise RuntimeError(fr.error["message"])
        if fr.clears:
            canvas.clear()
        canvas.draw(fr.items)
        if fr.index >= target or time.monotonic() - start > BUDGET:
            break
    img = canvas.image()
    if isinstance(img, (bytes, bytearray)):
        img = Image.open(io.BytesIO(img))
    paper = Image.new("RGB", img.size, "#fbfaf7")
    paper.paste(img, (0, 0), img if img.mode == "RGBA" else None)
    target_path = OUT / (path.stem + ".webp")
    paper.save(target_path, quality=72, method=6)
    return target_path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("nummern", nargs="*", help="Nummern der Beispiele, z. B. 146")
    ap.add_argument("--alle", action="store_true", help="auch vorhandene Bilder neu rechnen")
    ap.add_argument("--eines", help=argparse.SUPPRESS)      # Hilfsprozess: genau eine Datei
    args = ap.parse_args()
    if args.eines:
        render(Path(args.eines))
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    todo = [p for p in sorted(EXAMPLES.glob("[0-9]*.py"))
            if (p.stem.split("_")[0] in args.nummern if args.nummern
                else args.alle or not (OUT / (p.stem + ".webp")).is_file())]

    def job(p: Path):
        try:
            r = subprocess.run([sys.executable, __file__, "--eines", str(p)], capture_output=True, text=True, timeout=180)
            return p, None if r.returncode == 0 else (r.stderr.strip().splitlines() or ["unbekannter Fehler"])[-1]
        except subprocess.TimeoutExpired:
            return p, "Zeitlimit überschritten"

    failed = 0
    with ThreadPoolExecutor(3) as pool:
        for p, err in pool.map(job, todo):
            failed += bool(err)
            print(("✗ " + p.stem + ": " + err) if err else "✓ " + p.stem, flush=True)
    print(f"{len(todo) - failed} Vorschaubilder in {OUT.relative_to(ROOT)}, {failed} Fehler")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
