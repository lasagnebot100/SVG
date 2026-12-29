"""Neue Version anlegen: sammelt docs/neu/*.md, schreibt plotart/CHANGELOG.md und die Versionsnummer.

    python tools/release.py 2.0.0 "Titel der Version"    # neue Version
    python tools/release.py --notes notizen.md           # Text der neuesten Version für GitHub, Nummer und Titel auf der Konsole
"""
from __future__ import annotations

import argparse
import datetime
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from plotart import changelog  # noqa: E402

MONTHS = "Jänner Februar März April Mai Juni Juli August September Oktober November Dezember".split()


def collect(folder: Path) -> tuple[str, list[Path]]:
    """All notes in one text, grouped by kind."""
    files = sorted(p for p in folder.glob("*.md") if p.name != "LIESMICH.md")
    found: dict[str, list[str]] = {k: [] for k in changelog.KINDS}
    for path in files:
        for group in changelog.read_items(path.read_text(encoding="utf-8"), path.name):
            found[group["kind"]] += [f"- **{i['name']}** {i['text']}".rstrip() for i in group["items"]]
    return "\n\n".join(f"### {k}\n" + "\n".join(lines) for k, lines in found.items() if lines), files


def release(version: str, title: str, root: Path = ROOT, today: datetime.date | None = None) -> None:
    log, init = root / "plotart/CHANGELOG.md", root / "plotart/__init__.py"
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise SystemExit(f"Keine gültige Versionsnummer: {version}")
    text = log.read_text(encoding="utf-8")
    newest = changelog.releases(text)[0]["version"]
    if tuple(map(int, version.split("."))) <= tuple(map(int, newest.split("."))):
        raise SystemExit(f"{version} muss höher sein als {newest}.")
    body, files = collect(root / "docs/neu")
    if not body:
        raise SystemExit("In docs/neu/ steht noch nichts. Ohne Beschreibung keine neue Version.")
    d = today or datetime.date.today()
    entry = f"## {version} – {title} ({d.day}. {MONTHS[d.month - 1]} {d.year})\n\n{body}\n\n"
    at = text.index("\n## ") + 1
    text = text[:at] + entry + text[at:]
    changelog.releases(text)                                   # raises when the result cannot be read
    log.write_text(text, encoding="utf-8", newline="\n")
    code = init.read_text(encoding="utf-8")
    init.write_text(re.sub(r'__version__ = "[^"]+"', f'__version__ = "{version}"', code), encoding="utf-8", newline="\n")
    for path in files:
        path.unlink()


def notes() -> tuple[str, str, str]:
    """Version, title and Markdown text of the newest entry."""
    newest = changelog.releases()[0]
    text = "\n\n".join(f"### {g['kind']}\n" + "\n".join(f"- **{i['name']}** {i['text']}".rstrip() for i in g["items"])
                       for g in newest["groups"])
    return newest["version"], newest["title"], text + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("version", nargs="?")
    ap.add_argument("title", nargs="?")
    ap.add_argument("--notes", metavar="DATEI")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if args.notes:
        version, title, text = notes()
        Path(args.notes).write_text(text, encoding="utf-8", newline="\n")
        print(f"{version} – {title}")
    elif args.version and args.title:
        release(args.version, args.title)
        print(f"✓ Version {args.version}: plotart/CHANGELOG.md und plotart/__init__.py geschrieben")
    else:
        ap.error("Version und Titel angeben, z. B. 2.1.0 \"Neue Muster\"")


if __name__ == "__main__":
    main()
