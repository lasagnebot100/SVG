"""Line engraving, halftone screens, optical distortion and shapes that turn into each other (pure Python).

guilloche()     the interlaced rosettes of banknotes and watch dials
engrave()       parallel lines that swell with the tone, like a copperplate engraving
halftone()      a rotated grid of dots whose area follows the tone
bulge()         pushes points through a lens, for op art
morph_shapes()  a closed shape between two others
ascii_art()     a tone as rows of characters
"""
from __future__ import annotations

import math

from ..tools import resample, tool
from .analog import _reader


@tool("Mathe-Kunst")
def guilloche(inner, outer, waves=12, lines=24, ripple=0.0, phase=0.0, detail=720):
    """Guilloche-Rosette wie auf Banknoten → lines geschlossene Linien um (0, 0), alle zwischen inner und outer.

    waves: Zahl der Bögen, ripple (0 … 1): feinere Oberwelle, phase (0 … 1): dreht die Verflechtung nahtlos weiter.
    """
    lines, waves = int(lines), int(waves)
    if lines < 1 or waves < 1 or not 0 <= ripple <= 1:
        raise ValueError("guilloche(): lines und waves mindestens 1, ripple zwischen 0 und 1")
    mid, half, out = (inner + outer) / 2, (outer - inner) / 2, []
    for k in range(lines):
        p, line = math.tau * (k / lines + phase), []
        for i in range(detail + 1):
            a = math.tau * i / detail
            r = mid + half * ((1 - ripple) * math.cos(waves * a + p) + ripple * math.cos(3 * waves * a - p))
            line.append((r * math.cos(a), r * math.sin(a)))
        out.append(line)
    return out


@tool("Glitch & Bild")
def engrave(tone, w=800, h=800, spacing=7, angle=0.0, bend=None, width=0.9, cut=0.06, step=3.0):
    """Kupferstich: parallele Linien, die mit der Dunkelheit anschwellen → Liste von Polygonen zum Füllen.

    tone: Funktion (x, y) mit x, y = 0 … 1, 2D-Feld oder Bild; 1 = dunkel. bend(x, y) verschiebt die Linien quer
    (in Pixeln, x, y = 0 … 1), damit sie einer Form folgen. Unter cut bleibt das Papier leer.
    """
    if min(w, h, spacing, step) <= 0:
        raise ValueError("engrave(): w, h, spacing und step müssen größer als 0 sein")
    read, out = _reader(tone, "tone"), []
    ca, sa, reach = math.cos(angle), math.sin(angle), math.hypot(w, h) / 2 + spacing
    extra = reach * 0.6 if bend else 0
    row = -math.ceil((reach + extra) / spacing) * spacing
    while row <= reach + extra:
        left, right = [], []
        for i in range(int(2 * reach / step) + 2):
            s = -reach + i * step
            x, y = w / 2 + s * ca - row * sa, h / 2 + s * sa + row * ca
            if bend:
                push = bend(min(1, max(0, x / w)), min(1, max(0, y / h)))
                x, y = x - push * sa, y + push * ca
            dark = read(x / w, y / h) if 0 <= x <= w and 0 <= y <= h else 0
            if dark > cut:
                half = spacing * width * min(1.0, dark) / 2
                left.append((x - half * sa, y + half * ca))
                right.append((x + half * sa, y - half * ca))
                continue
            if len(left) > 1:
                out.append(left + right[::-1])
            left, right = [], []
        if len(left) > 1:
            out.append(left + right[::-1])
        row += spacing
    return out


@tool("Glitch & Bild")
def halftone(tone, w=800, h=800, spacing=12, angle=0.0, cut=0.01):
    """Druckraster: Punkte, deren Fläche der Dunkelheit entspricht → Liste von (x, y, durchmesser).

    tone wie bei engrave(). angle dreht das Raster; im Farbdruck bekommt jede Farbe einen eigenen Winkel.
    """
    if min(w, h, spacing) <= 0:
        raise ValueError("halftone(): w, h und spacing müssen größer als 0 sein")
    read, ca, sa = _reader(tone, "tone"), math.cos(angle), math.sin(angle)
    n, out = int(math.hypot(w, h) / 2 / spacing) + 1, []
    for j in range(-n, n + 1):
        for i in range(-n, n + 1):
            x, y = w / 2 + (i * ca - j * sa) * spacing, h / 2 + (i * sa + j * ca) * spacing
            if 0 <= x <= w and 0 <= y <= h:
                dark = min(1.0, read(x / w, y / h))
                if dark > cut:
                    out.append((x, y, 2 * spacing * math.sqrt(dark / math.pi)))
    return out


@tool("Mathe")
def bulge(x, y, cx, cy, r, strength=1.0):
    """Schiebt einen Punkt durch eine Linse um (cx, cy) mit Radius r → (x, y). 1 = Kugel, -1 = Trichter, 0 = nichts."""
    dx, dy = x - cx, y - cy
    d = math.hypot(dx, dy)
    if d >= r or d == 0:
        return x, y
    k = d / r
    ball = math.sin(k * math.pi / 2) if strength >= 0 else math.asin(k) * 2 / math.pi
    f = (k + (ball - k) * abs(strength)) / k
    return cx + dx * f, cy + dy * f


@tool("Werkzeuge")
def morph_shapes(a, b, t, n=160):
    """Form zwischen zwei geschlossenen Formen → n Punkte; t = 0 ist a, t = 1 ist b."""
    if len(a) < 3 or len(b) < 3 or n < 3:
        raise ValueError("morph_shapes(): beide Formen brauchen mindestens drei Punkte, n ebenso")

    def even(shape):
        ring = [tuple(p) for p in shape]
        if math.dist(ring[0], ring[-1]) > 1e-9:
            ring.append(ring[0])
        total = sum(math.dist(p, q) for p, q in zip(ring, ring[1:]))
        if total <= 0:
            raise ValueError("morph_shapes(): eine der Formen hat keine Ausdehnung")
        pts = (resample(ring, total / n) + [ring[-1]] * n)[:n]
        area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1]))
        return pts if area >= 0 else pts[::-1]

    p, q = even(a), even(b)
    ma, mb = [[sum(v[i] for v in s) / n for i in (0, 1)] for s in (p, q)]

    def cost(k):                                              # start b where it lies closest to a
        return sum((p[i][0] - ma[0] - q[(i + k) % n][0] + mb[0]) ** 2
                   + (p[i][1] - ma[1] - q[(i + k) % n][1] + mb[1]) ** 2 for i in range(0, n, max(1, n // 40)))

    k = min(range(n), key=cost)
    return [(p[i][0] + (q[(i + k) % n][0] - p[i][0]) * t, p[i][1] + (q[(i + k) % n][1] - p[i][1]) * t) for i in range(n)]


@tool("Glitch & Bild")
def ascii_art(tone, cols=80, rows=40, chars=" .:-=+*#%@"):
    """Bild aus Zeichen → Liste von rows Zeilen mit je cols Zeichen; chars von leer bis voll, tone wie bei engrave()."""
    cols, rows = int(cols), int(rows)
    if min(cols, rows) < 1 or not chars:
        raise ValueError("ascii_art(): cols und rows mindestens 1, chars nicht leer")
    read, top = _reader(tone, "tone"), len(chars) - 1
    return ["".join(chars[round(min(1.0, max(0.0, read((x + 0.5) / cols, (y + 0.5) / rows))) * top)]
                    for x in range(cols)) for y in range(rows)]
