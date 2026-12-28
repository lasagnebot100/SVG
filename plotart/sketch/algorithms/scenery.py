"""Pixel art, terrain and glass.

dither_colors()  a tone field in a few flat colours with ordered (Bayer) dithering, the look of old pixel art
hillshade()      light and shadow on a height field, as on hiking maps (Horn 1981, used by GIS programs)
glass_lights()   dark glass shapes lit only along their rims, split into colours (needs numpy)

The first two are pure Python.
"""
from __future__ import annotations

import math

from ..color import to_color
from ..tools import tool
from .organic import _numpy

BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


@tool("Glitch & Bild")
def dither_colors(field, colors, amount=1.0):
    """Feld (Werte 0 … 1) nur mit den angegebenen Farben, gemischt im Punktmuster wie alte Pixelgrafik → für image().

    amount: 1 = volle Mischung, 0 = harte Farbstufen. Mit image(…, smooth=False) bleiben die Pixel scharf.
    """
    pal = [tuple(v / 255 for v in to_color((c,), "rgb").rgba[:3]) for c in colors]
    if not pal:
        raise ValueError("dither_colors(): braucht mindestens eine Farbe")
    top, out = len(pal) - 1, []
    for y, row in enumerate(field):
        line = BAYER[y % 4]
        out.append([pal[min(top, max(0, math.floor(v * top + 0.5 + amount * ((line[x % 4] + 0.5) / 16 - 0.5))))]
                    for x, v in enumerate(row)])
    return out


@tool("Glitch & Bild")
def hillshade(field, height=20.0, azimuth=315.0, altitude=45.0):
    """Schummerung eines Höhenfelds → Feld mit Helligkeit 0 … 1, wie auf Wanderkarten.

    height: Überhöhung (in Feldern), azimuth: Lichtrichtung in Grad (0 = oben, im Uhrzeigersinn), altitude: Sonnenhöhe.
    """
    f = field.tolist() if hasattr(field, "tolist") else field
    rows, cols = len(f), len(f[0])
    a, up = math.radians(azimuth), math.radians(altitude)
    lx, ly, lz = math.sin(a) * math.cos(up), -math.cos(a) * math.cos(up), math.sin(up)
    out = []
    for y in range(rows):
        n, m, s = f[max(0, y - 1)], f[y], f[min(rows - 1, y + 1)]
        line = []
        for x in range(cols):
            w, e = max(0, x - 1), min(cols - 1, x + 1)
            gx = ((n[e] + 2 * m[e] + s[e]) - (n[w] + 2 * m[w] + s[w])) / 8 * height
            gy = ((s[w] + 2 * s[x] + s[e]) - (n[w] + 2 * n[x] + n[e])) / 8 * height
            line.append(max(0.0, (lz - gx * lx - gy * ly) / math.sqrt(1 + gx * gx + gy * gy)))
        out.append(line)
    return out


@tool("Farbe & Material")
def glass_lights(w, h, shapes, form="kugel", color="#ff9a4d", light=0.8, spread=1.0, glow=1.0):
    """Dunkles Glas, das nur am Rand leuchtet → Bild (h × w × 3) für image() (braucht numpy).

    shapes: [(x, y, radius), …] in Pixeln. form: "kugel", "stern", "herz" oder "tropfen". light: Lichtrichtung im
    Bogenmaß. spread: wie weit sich das Licht in Farben zerlegt. glow: Helligkeit.
    """
    np = _numpy("glass_lights")
    w, h = int(w), int(h)
    if w < 1 or h < 1:
        raise ValueError("glass_lights(): w und h müssen mindestens 1 sein")

    def away(a, side):                                        # angle to the bottom (1) or the top (-1)
        return np.abs((a - side * math.pi / 2 + math.pi) % math.tau - math.pi)

    outline = {"kugel": lambda a: 1.0 + 0 * a,
               "stern": lambda a: 0.78 + 0.22 * np.cos(5 * (a + math.pi / 2)),
               "herz": lambda a: 0.64 + 0.36 * np.exp(-away(a, 1) / 0.45) - 0.3 * np.exp(-away(a, -1) / 0.3)
               + 0.28 * np.exp(-((away(a, -1) - 0.7) / 0.5) ** 2),
               "tropfen": lambda a: 0.68 + 0.32 * np.exp(-away(a, -1) / 0.4)}.get(form)
    if outline is None:
        raise ValueError('glass_lights(): form ist "kugel", "stern", "herz" oder "tropfen"')
    tint = np.array([v / 255 for v in to_color((color,), "rgb").rgba[:3]])
    out = np.zeros((h, w, 3))
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    for k, (cx, cy, r) in enumerate(shapes):
        if r <= 0:
            continue
        x0, x1 = max(0, int(cx - 1.5 * r)), min(w, int(cx + 1.5 * r) + 2)
        y0, y1 = max(0, int(cy - 1.5 * r)), min(h, int(cy + 1.5 * r) + 2)
        if x0 >= x1 or y0 >= y1:
            continue
        dx, dy = xx[y0:y1, x0:x1] - cx, yy[y0:y1, x0:x1] - cy
        a = np.arctan2(dy, dx)
        q = np.hypot(dx, dy) / (r * outline(a))
        turn = np.cos(a - light - 0.4 * math.sin(k * 2.4))
        glint = 0.12 + 0.9 * np.abs(turn) ** 5 + 0.35 * np.abs(np.cos(1.5 * (a - light) + k)) ** 12
        for c in range(3):
            shift = (c - 1) * 0.013 * spread
            film = 1 + 0.55 * min(1.0, spread) * np.cos(9 * a + 26 * q - 2.1 * c + k)      # colours of a soap film
            rim = np.exp(-((q - 1 - shift) / 0.02) ** 2) + 0.6 * np.exp(-np.abs(q - 0.985 - shift) / 0.05)
            inner = 0.9 * np.exp(-((q - 0.8 - 2 * shift) / 0.03) ** 2) * np.abs(np.cos(a - light + 1.2)) ** 4
            outer = 0.7 * np.exp(-((q - 1.16 - 3 * shift) / 0.02) ** 2) * np.maximum(0, turn) ** 14
            out[y0:y1, x0:x1, c] += (rim * glint + inner + outer) * film * (0.35 + 0.65 * tint[c]) * (tint[c] + 0.12)
    return 1 - np.exp(-3.6 * glow * out)
