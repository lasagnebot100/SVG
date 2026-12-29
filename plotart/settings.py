"""Persönliche Einstellungen des Studios: Tastenkürzel, Codebausteine, Arbeitsbereiche.

Am Computer liegen sie in skizzen/.plotart/einstellungen.json. Damit gelten sie in jedem Browser und wandern mit,
wenn der Skizzen-Ordner auf einen anderen Computer kopiert wird.
"""
from __future__ import annotations

import json
from pathlib import Path

KEYS = {"shortcuts": dict, "snippets": list, "workspaces": dict}
MAX_BYTES = 1024 * 1024


def file_of(folder) -> Path:
    return Path(folder) / ".plotart" / "einstellungen.json"


def clean(data) -> dict:
    """Only the known areas with the expected type; the Studio checks the entries themselves."""
    data = data if isinstance(data, dict) else {}
    return {k: data[k] for k, kind in KEYS.items() if isinstance(data.get(k), kind)}


def load(folder) -> dict:
    try:
        return clean(json.loads(file_of(folder).read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return {}


def save(folder, data) -> dict:
    """Areas that are missing in `data` keep their saved state."""
    new, path = {**load(folder), **clean(data)}, file_of(folder)
    text = json.dumps(new, ensure_ascii=False, indent=1)
    if len(text) > MAX_BYTES:
        raise ValueError("Die Einstellungen sind zu groß")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)
    return new
