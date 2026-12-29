"""Automatische Sicherungen des Studios: nach einem Absturz oder Stromausfall ist nichts weg.

Das Studio schickt alle paar Sekunden den Stand (Code, Seed, Regler), auch wenn die Skizze noch nie gespeichert
wurde. Er liegt in skizzen/.plotart/sicherung/ als eine JSON-Datei je Zeitabschnitt: Innerhalb von fünf Minuten
wird dieselbe Datei erneuert, danach beginnt eine neue. So gibt es immer den letzten Stand und einen groben Verlauf.
"""
from __future__ import annotations

import json
import re
import threading
import time
from datetime import datetime
from pathlib import Path

SLOT_SECONDS = 5 * 60
KEEP_FILES = 80
KEEP_DAYS = 60
MAX_BYTES = 5 * 1024 * 1024
_NAME = re.compile(r"^\d{8}-\d{6}_[0-9a-z]{1,16}\.json$")
_LOCK = threading.Lock()


class BackupError(Exception):
    pass


def folder_of(sketches) -> Path:
    return Path(sketches) / ".plotart" / "sicherung"


def _read(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) and isinstance(data.get("source"), str) else None
    except (OSError, ValueError):
        return None


def _files(folder: Path) -> list[Path]:
    return sorted((p for p in folder.glob("*.json") if _NAME.match(p.name)), reverse=True) if folder.is_dir() else []


def put(sketches, state: dict, session: str, now: float | None = None) -> dict:
    """Save the current state of one Studio window. Unchanged code, seed and sliders are not written again."""
    now = time.time() if now is None else now
    session = re.sub(r"[^0-9a-z]", "", str(session).lower())[:16] or "x"
    source = state.get("source")
    if not isinstance(source, str) or not source.strip():
        raise BackupError("Nichts zu sichern")
    entry = {"time": now, "title": str(state.get("title") or "")[:120], "file": state.get("file") or None,
             "lang": str(state.get("lang") or "python"), "source": source, "seed": int(state.get("seed") or 1),
             "params": state.get("params") if isinstance(state.get("params"), dict) else {},
             "keys": state.get("keys") if isinstance(state.get("keys"), dict) else {}}
    text = json.dumps(entry, ensure_ascii=False)
    if len(text) > MAX_BYTES:
        raise BackupError("Die Skizze ist zu groß für die automatische Sicherung")
    folder = folder_of(sketches)
    with _LOCK:
        folder.mkdir(parents=True, exist_ok=True)
        files = _files(folder)
        mine = next((p for p in files if p.stem.endswith("_" + session)), None)
        if mine is not None:
            old = _read(mine)
            if old and all(old.get(k) == entry[k] for k in ("source", "seed", "params", "keys", "file", "lang")):
                return {"id": mine.name, "time": old["time"], "same": True}
            started = datetime.strptime(mine.name[:15], "%Y%m%d-%H%M%S").timestamp()
            # another sketch, or the slot is over: keep the old state and begin a new file
            if now - started > SLOT_SECONDS or not old or old.get("file") != entry["file"] \
                    or old.get("title") != entry["title"]:
                mine = None
        if mine is None:
            mine = folder / f"{datetime.fromtimestamp(now):%Y%m%d-%H%M%S}_{session}.json"
        tmp = mine.with_suffix(".tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(mine)                           # atomic: a crash while writing leaves the older state intact
        for i, p in enumerate(_files(folder)):
            if i >= KEEP_FILES or now - p.stat().st_mtime > KEEP_DAYS * 86400:
                p.unlink(missing_ok=True)
    return {"id": mine.name, "time": now}


def entries(sketches) -> list[dict]:
    """All states, newest first, without the code itself."""
    out = []
    for p in _files(folder_of(sketches)):
        d = _read(p)
        if d:
            out.append({"id": p.name, "time": d.get("time") or p.stat().st_mtime, "title": d.get("title") or "",
                        "file": d.get("file"), "lang": d.get("lang") or "python", "lines": d["source"].count("\n") + 1})
    return sorted(out, key=lambda e: -e["time"])


def load(sketches, name: str) -> dict:
    if not _NAME.match(name or ""):
        raise BackupError("Diese Sicherung gibt es nicht")
    data = _read(folder_of(sketches) / name)
    if data is None:
        raise BackupError("Diese Sicherung gibt es nicht oder sie ist beschädigt")
    return {"id": name, **data}
