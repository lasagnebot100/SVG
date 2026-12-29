"""Automatische Sicherungen des Studios: nach einem Absturz oder Stromausfall ist nichts weg.

Das Studio schickt alle paar Sekunden den Stand (Code, Seed, Regler), auch wenn die Skizze noch nie gespeichert
wurde. Er liegt in skizzen/.plotart/sicherung/ als eine JSON-Datei je Version: Innerhalb einer Minute wird dieselbe
Datei erneuert, danach beginnt eine neue. Geht etwas kaputt (ok=False), bleibt der letzte funktionierende Stand in
jedem Fall stehen. Ältere Versionen werden ausgedünnt; festgehaltene (mit Namen, Dateiname endet auf .v) nie.
"""
from __future__ import annotations

import json
import re
import threading
import time
from datetime import datetime
from pathlib import Path

SLOT_SECONDS = 60
KEEP_FILES = 400
KEEP_DAYS = 60
THIN = ((86400, 3600), (3600, 600))                 # older than a day: one per hour, older than an hour: one per ten minutes
MAX_THUMB = 60_000
MAX_BYTES = 5 * 1024 * 1024
_NAME = re.compile(r"^\d{8}-\d{6}_[0-9a-z]{1,16}(\.v)?\.json$")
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
             "keys": state.get("keys") if isinstance(state.get("keys"), dict) else {},
             "work": re.sub(r"[^0-9a-z]", "", str(state.get("work") or ""))[:16], "ok": state.get("ok") is not False}
    thumb = state.get("thumb")
    if isinstance(thumb, str) and thumb.startswith("data:image/") and len(thumb) <= MAX_THUMB:
        entry["thumb"] = thumb
    if state.get("saved"):
        entry["saved"] = True
    if len(source) > MAX_BYTES:
        raise BackupError("Die Skizze ist zu groß für die automatische Sicherung")
    folder = folder_of(sketches)
    with _LOCK:
        folder.mkdir(parents=True, exist_ok=True)
        files = _files(folder)
        mine = next((p for p in files if p.stem.endswith("_" + session)), None)
        if mine is not None:
            old = _read(mine)
            if old and all(old.get(k) == entry[k] for k in ("source", "seed", "params", "keys", "file", "lang")):
                if entry.get("saved") and not old.get("saved"):
                    _write(mine, {**old, "saved": True})
                return {"id": mine.name, "time": old["time"], "same": True}
            started = datetime.strptime(mine.name[:15], "%Y%m%d-%H%M%S").timestamp()
            # another sketch, or the slot is over: keep the old state and begin a new file
            if now - started > SLOT_SECONDS or not old or old.get("file") != entry["file"] \
                    or old.get("work", "") != entry["work"] or old.get("saved") or (old.get("ok", True) and not entry["ok"]):
                mine = None
        if mine is None:
            stamp = now
            while True:                             # two versions within one second: the later one gets the next free second
                mine = folder / f"{datetime.fromtimestamp(stamp):%Y%m%d-%H%M%S}_{session}.json"
                if not mine.exists():
                    break
                stamp += 1
        _write(mine, entry)
        _thin(folder, now)
    return {"id": mine.name, "time": now}


def _write(path: Path, entry: dict):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(entry, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)                               # atomic: a crash while writing leaves the older state intact


def _thin(folder: Path, now: float):
    seen, count = set(), 0
    for p in _files(folder):                        # newest first
        if p.stem.endswith(".v"):
            continue
        at = datetime.strptime(p.name[:15], "%Y%m%d-%H%M%S").timestamp()
        step = next((s for age, s in THIN if now - at > age), 0)
        slot = (p.stem[16:], step, int(at // step)) if step else None
        count += 1
        if count > KEEP_FILES or now - at > KEEP_DAYS * 86400 or slot in seen:
            p.unlink(missing_ok=True)
        elif slot:
            seen.add(slot)


def name(sketches, ident: str, label: str) -> dict:
    """Give a version a name: it is then kept until the name is taken away again (empty label)."""
    entry = load(sketches, ident)
    entry.pop("id")
    label = " ".join(str(label or "").split())[:80]
    folder = folder_of(sketches)
    old, stem = folder / ident, ident.removesuffix(".json").removesuffix(".v")
    new = folder / (stem + (".v" if label else "") + ".json")
    with _LOCK:
        _write(new, {**entry, "name": label})
        if new != old:
            old.unlink(missing_ok=True)
    return {"id": new.name, "name": label}


def entries(sketches, file: str | None = None, work: str | None = None) -> list[dict]:
    """All states, newest first, without the code itself. With file or work: this sketch only, complete."""
    out = []
    for p in _files(folder_of(sketches)):
        d = _read(p)
        if d and (file or work):
            if (file and d.get("file") == file) or (work and d.get("work") == work):
                out.append({**d, "id": p.name})
        elif d:
            out.append({"id": p.name, "time": d.get("time") or p.stat().st_mtime, "title": d.get("title") or "",
                        "file": d.get("file"), "lang": d.get("lang") or "python", "lines": d["source"].count("\n") + 1,
                        "name": d.get("name") or "", "thumb": d.get("thumb"), "ok": d.get("ok", True), "work": d.get("work") or ""})
    return sorted(out, key=lambda e: -e["time"])


def load(sketches, name: str) -> dict:
    if not _NAME.match(name or ""):
        raise BackupError("Diese Sicherung gibt es nicht")
    data = _read(folder_of(sketches) / name)
    if data is None:
        raise BackupError("Diese Sicherung gibt es nicht oder sie ist beschädigt")
    return {"id": name, **data}
