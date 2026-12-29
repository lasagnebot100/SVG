"""Kunstdruck: hochwertige Drucke aus einer Skizze, fürs Fine-Art-Labor, die Druckerei oder den eigenen Drucker.

raster.py   Bild in Druckgröße, gerechnet in Gleitkommazahlen (16 Bit ohne Streifen in Verläufen)
coverage.py Kanten: exakt berechnete Fläche jedes Bildpunkts
color.py    Farbprofile, Druckvorschau, nicht druckbare Farben, CMYK mit begrenztem Farbauftrag
compose.py  Blatt zusammensetzen, Beschnitt füllen
layout.py   Papier, Rand, Passepartout, Beschriftung
tiff.py     TIFF mit 8 oder 16 Bit
pdfx.py     PDF/X-4 und PDF/X-1a, als Vektoren oder als Bild
check.py    Prüfung vor dem Druck
sheets.py   Probedruck, Zertifikat, Verzeichnis der Edition
job.py      Einstellungen → Dateien, Vorschau
console.py  plotart druck
"""


class PrintJobError(ValueError):
    """Etwas an den Einstellungen passt nicht; die Meldung ist für Menschen gedacht."""


def need_packages():
    """numpy and Pillow, or a friendly message."""
    try:
        import numpy  # noqa: F401
        from PIL import Image  # noqa: F401
    except ImportError:
        raise PrintJobError("Der Kunstdruck braucht Pillow und numpy: pip install Pillow numpy") from None
