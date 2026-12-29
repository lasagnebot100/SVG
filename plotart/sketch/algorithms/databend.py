"""Broken data: JPEG glitches, raw-data glitches, datamoshing, painting along noise. All need numpy.

jpeg_glitch()   really damages the bytes of a JPEG file, cf. https://github.com/snorpey/jpg-glitch (idea only)
data_glitch()   treats the picture as a plain row of bytes: shifted, repeated, crushed
Datamosh        keeps an old picture and moves its blocks like the new one: video codecs without key frames,
                cf. https://en.wikipedia.org/wiki/Compression_artifact#Artistic_use
noise_smear()   drags every pixel along a noise field, like a brush through wet paint; the averaging along a flow
                follows line integral convolution, Cabral & Leedom 1993, https://doi.org/10.1145/166117.166151
"""
from __future__ import annotations

import io
import math
import random as _random

from ..tools import tool
from .glitch import CAT, _back, _img, _numpy


@tool(CAT, needs_rng=True)
def jpeg_glitch(img, amount=8, quality=40, rng=None):
    """Beschädigt die Bytes einer JPEG-Datei: Blöcke rutschen, Farben kippen → neues Bild (braucht numpy und Pillow).

    amount: Anzahl der beschädigten Stellen; quality: 1 … 95, niedrige Werte ergeben grobe Blöcke.
    """
    np = _numpy("jpeg_glitch")
    px = _img(np, img, "jpeg_glitch")
    from PIL import Image, ImageFile
    rng = rng or _random.Random(1)
    clean = Image.fromarray((np.clip(px[..., :3], 0, 1) * 255 + 0.5).astype(np.uint8))
    store = io.BytesIO()
    clean.save(store, "JPEG", quality=max(1, min(95, int(quality))), subsampling=2)
    data = store.getvalue()
    start = data.index(b"\xff\xda")
    start += 2 + int.from_bytes(data[start + 2:start + 4], "big")
    spots = [start + int((len(data) - start - 4) * (k + rng.random()) / max(1, int(amount))) for k in range(int(amount))]
    broken = bytearray(data)
    old, ImageFile.LOAD_TRUNCATED_IMAGES = ImageFile.LOAD_TRUNCATED_IMAGES, True
    try:
        best = clean
        for i in spots:                                      # one spot at a time: whatever kills the file is undone
            if broken[i] == 0xFF or broken[i - 1] == 0xFF:
                continue
            was, broken[i] = broken[i], rng.randrange(0, 0xFF)
            try:
                with Image.open(io.BytesIO(bytes(broken))) as im:
                    now = im.convert("RGB")
                if now.size == clean.size:
                    best = now
                    continue
            except (OSError, ValueError, SyntaxError):
                pass
            broken[i] = was
    finally:
        ImageFile.LOAD_TRUNCATED_IMAGES = old
    out = np.asarray(best, dtype=np.float32) / 255
    return _back(np, np.dstack([out, px[..., 3]]))


