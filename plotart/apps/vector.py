"""Work on the drawing in Inkscape, Illustrator or Affinity while the sketch stays the original.

    daten/<name>_vektor.svg            the file to edit; save it there and plotart notices
    daten/<name>_aenderungen.json      what was changed, used by apply_edits() at the end of the sketch
    .plotart/austausch/<name>.svg      the file as plotart wrote it, to compare with

Always compared with the file as it was opened, so saving ten times does not add up ten times.
"""
from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path

from ..sketch.core import SketchError
from ..sketch.data import DataError
from ..sketch.edits import diff, is_empty, load_edits, merge, summary

POLL = 0.7


def edits_name(stem: str) -> str:
    return f"{stem}_aenderungen.json"


def uses_edits(source: str, stem: str) -> bool:
    return re.search(r"^[^#\n]*apply_edits\(\s*[\"']" + re.escape(edits_name(stem)) + r"[\"']", source, re.M) is not None


class Exchange:
    """The files that are open in another program. One thread looks after all of them."""

    def __init__(self, folder: Path, on_change=lambda msg: None):
        self.folder, self.on_change = Path(folder), on_change
        self.lock = threading.RLock()
        self.open: dict[str, tuple] = {}             # stem → (time and size) of the version handled last
        self.thread = None
        self.closing = threading.Event()

    def path(self, stem: str) -> Path:
        return self.folder / "daten" / f"{stem}_vektor.svg"

    def _kept(self, stem: str) -> Path:
        return self.folder / ".plotart" / "austausch" / f"{stem}.svg"

    @staticmethod
    def _stamp(path: Path):
        s = path.stat()
        return s.st_mtime_ns, s.st_size

    def begin(self, stem: str, svg: str, source: str = "") -> dict:
        with self.lock:
            path, kept = self.path(stem), self._kept(stem)
            path.parent.mkdir(parents=True, exist_ok=True)
            backup = None
            if path.exists() and self.open.get(stem) != self._stamp(path):
                old = path.read_bytes()
                if old != svg.encode() and not (kept.exists() and kept.read_bytes() == old):
                    backup = path.with_name(f"{stem}_vektor_alt.svg")      # maybe work nobody fetched yet
                    backup.write_bytes(old)
            self._keep(stem, kept, svg, source)
            path.write_text(svg, encoding="utf-8")
            self.open[stem] = self._stamp(path)
            self._watch()
        return {"file": str(path), "backup": backup.name if backup else None}

    def fetch(self, stem: str) -> dict:
        """Compare now: {"edits": file name, "summary", "empty"}."""
        path, kept = self.path(stem), self._kept(stem)
        if not path.exists() or not kept.exists():
            raise SketchError("Zu dieser Skizze ist noch keine Datei angelegt. Bitte zuerst öffnen.")
        with self.lock:
            stamp = self._stamp(path)
            out = self._compare(stem, kept, path.read_text(encoding="utf-8-sig", errors="replace"))
            self.open[stem] = stamp
        return out

    def _compare(self, stem: str, kept: Path, now: str) -> dict:
        change = diff(kept.read_text(encoding="utf-8"), now)
        before = json.loads(kept.with_suffix(".json").read_text(encoding="utf-8"))
        total = merge(before, change) if before else change
        target = self.path(stem).with_name(edits_name(stem))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps({k: v for k, v in total.items() if k != "skipped"}, ensure_ascii=False,
                                     separators=(",", ":")) + "\n", encoding="utf-8")
        return {"stem": stem, "edits": target.name, "summary": summary(change), "empty": is_empty(total),
                "skipped": change.get("skipped", 0)}

    # a program with a connection of its own (Figma) needs no file to edit, only the version it was given
    def lend(self, stem: str, svg: str, source: str = ""):
        with self.lock:
            self._keep(stem, self._kept(stem + "_figma"), svg, source)

    def lent(self, stem: str) -> bool:
        return self._kept(stem + "_figma").exists()

    def take_back(self, stem: str, svg: str) -> dict:
        with self.lock:
            return self._compare(stem, self._kept(stem + "_figma"), svg)

    def _keep(self, stem: str, kept: Path, svg: str, source: str):
        """What plotart handed out, and the changes that were in the picture already."""
        kept.parent.mkdir(parents=True, exist_ok=True)
        before = load_edits(str(self.path(stem).with_name(edits_name(stem)))) if uses_edits(source, stem) else {}
        kept.write_text(svg, encoding="utf-8")
        kept.with_suffix(".json").write_text(json.dumps(before), encoding="utf-8")

    def _watch(self):
        if self.thread is None:
            self.thread = threading.Thread(target=self._run, daemon=True, name="vector-exchange")
            self.thread.start()

    def _run(self):
        waiting: dict[str, tuple] = {}
        while not self.closing.wait(POLL):
            for stem, seen in list(self.open.items()):
                try:
                    stamp = self._stamp(self.path(stem))
                except OSError:                       # deleted, or just being replaced
                    continue
                if stamp == seen:
                    continue
                if waiting.get(stem) != stamp:        # still being written? look again next time
                    waiting[stem] = stamp
                    continue
                waiting.pop(stem, None)
                try:
                    self.on_change({"type": "vector", **self.fetch(stem)})
                except (SketchError, DataError, OSError, ValueError) as exc:
                    self.open[stem] = stamp
                    self.on_change({"type": "vector", "stem": stem, "error": str(exc)})

    def close(self):
        self.closing.set()
