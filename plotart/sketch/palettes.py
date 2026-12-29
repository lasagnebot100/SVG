"""Eigene Farbpaletten: speichern, laden und aus einem Foto ermitteln.

Am Computer liegen sie in skizzen/.plotart/paletten.json, im Browser im Speicher des Studios. palette("Name") und
palettes() finden sie wie die eingebauten. Ein exportiertes Bild oder eine Web-Seite nimmt die verwendeten mit.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .color import PALETTES, USER_PALETTES

MAX_COLORS = 24
MAX_NAME = 40


def clean(data) -> dict[str, list[str]]:
    """Only valid entries: {"Name": ["#rrggbb", …]}. Built-in names cannot be replaced."""
    out = {}
    for name, colors in (data.items() if isinstance(data, dict) else ()):
        name = re.sub(r'["\\\r\n\t]', "", str(name)).strip()[:MAX_NAME]
        if not name or name in PALETTES or not isinstance(colors, (list, tuple)):
            continue
        cols = [c.lower() for c in colors if isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c)][:MAX_COLORS]
        if cols:
            out[name] = cols
    return out


def set_user(data):
    """Palettes the next sketch run can use."""
    new = clean(data)
    USER_PALETTES.clear()
    USER_PALETTES.update(new)


def file_of(folder) -> Path:
    return Path(folder) / ".plotart" / "paletten.json"


def load(folder) -> dict[str, list[str]]:
    try:
        return clean(json.loads(file_of(folder).read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError):
        return {}


def save(folder, data) -> dict[str, list[str]]:
    data, path = clean(data), file_of(folder)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)
    return data


def load_near(path) -> dict[str, list[str]]:
    """Palettes for a sketch file: its folder or one of the two folders above (command line)."""
    here = Path(path).resolve().parent
    for folder in (here, *list(here.parents)[:2]):
        if file_of(folder).is_file():
            return load(folder)
    return {}


def used_in(source: str, params: dict | None, palettes: dict) -> dict:
    """The palettes a sketch needs: named in the code or chosen with a slider; all if it lists palettes()."""
    if re.search(r"\bpalettes\s*\(", source):
        return dict(palettes)
    text = source.lower()
    chosen = {v.lower() for v in (params or {}).values() if isinstance(v, str)}
    return {n: c for n, c in palettes.items() if n.lower() in text or n.lower() in chosen}
