"""„Was ist neu“: reads CHANGELOG.md, the only source for the Studio and the releases on GitHub."""
from __future__ import annotations

import re
from pathlib import Path

PATH = Path(__file__).with_name("CHANGELOG.md")
KINDS = ("Neu", "Verbessert", "Behoben")
HEAD = re.compile(r"## (\d+\.\d+\.\d+) – (.+) \((.+)\)")


def read_items(text: str, where: str = "CHANGELOG.md") -> list[dict]:
    """[{"kind": "Neu", "items": [{"name", "text"}]}] from „### Neu“ headings and „- **Name:** Text“ lines."""
    groups: list[dict] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("### ") and line[4:] in KINDS:
            groups.append({"kind": line[4:], "items": []})
        elif groups and (m := re.fullmatch(r"- \*\*(.+?)\*\*\s*(.*)", line)):
            groups[-1]["items"].append({"name": m[1], "text": m[2]})
        else:
            raise ValueError(f"{where}: Zeile nicht verstanden: {line!r} (erwartet: „### Neu“ oder „- **Name:** Text“)")
    return groups


def releases(text: str | None = None) -> list[dict]:
    """All versions, newest first: {"version", "title", "date", "groups"}."""
    text = PATH.read_text(encoding="utf-8") if text is None else text
    out = []
    for part in re.split(r"^(?=## )", text, flags=re.M)[1:]:
        head, _, body = part.partition("\n")
        m = HEAD.fullmatch(head.strip())
        if not m:
            raise ValueError(f"CHANGELOG.md: Überschrift nicht verstanden: {head!r}")
        out.append({"version": m[1], "title": m[2], "date": m[3], "groups": read_items(body, m[1])})
    return out