@tool(CAT, needs_rng=True)
def data_glitch(img, amount=0.4, crush=0, rng=None):
    """Behandelt das Bild als rohe Bytes: Stücke werden verschoben, wiederholt, verdreht → neues Bild (braucht numpy).

    amount: 0 … 1, wie viel kaputtgeht; crush: 0 … 7 Bits, die jede Farbe verliert.
    """
    np = _numpy("data_glitch")
    px = _img(np, img, "data_glitch")
    rng = rng or _random.Random(1)
    h, w = px.shape[:2]
    raw = (np.clip(px[..., :3], 0, 1) * 255).astype(np.uint8).ravel()
    n = len(raw)
    for _ in range(round(40 * max(0.0, min(1.0, amount)))):
        size = int(3 * w * rng.choice((0.4, 1, 2, 5, 12)) * rng.uniform(0.5, 1.5))
        a = rng.randrange(max(1, n - size))
        piece = raw[a:a + size]
        kind = rng.choice(("shift", "repeat", "move", "xor", "reverse"))
        if kind == "shift":                                  # not a multiple of 3: the colour channels swap places
            piece = np.roll(piece, rng.randrange(1, max(2, 3 * w // 4)))
        elif kind == "repeat":
            bit = piece[:max(3, 3 * rng.randrange(4, max(5, w // 5)))]
            piece = np.resize(bit, piece.shape)
        elif kind == "move":
            b = rng.randrange(max(1, n - size))
            piece = raw[b:b + size].copy()
        elif kind == "xor":
            piece = piece ^ np.uint8(rng.choice((0x40, 0x80, 0xC0, 0x20)))
        else:
            piece = piece[::-1].copy()
        raw[a:a + len(piece)] = piece[:n - a]
    crush = max(0, min(7, int(crush)))
    if crush:
        raw = (raw >> crush) * np.uint8(255 // (255 >> crush))
    return _back(np, np.dstack([raw.reshape(h, w, 3).astype(np.float32) / 255, px[..., 3]]))


@tool(CAT)
class Datamosh:
    """Datamosh: Das alte Bild bleibt stehen und wird von der Bewegung des neuen verschmiert (braucht numpy).

    m = Datamosh(); in draw(): image(m.push(bild), 0, 0) – alle Bilder müssen gleich groß sein.
    m.key() übernimmt das nächste Bild wieder ganz (Schlüsselbild). block: Blockgröße in Pixeln,
    reach: größte erkannte Bewegung in Pixeln, leak: 0 … 1, wie viel vom neuen Bild durchsickert.
    """

    def __init__(self, block=16, reach=8, leak=0.03):
        self._np = _numpy("Datamosh")
        self.block, self.reach, self.leak = int(block), int(reach), float(leak)
        if self.block < 4 or not 1 <= self.reach <= 32:
            raise ValueError("Datamosh(): block muss mindestens 4 sein, reach zwischen 1 und 32")
        self._last = self._held = None

    def key(self):
        """Das nächste Bild wird vollständig übernommen."""
        self._held = None
        return self

    def motion(self, old, new):
        """Verschiebung jedes Blocks von old nach new → (dx, dy) in Pixeln je Block."""
        np, b = self._np, self.block
        h, w = new.shape[0] // b * b, new.shape[1] // b * b
        a, z = old[..., :3].mean(axis=2), new[..., :3].mean(axis=2)[:h, :w]
        r = self.reach
        wide = np.pad(a, r, mode="edge")
        best = np.full((h // b, w // b), np.inf)
        dx, dy = np.zeros(best.shape, np.intp), np.zeros(best.shape, np.intp)
        tries = sorted(((i, j) for i in range(-r, r + 1) for j in range(-r, r + 1)), key=lambda s: s[0] ** 2 + s[1] ** 2)
        for x, y in tries:                                   # content at p came from p − (x, y)
            diff = np.abs(wide[r - y:r - y + h, r - x:r - x + w] - z)
            cost = diff.reshape(h // b, b, w // b, b).mean(axis=(1, 3))
            better = cost < best - 1e-4                      # when in doubt, stand still
            best[better], dx[better], dy[better] = cost[better], x, y
        return dx, dy

    def push(self, img):
        """Nächstes Bild hineingeben → das verschmierte Bild."""
        np = self._np
        new = _img(np, img, "Datamosh")
        if self._last is not None and self._last.shape != new.shape:
            self._last = self._held = None
        if self._last is None or self._held is None:
            self._held = new.copy()
        else:
            dx, dy = self.motion(self._last, new)
            b, (h, w) = self.block, new.shape[:2]
            yy, xx = np.mgrid[:h, :w]
            j, i = np.minimum(yy // b, dy.shape[0] - 1), np.minimum(xx // b, dx.shape[1] - 1)
            sy, sx = np.clip(yy - dy[j, i], 0, h - 1), np.clip(xx - dx[j, i], 0, w - 1)
            self._held = self._held[sy, sx] * (1 - self.leak) + new * self.leak
        self._last = new
        return _back(np, self._held)


def _noise(np, gen, h, w, scale, octaves=3):
    """Smooth value noise, −1 … 1."""
    out, weight = np.zeros((h, w)), 1.0
    for _ in range(octaves):
        rows, cols = int(h / scale) + 3, int(w / scale) + 3
        g = gen.random((rows, cols)) * 2 - 1
        y, x = np.arange(h) / scale, np.arange(w) / scale
        j, i = y.astype(np.intp), x.astype(np.intp)
        fy, fx = y - j, x - i
        fy, fx = (fy * fy * (3 - 2 * fy))[:, None], (fx * fx * (3 - 2 * fx))[None, :]
        a, b = g[j][:, i], g[j][:, i + 1]
        c, d = g[j + 1][:, i], g[j + 1][:, i + 1]
        out += weight * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy)
        weight, scale = weight / 2, max(2.0, scale / 2)
    return out / 1.75


@tool(CAT, needs_rng=True)
def noise_smear(img, length=40, scale=160.0, turns=1.0, bristle=0.6, pixel=1, rng=None):
    """Malerei aus Pixeln: Jeder Pixel wird entlang eines Noise-Feldes verwischt → neues Bild (braucht numpy).

    length: Strichlänge in Pixeln, scale: Größe der Wirbel, turns: wie stark sich die Richtung dreht,
    bristle: 0 … 1, wie deutlich man einzelne Borsten sieht, pixel: Größe der Bildpunkte (1 = fein).
    """
    np = _numpy("noise_smear")
    px = _img(np, img, "noise_smear")
    rng = rng or _random.Random(1)
    gen = np.random.default_rng(rng.getrandbits(64))
    pixel, length = max(1, int(pixel)), max(1, int(length))
    if scale <= 1:
        raise ValueError("noise_smear(): scale muss größer als 1 sein")
    full = px.shape[:2]
    px = px[pixel // 2::pixel, pixel // 2::pixel]
    h, w = px.shape[:2]
    angle = (_noise(np, gen, h, w, scale / pixel) * turns + rng.random()) * math.tau
    vx, vy = np.cos(angle), np.sin(angle)
    grain = 1 + (gen.random((h, w)) - 0.5) * 2 * max(0.0, min(1.0, bristle))      # every bristle carries its own load
    reach = max(1, length // pixel // 2)
    stride = max(1.0, reach / 24)                            # long strokes: bigger steps instead of more
    vx, vy = (vx * stride).astype(np.float32), (vy * stride).astype(np.float32)
    n = round(reach / stride)
    flat, grain = px.reshape(-1, 4).astype(np.float32), grain.astype(np.float32).ravel()
    y0, x0 = np.mgrid[:h, :w].astype(np.float32)
    total, weight = np.zeros((h * w, 4), np.float32), np.zeros(h * w, np.float32)
    here = np.arange(h * w)
    for sign in (1, -1):
        x, y, at = x0.ravel(), y0.ravel(), here
        for k in range(n + 1):
            if sign > 0 or k:
                g = grain[at]
                total += flat[at] * g[:, None]
                weight += g
            x, y = x + sign * vx.ravel()[at], y + sign * vy.ravel()[at]
            at = (np.clip(np.rint(y), 0, h - 1).astype(np.intp) * w + np.clip(np.rint(x), 0, w - 1).astype(np.intp))
    out = total / np.maximum(weight, 1e-6)[:, None]
    relief = weight / weight.mean() - 1                      # paint piles up between the bristles
    out[:, :3] *= 1 + np.clip(relief * 0.9, -0.35, 0.35)[:, None]
    out = out.reshape(h, w, 4)
    if pixel > 1:
        out = np.repeat(np.repeat(out, pixel, axis=0), pixel, axis=1)
        out = np.pad(out, ((0, max(0, full[0] - out.shape[0])), (0, max(0, full[1] - out.shape[1])), (0, 0)), mode="edge")
    return _back(np, out[:full[0], :full[1]])
