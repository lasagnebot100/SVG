"""Sheets to get to know a machine and its pens before the first real drawing."""
from __future__ import annotations

from ..core import Drawing
from . import MachineError

SHEETS = {"massstab": "Maßstab: Quadrat mit 100 mm und Lineal zum Nachmessen",
          "breite": "Stiftbreite: ab welchem Abstand Linien zu einer Fläche werden",
          "tempo": "Tempo: dieselben Linien immer schneller",
          "hoehe": "Stifthöhe: Kreise und kurze Striche in allen Ecken"}
SPEEDS = (10, 20, 30, 40, 60, 80)          # mm/s
GAPS = (0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.5)


def _write(d: Drawing, text: str, x: float, y: float, size: float = 4.0, layer: int = 1):
    from ..sketch.strokefont import stroke_paths
    for p in stroke_paths(text, x, y, size, "sans", "left"):
        d.add([(px, py) for px, py in p], layer)


def test_sheet(kind: str, width: float, height: float, pen_width: float) -> tuple[Drawing, dict]:
    """(drawing, settings per layer) on a sheet of the given size."""
    if kind not in SHEETS:
        raise MachineError(f"Unbekanntes Testblatt {kind!r}. Möglich: {', '.join(SHEETS)}")
    if min(width, height) < 100:
        raise MachineError("Testblätter brauchen mindestens 100 × 100 mm Platz")
    d, settings = Drawing(width, height, margin=0, pen_width=pen_width), {}
    d.colors = {1: "#1a1a1a"}
    if kind == "massstab":
        side = 100.0 if min(width, height) >= 130 else 50.0
        x, y = (width - side) / 2, (height - side) / 2
        d.rect(x, y, x + side, y + side)
        d.circle(width / 2, height / 2, side / 2)
        d.line(x, y, x + side, y + side)
        d.line(x + side, y, x, y + side)
        for i in range(int(side) + 1):
            long = 5 if i % 10 == 0 else 3.5 if i % 5 == 0 else 2
            d.line(x + i, y - 2, x + i, y - 2 - long)
            d.line(x - 2, y + i, x - 2 - long, y + i)
        _write(d, f"{side:g} mm", x + side / 2 - 8, y + side + 8)
    elif kind == "breite":
        high = min(20.0, (height - 20) / len(GAPS) - 4)
        for i, gap in enumerate(GAPS):
            y = 10 + i * (high + 4)
            _write(d, f"{gap:.1f}".replace(".", ","), 10, y + high / 2 + 2)
            lines, x = [], 24.0
            while x <= min(width - 10, 84):
                lines.append(x)
                x += gap
            for k, x in enumerate(lines):
                d.add([(x, y), (x, y + high)] if k % 2 else [(x, y + high), (x, y)])
    elif kind == "tempo":
        high = min(24.0, (height - 20) / len(SPEEDS) - 4)
        for i, v in enumerate(SPEEDS, 1):
            y, right = 10 + (i - 1) * (high + 4), min(width - 10, 150)
            settings[i] = {"name": f"Tempo {v} mm/s", "speed": float(v), "change": i == 1}
            d.colors[i] = "#1a1a1a"
            _write(d, str(v), 10, y + high / 2 + 2, layer=i)
            for k in range(3):
                d.line(24, y + k * 3, right, y + k * 3, i)
            zigzag, x, k = [], 24.0, 0
            while x <= right:
                zigzag.append((x, y + 9 + (high - 9) * (k % 2)))
                x, k = x + 3, k + 1
            d.add(zigzag, i)
    else:
        for x, y in ((20, 20), (width - 20, 20), (width - 20, height - 20), (20, height - 20), (width / 2, height / 2)):
            for r in (3, 6, 9):
                d.circle(x, y, r)
            for k in range(6):
                d.line(x - 9 + k * 3.6, y + 11, x - 9 + k * 3.6, y + 13)
    return d, settings
