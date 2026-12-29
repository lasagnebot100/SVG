"""Sketch files on disk (desktop): list, load, save, organise – confined to one folder.

Names may contain subfolders ("Serie/wellen.py"). Everything about a sketch lives in .plotart/ under the same
relative name: favourites (.json), earlier versions (verlauf/), preview picture (bilder/), trash (papierkorb/).
Every sketch also has a number that stays with it when it is renamed or moved (.nummern.json).
"""
from __future__ import annotations

import base64
import json
import re
import secrets
import shutil
import threading
import time
from datetime import datetime
from pathlib import Path

_NAME = re.compile(r"^[\w äöüÄÖÜß.\-]{1,80}\.py$")
_VERSION = re.compile(r"^\d{8}-\d{6}-\d{6}\.py$")
MAX_VERSIONS = 50
_FOLDER = re.compile(r"^[\w äöüÄÖÜß\-][\w äöüÄÖÜß.\-]{0,59}$")
_RESERVED = {"daten", "con", "prn", "aux", "nul", *(f"{d}{i}" for d in ("com", "lpt") for i in range(1, 10))}
_TRASH_ID = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{6}$")
MAX_DEPTH = 4
MAX_THUMB = 400_000


class SketchFileError(Exception):
    pass


class SketchFolder:
    def __init__(self, folder: str | Path):
        self.dir = Path(folder).resolve()
        self._lock = threading.Lock()

    def _folder(self, folder: str) -> Path:
        """A subfolder ("" = the sketch folder itself); the path never leaves the sketch folder."""
        parts = [p.strip() for p in (folder or "").replace("\\", "/").split("/") if p.strip()]
        for p in parts:
            if not _FOLDER.match(p) or p.endswith(".") or p.split(".")[0].lower() in _RESERVED:
                raise SketchFileError("Ungültiger Ordnername – erlaubt sind Buchstaben, Ziffern, Leerzeichen, - _ . "
                                      "(„daten“ ist für Bilder und Töne reserviert)")
        if len(parts) > MAX_DEPTH:
            raise SketchFileError(f"Höchstens {MAX_DEPTH} Ordner ineinander")
        path = self.dir.joinpath(*parts)
        if path.resolve() != path:                 # a link inside the folder could lead outside
            raise SketchFileError("Ungültiger Ordner")
        return path

    def _path(self, name: str) -> Path:
        name = (name or "").strip().replace("\\", "/")
        absolute = name.startswith("/")            # "/etc/passwd" is not a sketch in the folder "etc"
        folder, _, name = name.rpartition("/")
        name = name.strip()
        if not name.endswith(".py"):
            name += ".py"
        if not _NAME.match(name) or name.startswith(".") or absolute:
            raise SketchFileError("Ungültiger Dateiname – erlaubt sind Buchstaben, Ziffern, Leerzeichen, - _ .")
        parent = self._folder(folder)
        path = parent / name
        if path.resolve().parent != parent:        # a link could lead outside
            raise SketchFileError("Ungültiger Dateiname")
        return path                                # not resolved: Windows would swap in the old upper/lower case

    def rel(self, path: Path) -> str:
        return path.relative_to(self.dir).as_posix()

    def folders(self) -> list[str]:
        """All subfolders with forward slashes, sorted (without daten/ and hidden ones)."""
        out = []

        def walk(d: Path, depth: int):
            try:
                subs = sorted((p for p in d.iterdir() if p.is_dir() and not p.is_symlink()), key=lambda p: p.name.lower())
            except OSError:
                return
            for p in subs:
                if _FOLDER.match(p.name) and p.name.lower() not in _RESERVED and p.name != "__pycache__":
                    out.append(self.rel(p))
                    if depth < MAX_DEPTH:
                        walk(p, depth + 1)
        if self.dir.exists():
            walk(self.dir, 1)
        return out

    def list(self) -> list[dict]:
        files = []
        for folder in ["", *self.folders()]:
            d = self.dir / folder
            files += [p for p in d.glob("*.py") if p.is_file()] if d.exists() else []
        files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        numbers = self.numbers([self.rel(p) for p in reversed(files)])         # the oldest one is number 1
        return [{"name": self.rel(p), "mtime": p.stat().st_mtime, "size": p.stat().st_size, "nr": numbers.get(self.rel(p))} for p in files]

    # ------------------------------------------------------------- numbers: given once, never reused
    def numbers(self, names: list[str] = (), change=None) -> dict[str, int]:
        """{"wellen.py": 7}; names without a number get the next free one. change(works) edits the list."""
        path = self.dir / ".plotart" / ".nummern.json"         # no sketch can be called that, so no clash with favourites
        with self._lock:
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                works = {str(k): int(v) for k, v in data["works"].items()}
                free = max([int(data["next"]), *(n + 1 for n in works.values())])
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                works, free = {}, 1
            before = dict(works)
            if change:
                change(works)
            for name in names:
                if name not in works:
                    works[name], free = free, free + 1
            if works != before:
                try:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    tmp = path.with_suffix(".tmp")
                    tmp.write_text(json.dumps({"next": free, "works": works}, ensure_ascii=False, indent=1), encoding="utf-8")
                    tmp.replace(path)
                except OSError:
                    pass                                       # read-only folder: numbers for this session only
        return works

    def load(self, name: str) -> dict:
        path = self._path(name)
        if not path.exists():
            raise SketchFileError(f"{path.name} gibt es nicht")
        return {"name": self.rel(path), "source": path.read_text(encoding="utf-8"), "mtime": path.stat().st_mtime}

    def save(self, name: str, source: str, overwrite: bool = True, auto: bool = False,
             expect: float | None = None) -> dict:
        """auto=True: saved by the Studio while typing. Then an earlier version is kept every five minutes at most.
        expect: time of the file as the Studio knows it. Changed by another program since then → nothing is written."""
        path = self._path(name)
        if path.exists() and not overwrite:
            raise SketchFileError(f"{path.name} existiert bereits")
        if expect and path.exists() and path.stat().st_mtime > float(expect) + 1e-6:
            return {"name": self.rel(path), "changed": True}
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            old = path.read_text(encoding="utf-8")
            if old != source and not (auto and self._archived_lately(path)):
                self._archive(path, old)
        tmp = path.with_suffix(".py.tmp")
        tmp.write_text(source, encoding="utf-8")
        tmp.replace(path)                       # atomic: editors never see half a file
        return {"name": self.rel(path), "mtime": path.stat().st_mtime}

    # ------------------------------------------------------------- history
    def _history_dir(self, path: Path) -> Path:
        return self.dir / ".plotart" / "verlauf" / path.relative_to(self.dir).with_suffix("")

    def _archived_lately(self, path: Path) -> bool:
        hdir = self._history_dir(path)
        return hdir.exists() and any(time.time() - p.stat().st_mtime < 300 for p in hdir.glob("*.py"))

    def _archive(self, path: Path, source: str):
        hdir = self._history_dir(path)
        hdir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y%m%d-%H%M%S")
        # running number per second instead of microseconds: time.time() on Windows/Python 3.11 only
        # ticks every ~15.6 ms, so quick saves got the same name and overwrote each other
        taken = [int(p.name[16:22]) for p in hdir.glob(f"{stamp}-*.py") if _VERSION.match(p.name)]
        seq = max(taken) + 1 if taken else 0
        (hdir / f"{stamp}-{seq:06d}.py").write_text(source, encoding="utf-8")
        versions = sorted(hdir.glob("*.py"))
        for old in versions[:-MAX_VERSIONS]:
            old.unlink()

    def history(self, name: str) -> list[dict]:
        """Earlier versions (newest first)."""
        path = self._path(name)
        hdir = self._history_dir(path)
        if not hdir.exists():
            return []
        out = []
        for p in sorted(hdir.glob("*.py"), reverse=True):
            if _VERSION.match(p.name):
                t = datetime.strptime(p.name[:15], "%Y%m%d-%H%M%S")
                out.append({"version": p.name, "time": t.strftime("%d.%m.%Y %H:%M:%S"), "size": p.stat().st_size})
        return out

    def history_load(self, name: str, version: str) -> dict:
        path = self._path(name)
        if not _VERSION.match(version or ""):
            raise SketchFileError("Ungültige Version")
        vpath = self._history_dir(path) / version
        if not vpath.exists():
            raise SketchFileError("Version nicht gefunden")
        return {"name": self.rel(path), "version": version, "source": vpath.read_text(encoding="utf-8")}

    # ------------------------------------------------------------- favourites (per sketch)
    def _meta_path(self, path: Path) -> Path:
        return self.dir / ".plotart" / path.relative_to(self.dir).with_suffix(".json")

    def meta_load(self, name: str) -> dict:
        mp = self._meta_path(self._path(name))
        if not mp.exists():
            return {"favorites": []}
        try:
            return json.loads(mp.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {"favorites": []}

    def meta_save(self, name: str, meta: dict) -> dict:
        mp = self._meta_path(self._path(name))
        mp.parent.mkdir(parents=True, exist_ok=True)
        tmp = mp.with_suffix(".tmp")
        tmp.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(mp)
        return {"ok": True}

    def stat(self, name: str) -> dict:
        path = self._path(name)
        return {"name": self.rel(path), "exists": path.exists(),
                "mtime": path.stat().st_mtime if path.exists() else None}

    # ------------------------------------------------------------- preview pictures (made by the Studio when saving)
    def _thumb_path(self, path: Path) -> Path:
        return self.dir / ".plotart" / "bilder" / path.relative_to(self.dir).with_suffix(".jpg")

    def thumb_save(self, name: str, data: str) -> dict:
        path = self._path(name)
        try:
            raw = base64.b64decode(data or "", validate=True)
        except ValueError:
            raise SketchFileError("Ungültiges Vorschaubild") from None
        if not raw.startswith(b"\xff\xd8") or len(raw) > MAX_THUMB:
            raise SketchFileError("Ungültiges Vorschaubild")
        tp = self._thumb_path(path)
        tp.parent.mkdir(parents=True, exist_ok=True)
        tp.write_bytes(raw)
        return {"ok": True}

    def thumbs(self, names: list) -> dict:
        """{"name": base64 JPEG} for those that have a picture not older than the sketch."""
        out = {}
        for name in names[:60]:
            path = self._path(str(name))
            tp = self._thumb_path(path)
            if path.exists() and tp.exists() and tp.stat().st_mtime >= path.stat().st_mtime - 1:
                out[self.rel(path)] = base64.b64encode(tp.read_bytes()).decode()
        return out

    # ------------------------------------------------------------- organise: rename, move, copy, folders
    def _extras(self, path: Path) -> list[Path]:
        """What belongs to a sketch besides the .py: favourites, earlier versions, preview picture."""
        return [self._meta_path(path), self._history_dir(path), self._thumb_path(path)]

    def move(self, name: str, to: str) -> dict:
        src, dst = self._path(name), self._path(to)
        if not src.is_file():
            raise SketchFileError(f"{self.rel(src)} gibt es nicht")
        same = dst.exists() and src.samefile(dst)              # only upper/lower case changed (Windows, macOS)
        if dst.exists() and not same:
            raise SketchFileError(f"{self.rel(dst)} gibt es schon")
        if str(src) == str(dst):                               # Path would ignore case on Windows
            return self.stat(name)
        dst.parent.mkdir(parents=True, exist_ok=True)
        src.rename(dst)
        if not same:
            for a, b in zip(self._extras(src), self._extras(dst)):
                if a.exists():
                    if b.exists():                             # left over from a sketch deleted outside the Studio
                        self._discard(b)
                    b.parent.mkdir(parents=True, exist_ok=True)
                    a.rename(b)
        old, new = self.rel(src), self.rel(dst)
        self.numbers(change=lambda works: works.update({new: works.pop(old)}) if old in works else None)
        return self.stat(new)

    def copy(self, name: str) -> dict:
        """Duplicate next to the original: „wellen Kopie.py“, „wellen Kopie 2.py“ … (with favourites)."""
        src = self._path(name)
        if not src.is_file():
            raise SketchFileError(f"{self.rel(src)} gibt es nicht")
        stem = re.sub(r" Kopie( \d+)?$", "", src.stem)[:65]
        n = 1
        while (dst := src.with_name(f"{stem} Kopie{f' {n}' if n > 1 else ''}.py")).exists():
            n += 1
        shutil.copyfile(src, dst)
        for a, b in ((self._meta_path(src), self._meta_path(dst)), (self._thumb_path(src), self._thumb_path(dst))):
            if a.is_file():
                b.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(a, b)
        return self.stat(self.rel(dst))

    def folder_new(self, folder: str) -> dict:
        path = self._folder(folder)
        if path == self.dir:
            raise SketchFileError("Der Ordner braucht einen Namen")
        if path.exists():
            raise SketchFileError(f"Den Ordner „{self.rel(path)}“ gibt es schon")
        path.mkdir(parents=True)
        return {"folder": self.rel(path)}

    def folder_remove(self, folder: str) -> dict:
        """Only empty folders – nothing is ever deleted along with one."""
        path = self._folder(folder)
        if path == self.dir or not path.is_dir():
            raise SketchFileError("Diesen Ordner gibt es nicht")
        if any(path.iterdir()):
            raise SketchFileError("Der Ordner ist nicht leer. Verschieb zuerst die Dateien darin.")
        path.rmdir()
        return {"ok": True}

    # ------------------------------------------------------------- trash
    @property
    def _trash(self) -> Path:
        return self.dir / ".plotart" / "papierkorb"

    def _discard(self, path: Path):
        """Move leftovers out of the way instead of deleting them."""
        self._trash.mkdir(parents=True, exist_ok=True)
        path.rename(self._trash / f"rest-{secrets.token_hex(6)}{path.suffix}")

    def trash(self, name: str) -> dict:
        """Into the trash, together with favourites, versions and preview."""
        path = self._path(name)
        if not path.is_file():
            raise SketchFileError(f"{self.rel(path)} gibt es nicht")
        tid = f"{datetime.now():%Y%m%d-%H%M%S}-{secrets.token_hex(3)}"
        box = self._trash / tid
        box.mkdir(parents=True)
        info = {"name": self.rel(path)}
        self.numbers(change=lambda works: info.update(nr=works.pop(info["name"], None)))
        (box / "info.json").write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
        for src, to in zip(self._extras(path), ("favoriten.json", "verlauf", "bild.jpg")):
            if src.exists():
                src.rename(box / to)
        path.rename(box / "skizze.py")
        return {"id": tid, "name": self.rel(path)}

    def _trash_box(self, tid: str) -> Path:
        box = self._trash / (tid or "")
        if not _TRASH_ID.match(tid or "") or not (box / "info.json").is_file():
            raise SketchFileError("Im Papierkorb nicht gefunden")
        return box

    def trash_list(self) -> list[dict]:
        out = []
        for box in sorted(self._trash.glob("*-*-*"), reverse=True) if self._trash.exists() else []:
            if _TRASH_ID.match(box.name) and (box / "info.json").is_file():
                try:
                    name = json.loads((box / "info.json").read_text(encoding="utf-8"))["name"]
                except (json.JSONDecodeError, KeyError, OSError):
                    continue
                t = datetime.strptime(box.name[:15], "%Y%m%d-%H%M%S")
                out.append({"id": box.name, "name": name, "time": t.strftime("%d.%m.%Y %H:%M")})
        return out

    def trash_restore(self, tid: str) -> dict:
        box = self._trash_box(tid)
        info = json.loads((box / "info.json").read_text(encoding="utf-8"))
        name = info["name"]
        path = self._path(name)
        base, n = path, 2
        while path.exists():                                  # meanwhile there is a new sketch with this name
            path = base.with_name(f"{base.stem[:70]} {n}.py")
            n += 1
        path.parent.mkdir(parents=True, exist_ok=True)
        (box / "skizze.py").rename(path)
        for dst, src in zip(self._extras(path), ("favoriten.json", "verlauf", "bild.jpg")):
            if (box / src).exists():
                if dst.exists():
                    self._discard(dst)
                dst.parent.mkdir(parents=True, exist_ok=True)
                (box / src).rename(dst)
        shutil.rmtree(box)
        if isinstance(info.get("nr"), int):
            self.numbers(change=lambda works: works.setdefault(self.rel(path), info["nr"]))
        return self.stat(self.rel(path))

    def trash_empty(self) -> dict:
        """Delete for good – the Studio asks before."""
        n = len(self.trash_list())
        if self._trash.exists():
            shutil.rmtree(self._trash)
        return {"count": n}
