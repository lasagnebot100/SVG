"""Zeichnet desktop/plotart.ico: gelbes Feld mit Welle, wie die Marke oben links im Studio.

    python desktop/icon.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def bezier(a, b, c, d, n=60):
    return [tuple((1 - t) ** 3 * p + 3 * (1 - t) ** 2 * t * q + 3 * (1 - t) * t * t * r + t ** 3 * s
                  for p, q, r, s in zip(a, b, c, d)) for t in (i / n for i in range(n + 1))]


def draw(size: int) -> Image.Image:
    k = size * 8 / 24                                   # 24 units as in studio.html, eight times too large, then scaled down
    img = Image.new("RGBA", (size * 8, size * 8))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([k * .6, k * .6, k * 23.4, k * 23.4], radius=k * 5.4, fill="#ffcf33")
    path = bezier((5, 16.5), (7.4, 16.5), (7.4, 7.5), (9.7, 7.5)) + bezier((9.7, 7.5), (12, 7.5), (12, 16.5), (14.3, 16.5)) \
        + bezier((14.3, 16.5), (16.6, 16.5), (16.6, 7.5), (19, 7.5))
    r = k * (1.25 if size < 32 else 1.05)               # small sizes need a stronger line
    for x, y in path:
        d.ellipse([x * k - r, y * k - r, x * k + r, y * k + r], fill="#241d00")
    d.line([(x * k, y * k) for x, y in path], fill="#241d00", width=round(2 * r))
    return img.resize((size, size), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    out = Path(__file__).with_name("plotart.ico")
    images = [draw(s) for s in SIZES]
    images[-1].save(out, sizes=[(s, s) for s in SIZES], append_images=images[:-1])
    print(out)
