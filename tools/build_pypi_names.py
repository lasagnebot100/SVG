"""Schreibt plotart/pypi_names.txt: die 15 000 meistgeladenen Pakete von pypi.org für die Paketsuche im Studio.

    python tools/build_pypi_names.py

Quelle: https://github.com/hugovk/top-pypi-packages (monatlich neu). pypi.org selbst bietet keine Suche für Programme an.
"""
import json
import urllib.request
from pathlib import Path

URL = "https://raw.githubusercontent.com/hugovk/top-pypi-packages/main/top-pypi-packages.min.json"

if __name__ == "__main__":
    rows = json.load(urllib.request.urlopen(URL, timeout=60))["rows"]
    target = Path(__file__).resolve().parent.parent / "plotart/pypi_names.txt"
    target.write_text("\n".join(r["project"] for r in rows) + "\n", encoding="utf-8", newline="\n")
    print(f"✓ {target.name}: {len(rows)} Namen")
