"""Glitch & image: pixel sorting, channel shift, displaced slices, slit scan, stippling. All need numpy.

pixel_sort()    sort stretches of pixels, after Kim Asendorf's ASDF; interval modes cf. https://github.com/satyarth/pixelsort
channel_shift() red and blue slide apart
slice_shift()   strips and blocks jump sideways
SlitScan        every row (or column) shows another moment
stipple()       weighted Voronoi stippling – Adrian Secord 2002,
                https://www.cs.ubc.ca/labs/imager/tr/2002/secord2002b/secord.2002b.pdf
"""
from __future__ import annotations

import math
import random as _random

from ..tools import tool

CAT = "Glitch & Bild"
SORT_KEYS = ("brightness", "hue", "saturation", "red", "green", "blue")
SORT_INTERVALS = ("threshold", "edges", "random", "waves", "all")


def _numpy(name):
    try:
        import numpy as np
        return np
    except ImportError:
        raise ValueError(f"{name}() braucht numpy: pip install numpy") from None


def _img(np, img, name):
    """Img, or an array H×W(×3/4) → float array H×W×4 (a copy)."""
    from ..raster import Img, create_image
    if not isinstance(img, Img):
        try:
            img = create_image(1, 1).set_pixels(img)
        except (TypeError, ValueError, AttributeError, IndexError):
            raise ValueError(f"{name}(): Es wird ein Bild erwartet, z. B. load_image(…) oder snapshot()") from None
    return np.array(img.pixels, dtype=np.float32)


def _back(np, px):
    from ..raster import create_image
    return create_image(1, 1).set_pixels((np.clip(px, 0, 1) * 255 + 0.5).astype(np.uint8))


def _key(np, px, key):
    r, g, b = px[..., 0], px[..., 1], px[..., 2]
    if key == "brightness":
        return 0.299 * r + 0.587 * g + 0.114 * b
    if key in ("red", "green", "blue"):
        return px[..., ("red", "green", "blue").index(key)]
    hi, lo = px[..., :3].max(axis=2), px[..., :3].min(axis=2)
    span = np.where(hi > lo, hi - lo, 1)
    if key == "saturation":
        return np.where(hi > 0, (hi - lo) / np.where(hi > 0, hi, 1), 0)
    if key == "hue":
        h = np.where(hi == r, ((g - b) / span) % 6, np.where(hi == g, (b - r) / span + 2, (r - g) / span + 4))
        return np.where(hi > lo, h / 6, 0)
    raise ValueError(f"pixel_sort(): Unbekannter Schlüssel {key!r}. Möglich: {', '.join(SORT_KEYS)}")


