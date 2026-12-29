"""Webcam und Sensoren: Der Browser liest die Geräte, hier landet nur der letzte Stand.

Das Studio schickt bei jedem Aufruf das letzte Kamerabild (JPEG) und die letzten Messwerte mit (static/extras.js).
Ohne Kamera zeigt webcam() ein Beispielbild, ohne Sensor liefert sensor() den Ersatzwert. So läuft jede Skizze überall.
"""
from __future__ import annotations

import base64
import binascii

CAMERA: dict = {"key": None, "jpg": None, "img": None, "motion": (0.5, 0.5, 0.0)}
SENSORS: dict[str, float] = {}
MAX_IMAGE = 3_000_000                  # Zeichen (Base64); das Studio schickt rund 30 000


def set_camera(data):
    """{"jpg": "<base64>", "motion": [x, y, amount]} or None (camera off)."""
    if not isinstance(data, dict) or not isinstance(data.get("jpg"), str) or len(data["jpg"]) > MAX_IMAGE:
        CAMERA.update(key=None, jpg=None, img=None, motion=(0.5, 0.5, 0.0))
        return
    if data["jpg"] != CAMERA["key"]:
        try:
            CAMERA.update(key=data["jpg"], jpg=base64.b64decode(data["jpg"], validate=True), img=None)
        except (ValueError, binascii.Error):
            return set_camera(None)
    try:
        x, y, amount = (max(0.0, min(1.0, float(v))) for v in data.get("motion") or (0.5, 0.5, 0.0))
    except (TypeError, ValueError):
        x, y, amount = 0.5, 0.5, 0.0
    CAMERA["motion"] = (x, y, amount)


def set_sensors(data):
    SENSORS.clear()
    for name, value in (data.items() if isinstance(data, dict) else ()):
        try:
            SENSORS[str(name)] = float(value)
        except (TypeError, ValueError):
            pass


def camera_image(mirror: bool = True):
    """The latest picture as Img (a fresh copy, so filters do not pile up)."""
    from .raster import Img, load_image
    if CAMERA["jpg"] is None:
        return load_image("beispiel:portrait")
    from PIL import Image, ImageOps
    if CAMERA["img"] is None:
        import io
        im = Image.open(io.BytesIO(CAMERA["jpg"]))
        im.load()
        CAMERA["img"] = im.convert("RGB")
    im = CAMERA["img"]
    img = Img(ImageOps.mirror(im) if mirror else im.copy())
    img.live = True
    return img


def sensor_value(name, default: float, low, high) -> float:
    key = str(name)
    if key not in SENSORS and isinstance(name, int) and 0 <= name < len(SENSORS):
        key = list(SENSORS)[name]
    v = SENSORS.get(key)
    if v is None:
        return float(default)
    if low is None or high is None or low == high:
        return v
    return max(0.0, min(1.0, (v - low) / (high - low)))
