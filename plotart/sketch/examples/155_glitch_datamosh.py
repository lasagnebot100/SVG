"""Glitch: Datamosh – das alte Bild fließt mit dem neuen"""
# Videos speichern meist nur, wohin sich Bildblöcke bewegen. Fehlt das Schlüsselbild, wird das alte Bild von
# der Bewegung des neuen mitgerissen. Hier passiert das alle paar Sekunden beim Szenenwechsel.
import numpy as np

size(800, 800)
animation(frames=270, fps=30)

block = param("Blockgröße", 10, 4, 40)
durchsickern = param("Durchsickern", 0.02, 0.0, 0.2)
szene_dauer = param("Bilder je Szene", 90, 30, 135, 15)
pal = palette(param("Palette", "neon", options=palettes()))
n = 320
yy, xx = np.mgrid[:n, :n] / n - 0.5
koerner = np.random.default_rng(int(random(1e6))).random((n * 2, n * 2))
korn = sum(np.roll(koerner, (i, j), (0, 1)) for i in range(4) for j in range(4)) / 16
mosh = Datamosh(block, 7, durchsickern)


def szene(k, z):
    """Drei bewegte Motive, je als Farbfeld 0 … 1."""
    a = TWO_PI * z
    if k == 0:                                               # eine Kugel mit Streifen
        cx, cy = 0.2 * sin(a), 0.16 * cos(a)
        r = np.hypot(xx - cx, yy - cy)
        streifen = 0.5 + 0.5 * np.sin(34 * (yy - cy) + 5 * np.sin(6 * (xx - cx)) + a * 3)
        return np.where(r < 0.27, 0.35 + 0.65 * streifen * np.sqrt(np.clip(1 - (r / 0.27) ** 2, 0, 1)), 0.1 + 0.12 * (yy + 0.5))
    if k == 1:                                               # wandernde Hügel
        bild = 0.95 - 0.5 * (yy + 0.5)
        for s in range(5):
            h = -0.18 + s * 0.14 + 0.07 * np.sin((xx + z * (s + 1) * 0.3) * (9 + 2 * s) + s * 2)
            bild = np.where(yy > h, 0.78 - s * 0.17, bild)
        return bild
    w = np.arctan2(yy, xx) + a                               # ein Strahlenrad
    r = np.hypot(xx, yy)
    return np.where(r < 0.42, 0.5 + 0.45 * np.sign(np.sin(8 * w)) * (r > 0.1), 0.05)


def draw():
    if frame_count == 1:
        mosh.key()
    k, rest = divmod(frame_count - 1, szene_dauer)
    feld = szene(int(k) % 3, rest / szene_dauer)
    feld = feld + (korn[:n, :n] - 0.5) * 0.35                # etwas Struktur, damit die Bewegung erkennbar ist
    image(mosh.push(colorize(feld, pal)), 0, 0, width, height)