@tool(CAT, needs_rng=True)
def pixel_sort(img, key="brightness", intervals="threshold", low=0.25, high=0.8, angle=0, length=80,
               reverse=False, rng=None):
    """Pixel-Sortierung (Glitch): sortiert Abschnitte jeder Bildzeile → neues Bild (braucht numpy).

    key: "brightness", "hue", "saturation", "red", "green", "blue"; angle: Richtung in Grad (90 = nach unten)
    intervals: "threshold" (Helligkeit zwischen low und high), "edges" (von Kante zu Kante, low = Empfindlichkeit),
    "random" und "waves" (Stücke von etwa length Pixeln), "all" (ganze Zeilen)
    """
    np = _numpy("pixel_sort")
    if intervals not in SORT_INTERVALS:
        raise ValueError(f"pixel_sort(): Unbekannte Abschnitte {intervals!r}. Möglich: {', '.join(SORT_INTERVALS)}")
    if key not in SORT_KEYS:
        raise ValueError(f"pixel_sort(): Unbekannter Schlüssel {key!r}. Möglich: {', '.join(SORT_KEYS)}")
    rng = rng or _random.Random(1)
    px = _img(np, img, "pixel_sort")
    angle = float(angle) % 360
    if angle % 90 == 0:
        turns = int(angle // 90)
        return _back(np, np.rot90(_sorted(np, np.rot90(px, turns), None, key, intervals, low, high, length,
                                          reverse, rng), -turns))
    # any other direction: turn the picture, sort, turn it back (positions are carried along, so nothing blurs)
    h, w = px.shape[:2]
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    bw, bh = math.ceil(w * abs(c) + h * abs(s)) + 2, math.ceil(w * abs(s) + h * abs(c)) + 2
    v, u = np.mgrid[0:bh, 0:bw].astype(np.float32)
    u, v = u - (bw - 1) / 2, v - (bh - 1) / 2
    x = np.rint(u * c - v * s + (w - 1) / 2).astype(np.intp)
    y = np.rint(u * s + v * c + (h - 1) / 2).astype(np.intp)
    inside = (x >= 0) & (x < w) & (y >= 0) & (y < h)
    big = px[np.clip(y, 0, h - 1), np.clip(x, 0, w - 1)]
    big = _sorted(np, big, inside, key, intervals, low, high, length, reverse, rng)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = x - (w - 1) / 2, y - (h - 1) / 2
    return _back(np, big[np.rint(-x * s + y * c + (bh - 1) / 2).astype(np.intp),
                         np.rint(x * c + y * s + (bw - 1) / 2).astype(np.intp)])


def _sorted(np, px, inside, key, intervals, low, high, length, reverse, rng):
    """Sort within every row; all intervals at once with one lexsort."""
    h, w = px.shape[:2]
    value = _key(np, px, key)
    light = _key(np, px, "brightness")
    active = np.ones((h, w), bool)
    start = np.zeros((h, w), bool)
    length = max(2.0, float(length))
    if intervals == "threshold":
        active = (light >= low) & (light <= high)
    elif intervals == "edges":
        start[:, 1:] = np.abs(np.diff(light, axis=1)) > max(0.0, float(low)) * 0.5
    elif intervals in ("random", "waves"):
        gen = np.random.default_rng(rng.randrange(1 << 32))
        count = int(w / length * 4) + 8
        if intervals == "random":
            steps = gen.uniform(0.05, 1.95, (h, count)) * length
        else:
            steps = length + gen.uniform(-0.06, 0.06, (h, count)) * length
        cuts = np.cumsum(steps, axis=1)
        if intervals == "waves":
            cuts += np.sin(np.arange(h) / length * 2)[:, None] * length * 0.5 - length
        row, col = np.nonzero((cuts >= 0) & (cuts < w))
        start[row, cuts[row, col].astype(np.intp)] = True
    if inside is not None:
        active = active & inside
    start[:, 0] = True
    start[:, 1:] |= active[:, 1:] != active[:, :-1]
    start |= ~active                                          # untouched pixels are intervals of their own
    group = np.cumsum(start.ravel())
    order = np.lexsort((-value.ravel() if reverse else value.ravel(), group))
    return px.reshape(-1, px.shape[2])[order].reshape(px.shape)


@tool(CAT)
def channel_shift(img, dx=8, dy=0, wrap=False):
    """Farbkanäle verschieben: Rot wandert um (dx, dy) Pixel, Blau in die Gegenrichtung → neues Bild (braucht numpy).

    wrap=True: Was am Rand hinausläuft, kommt gegenüber wieder herein.
    """
    np = _numpy("channel_shift")
    px = _img(np, img, "channel_shift")
    h, w = px.shape[:2]
    out = px.copy()
    for channel, sign in ((0, 1), (2, -1)):
        x, y = np.arange(w) - sign * int(round(dx)), np.arange(h) - sign * int(round(dy))
        x, y = (x % w, y % h) if wrap else (np.clip(x, 0, w - 1), np.clip(y, 0, h - 1))
        out[..., channel] = px[y[:, None], x[None, :], channel]
    return _back(np, out)


@tool(CAT, needs_rng=True)
def slice_shift(img, amount=40, slices=24, chance=0.5, blocks=0, rng=None):
    """Bildstörung: waagrechte Streifen springen zur Seite, dazu versetzte Blöcke → neues Bild (braucht numpy).

    amount: größter Versatz in Pixeln, slices: Zahl der Streifen, chance: Anteil, der springt, blocks: Zahl der Blöcke
    """
    np = _numpy("slice_shift")
    px = _img(np, img, "slice_shift")
    rng = rng or _random.Random(1)
    h, w = px.shape[:2]
    cuts = sorted({0, h, *(rng.randrange(h) for _ in range(max(0, int(slices) - 1)))})
    out = px.copy()
    for top, bottom in zip(cuts, cuts[1:]):
        jump, by = rng.random() < chance, rng.uniform(-1, 1)
        if jump:
            out[top:bottom] = np.roll(px[top:bottom], int(round(by * amount)), axis=1)
    for _ in range(max(0, int(blocks))):
        bw, bh = max(1, int(w * rng.uniform(0.05, 0.35))), max(1, int(h * rng.uniform(0.01, 0.08)))
        x, y = rng.randrange(w - bw + 1), rng.randrange(h - bh + 1)
        to_x = min(w - bw, max(0, x + int(rng.uniform(-3, 3) * amount)))
        to_y = min(h - bh, max(0, y + int(rng.uniform(-1, 1) * amount)))
        out[to_y:to_y + bh, to_x:to_x + bw] = px[y:y + bh, x:x + bw]
    return _back(np, out)


@tool(CAT)
class SlitScan:
    """Slit-Scan: Jede Zeile (axis="y") oder Spalte (axis="x") zeigt einen anderen Moment (braucht numpy).

    scan = SlitScan(60); in draw(): zeichnen, scan.push(snapshot(1)), image(scan.image(), 0, 0)
    depth: wie viele Bilder die Zeitspanne umfasst. order: "linear", "center" (Mitte ist jetzt) oder eine
    Funktion f(0…1) → 0…1 (0 = jetzt, 1 = das älteste Bild). smooth=True blendet benachbarte Momente ineinander.
    """

    def __init__(self, depth=60, axis="y", order="linear", smooth=False):
        self._np = _numpy("SlitScan")
        if axis not in ("x", "y"):
            raise ValueError('SlitScan(): axis ist "x" oder "y"')
        if not callable(order) and order not in ("linear", "center"):
            raise ValueError('SlitScan(): order ist "linear", "center" oder eine Funktion')
        if int(depth) < 1:
            raise ValueError("SlitScan(): depth muss mindestens 1 sein")
        self.depth, self.axis, self.order, self.smooth = int(depth), axis, order, bool(smooth)
        self.frames = []

    def push(self, img):
        """Neuestes Bild anhängen; alle Bilder müssen gleich groß sein."""
        np = self._np
        px = (_img(np, img, "SlitScan") * 255 + 0.5).astype(np.uint8)
        if self.frames and self.frames[0].shape != px.shape:
            raise ValueError("SlitScan: Alle Bilder müssen gleich groß sein")
        self.frames = [px, *self.frames[:self.depth - 1]]
        return self

    def image(self):
        """Das zusammengesetzte Bild."""
        np = self._np
        if not self.frames:
            raise ValueError("SlitScan: zuerst mit push(bild) mindestens ein Bild übergeben")
        first = self.frames[0]
        n = first.shape[0 if self.axis == "y" else 1]
        t = np.arange(n) / max(1, n - 1)
        if self.order == "center":
            t = np.abs(t * 2 - 1)
        elif callable(self.order):
            t = np.array([float(self.order(float(v))) for v in t])
        # frames that do not exist yet: the oldest one stands in for them
        when = np.minimum(np.clip(t, 0, 1) * (self.depth - 1), len(self.frames) - 1)
        pick = np.floor(when) if self.smooth else np.rint(when)
        part = when - pick if self.smooth else np.zeros(n)
        out = np.zeros(first.shape, np.float32)
        for frame, share in ((pick, 1 - part), (np.minimum(pick + 1, len(self.frames) - 1), part)):
            for k in np.unique(frame[share > 0]).astype(int):
                lines = np.nonzero((frame == k) & (share > 0))[0]
                if self.axis == "y":
                    out[lines] += self.frames[k][lines] * share[lines, None, None].astype(np.float32)
                else:
                    out[:, lines] += self.frames[k][:, lines] * share[None, lines, None].astype(np.float32)
        return _back(np, out / 255)


def _nearest(np, label, sx, sy, xx, yy, steps):
    """Jump flooding: improve the index of the nearest point for every cell."""
    h, w = label.shape

    def cost(lab):
        near = np.maximum(lab, 0)
        return np.where(lab < 0, np.inf, (sx[near] - xx) ** 2 + (sy[near] - yy) ** 2)
    best = cost(label)
    for step in steps:
        for ox, oy in ((-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)):
            dx, dy = ox * step, oy * step
            if abs(dx) >= w or abs(dy) >= h:
                continue
            here = (slice(max(0, -dy), h - max(0, dy)), slice(max(0, -dx), w - max(0, dx)))
            there = (slice(max(0, dy), h - max(0, -dy)), slice(max(0, dx), w - max(0, -dx)))
            lab = np.full((h, w), -1, dtype=np.intp)
            lab[here] = label[there]
            c = cost(lab)
            closer = c < best
            label = np.where(closer, lab, label)
            best = np.where(closer, c, best)
    return label


def _hilbert(np, cols, rows):
    """Cell indices of a cols × rows grid in the order of a Hilbert curve."""
    y, x = np.divmod(np.arange(cols * rows, dtype=np.int64), cols)
    d = np.zeros(cols * rows, dtype=np.int64)
    s = 1 << (max(cols, rows) - 1).bit_length()
    while s > 1:
        s //= 2
        rx, ry = (x & s) > 0, (y & s) > 0
        d += s * s * ((3 * rx) ^ ry)
        flip = ~ry & rx
        x, y = np.where(flip, s - 1 - (x & (s - 1)), x & (s - 1)), np.where(flip, s - 1 - (y & (s - 1)), y & (s - 1))
        x, y = np.where(ry, x, y), np.where(ry, y, x)
    return np.argsort(d)


@tool(CAT, needs_rng=True)
def stipple(img, n=3000, w=800, h=None, iterations=30, r=(0.8, 2.6), contrast=1.4, invert=False, rng=None):
    """Punktierung: verteilt n Punkte nach der Dunkelheit des Bildes → Liste von (x, y, radius) (braucht numpy).

    Gewichtete Voronoi-Punktierung nach Secord: Jeder Punkt wandert in den Schwerpunkt seiner Zelle.
    for x, y, r in stipple(load_image("beispiel:portrait"), 4000, width, height): circle(x, y, 2 * r)
    r: kleinster und größter Radius; invert=True für helle Punkte auf dunklem Grund.
    """
    np = _numpy("stipple")
    from ..raster import Img, create_image
    if not isinstance(img, Img):
        img = _back(np, _img(np, img, "stipple"))
    n, w = int(n), float(w)
    h = w * img.height / img.width if h is None else float(h)
    if n < 1 or min(w, h) <= 0:
        raise ValueError("stipple(): n, w und h müssen größer als 0 sein")
    # about 24 cells per point: enough for good centroids
    side = math.sqrt(min(400_000, max(20_000, n * 24)) / (w * h))
    cols, rows = max(2, round(w * side)), max(2, round(h * side))
    px = img.resize(cols, rows).pixels
    light = (px[..., :3] @ np.array([0.299, 0.587, 0.114], dtype=np.float32)).astype(float)
    dark = (light if invert else 1 - light) * px[..., 3]
    dark = np.clip(dark, 0, 1) ** float(contrast)
    if dark.sum() < 1e-6:
        return []
    weight = dark + 1e-6
    gen = np.random.default_rng((rng or _random.Random(1)).randrange(1 << 32))
    # start: walk along a Hilbert curve and drop a point after every n-th part of the total darkness;
    # purely random points would leave clumps that take hundreds of rounds to dissolve
    path = _hilbert(np, cols, rows)
    edge = np.cumsum(weight.ravel()[path])
    cell = path[np.minimum(np.searchsorted(edge, (np.arange(n) + gen.random(n)) / n * edge[-1]), cols * rows - 1)]
    sx, sy = cell % cols + gen.random(n), cell // cols + gen.random(n)
    yy, xx = np.mgrid[0:rows, 0:cols] + 0.5
    steps = [2 ** k for k in range(math.ceil(math.log2(max(cols, rows))) - 1, -1, -1)] + [1]
    label = np.full((rows, cols), -1, dtype=np.intp)
    flat, wx, wy = weight.ravel(), (weight * xx).ravel(), (weight * yy).ravel()
    for k in range(max(0, int(iterations)) + 1):
        ix, iy = np.minimum(sx.astype(np.intp), cols - 1), np.minimum(sy.astype(np.intp), rows - 1)
        label[iy, ix] = np.arange(n)
        label = _nearest(np, label, sx, sy, xx, yy, steps if k == 0 else (2, 1))
        lab = label.ravel()
        mass = np.bincount(lab, flat, n)
        if k == max(0, int(iterations)):
            break
        has = mass > 0
        sx = np.where(has, np.bincount(lab, wx, n) / np.where(has, mass, 1), sx)
        sy = np.where(has, np.bincount(lab, wy, n) / np.where(has, mass, 1), sy)
    area = np.bincount(lab, minlength=n)
    tone = np.where(area > 0, mass / np.maximum(area, 1), 0)
    lo, hi = r if isinstance(r, (tuple, list)) else (r, r)
    radius = lo + (hi - lo) * np.sqrt(np.clip(tone, 0, 1))
    return [(float(a), float(b), float(c)) for a, b, c in zip(sx * w / cols, sy * h / rows, radius)]
