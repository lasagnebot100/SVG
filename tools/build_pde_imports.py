"""Welche Java-Pakete gehören zu welcher Processing-Bibliothek? → plotart/languages/pde_imports.json

    python tools/build_pde_imports.py          # neue Bibliotheken ergänzen
    python tools/build_pde_imports.py --alle   # alle neu auswerten

Lädt die Bibliotheken der offiziellen Liste und liest nur die Paketnamen aus ihrer JAR-Datei. Nicht erreichbare
Bibliotheken behalten ihren bisherigen Eintrag. MANUAL nennt bekannte Pakete von Seiten, die oft ausfallen.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from plotart.languages import pde_libs as L  # noqa: E402

LIMIT = 90 * 1024 * 1024
MANUAL = {"ControlP5": ["controlP5"], "PeasyCam": ["peasy"], "Geomerative": ["geomerative"], "Minim": ["ddf.minim"],
          "G4P": ["g4p_controls"], "Shapes 3D": ["shapes3d"], "Fisica": ["fisica"], "oscP5": ["oscP5", "netP5"],
          "The MidiBus": ["themidibus"], "BlobDetection": ["blobDetection"], "Ani": ["de.looksgood.ani"],
          "Keystone": ["deadpixel.keystone"], "Sprites": ["sprites"], "Video Export": ["com.hamoid"],
          "OBJExport": ["nervoussystem.obj"], "GifAnimation": ["gifAnimation"], "XYscope": ["xyscope"],
          "Video Library for Processing 4": ["processing.video"], "OpenCV for Processing": ["gab.opencv"],
          "Deep Vision": ["ch.bildspur.vision"]}
# third-party code packed into a library's own JAR
FOREIGN = ("com.google.gson", "com.sun", "org.bytedeco", "redis.clients", "be.hogent", "development", "ch.ethz", "com.github",
           "com.gihub", "org.apache", "net.jafama", "org.jgrapht", "org.locationtech",
           "com.google.common", "com.google.errorprone", "com.google.j2objc", "it.unimi", "it.rambow", "org.checkerframework",
           "net.metaopt", "almadina", "org.intel")


def tops(found: set[str]) -> list[str]:
    found = {p for p in found if p and not any(L._covers(b, p) for b in L._BUILTIN + FOREIGN)}
    return sorted(p for p in found if not any(p != o and p.startswith(o + ".") for o in found))[:30]


def scan(entry: dict) -> list[str]:
    with L._open(entry["download"], 25) as r, tempfile.TemporaryFile() as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
            if f.tell() > LIMIT:
                raise OSError("zu groß")
        with zipfile.ZipFile(f) as z:
            names = z.namelist()
            roots = L._roots(names)
            found = set()
            for root, name in roots.items():      # only the library's own JAR, not the ones it brings along
                jars = [n for n in names if re.fullmatch(re.escape(root) + r"library/[^/]+\.jar", n)]
                own = [n for n in jars if n.endswith(f"/{name}.jar")] or jars[:1]
                for n in own:
                    found |= L.jar_packages(io.BytesIO(z.read(n)))
            return tops(found)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--alle", action="store_true")
    args = ap.parse_args()
    old, new = L.packages(), {}

    def one(entry):
        if entry["id"] in old and not args.alle:
            return entry, old[entry["id"]]["packages"], "bekannt"
        try:
            return entry, scan(entry), "gelesen"
        except Exception as exc:  # noqa: BLE001 – one broken download must not stop the rest
            return entry, old.get(entry["id"], {}).get("packages") or MANUAL.get(entry["name"], []), f"{type(exc).__name__}: {exc}"

    with ThreadPoolExecutor(12) as pool:
        for entry, found, note in pool.map(one, L.catalogue(refresh=True)):
            if found:
                new[entry["id"]] = {"name": entry["name"], "packages": found}
            print(f"{'✓' if found else '–'} {entry['name']}: {', '.join(found)} ({note[:80]})")
    L.PACKAGES_FILE.write_text("{\n" + ",\n".join(f"{json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}"
                               for k, v in new.items()) + "\n}\n", encoding="utf-8")
    print(f"{len(new)} Bibliotheken")


if __name__ == "__main__":
    main()
