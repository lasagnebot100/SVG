"""`plotart druck`: print files on the command line."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from . import PrintJobError, need_packages

FIELDS = {"ziel": "target", "breite": "width", "papier": "paper", "rand": "border", "beschnitt": "bleed", "kante": "edge",
          "passepartout": "mat", "rahmen": "frame", "beschriftung": "caption", "titel": "title", "name": "artist", "jahr": "year",
          "technik": "technique", "papiersorte": "stock", "exemplar": "number", "ea": "ap", "format": "format", "farbraum": "space",
          "dpi": "dpi", "profil": "profile", "umrechnung": "intent", "farbauftrag": "ink_limit", "marken": "marks",
          "heller": "brightness", "probe": "proof", "zertifikat": "certificate", "verzeichnis": "register"}


def add_arguments(sp) -> None:
    sp.add_argument("file", nargs="?", help="Skizzen-Datei oder Name eines Beispiels (z. B. 240)")
    sp.add_argument("-s", "--seed", type=int, default=1)
    sp.add_argument("-p", "--param", action="append", metavar="NAME=WERT", help="Regler-Wert setzen")
    sp.add_argument("--bild", type=int, default=0, metavar="N", help="bei Animationen: dieses Bild")
    sp.add_argument("-o", "--out", default="output", help="Ordner (Standard: output)")
    sp.add_argument("--ordner", default="skizzen", help="Skizzen-Ordner, dort liegen die Profile unter .plotart/profile")
    a = sp.add_argument
    a("--ziel", choices=["labor", "druckerei", "drucker"], default="labor", help="Fine-Art-Labor, Druckerei oder eigener Drucker")
    a("--format", choices=["tiff16", "tiff8", "jpeg", "x4", "x1a", "rgb"], help="Dateiart (Standard: passend zum Ziel)")
    a("--dpi", type=int, help="Auflösung (Standard 300)")
    size = sp.add_argument_group("Größe und Papier")
    size.add_argument("--breite", type=float, metavar="MM", help="Breite des Bildes")
    size.add_argument("--papier", metavar="FORMAT", help='z. B. A3, "30 × 40 cm" oder 35x50 (Standard: Bild plus Rand)')
    size.add_argument("--rand", type=float, metavar="MM")
    size.add_argument("--beschnitt", type=float, metavar="MM")
    size.add_argument("--kante", choices=["auto", "weiter", "zoom", "mirror"], help="wie der Beschnitt entsteht")
    size.add_argument("--passepartout", choices=["kein", "knapp", "luftig"])
    size.add_argument("--rahmen", metavar="FORMAT", help="Rahmen zum Passepartout")
    size.add_argument("--marken", action="store_true", default=None, help="Schnittmarken")
    col = sp.add_argument_group("Farbe")
    col.add_argument("--farbraum", choices=["srgb", "adobe"])
    col.add_argument("--profil", metavar="NAME", help="fogra39, fogra47, fogra51, fogra52 oder eine ICC-Datei")
    col.add_argument("--umrechnung", choices=["relativ", "perzeptiv"])
    col.add_argument("--farbauftrag", type=float, metavar="PROZENT", help="höchstens so viel Farbe (Standard 300)")
    col.add_argument("--heller", type=float, metavar="PROZENT")
    col.add_argument("--profile", action="store_true", help="alle Farbprofile auflisten")
    col.add_argument("--profil-holen", choices=["fogra51", "fogra52"], help="Profil von der ICC-Seite laden")
    col.add_argument("--profil-dazu", metavar="DATEI.icc", help="eigenes Profil aufnehmen")
    ed = sp.add_argument_group("Edition")
    ed.add_argument("--beschriftung", choices=["keine", "bleistift", "gedruckt"])
    ed.add_argument("--titel")
    ed.add_argument("--name", help="Künstlername")
    ed.add_argument("--jahr")
    ed.add_argument("--technik")
    ed.add_argument("--papiersorte")
    ed.add_argument("--exemplar", metavar="3/25", help="Nummer und Auflage, oder nur die Auflage")
    ed.add_argument("--ea", type=int, metavar="N", help="Künstlerexemplare zusätzlich")
    ed.add_argument("--probe", action="store_true", default=None, help="Probedruck auf A4 dazu")
    ed.add_argument("--zertifikat", choices=["eins", "alle"])
    ed.add_argument("--verzeichnis", action="store_true", default=None, help="Liste der Auflage für Excel")


def profile_dir(sketch_dir) -> Path:
    return Path(sketch_dir) / ".plotart" / "profile"


def run_command(args, load_source, parse_params) -> int:
    own = profile_dir(args.ordner)
    try:
        need_packages()
        from .color import add_profile, fetch_profile, list_profiles
        from .job import make_print
        if args.profil_holen:
            print(f"✓ {fetch_profile(args.profil_holen, own)['title']}")
        if args.profil_dazu:
            path = Path(args.profil_dazu)
            print(f"✓ {add_profile(path.read_bytes(), path.name, own)['title']}")
        if args.profile:
            for p in list_profiles(own):
                name = p["id"].removeprefix("datei:")
                print(f"  {name:10}  {p['title']}" + ("" if p["ready"] else f"  (holen: plotart druck --profil-holen {p['id']})"))
        if not args.file:
            if args.profile or args.profil_holen or args.profil_dazu:
                return 0
            print("✗ Bitte eine Skizze angeben, z. B.: plotart druck 240", file=sys.stderr)
            return 1
        source, stem = load_source(args.file)
        settings = {FIELDS[k]: v for k, v in vars(args).items() if k in FIELDS and v is not None}

        def progress(i, n):
            if n > 1 and sys.stderr.isatty():
                print(f"\r  {100 * i // n:3d} %", end="", file=sys.stderr)
        res = make_print({"source": source, "seed": args.seed, "params": parse_params(args.param), "frame": args.bild,
                          "settings": settings, "profile_dir": str(own)}, os.path.join(args.out, f"{stem}_{args.seed}_druck"),
                         f"{stem}_{args.seed}", progress)
    except (PrintJobError, OSError) as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 1
    print(f"\r✓ {res['folder']} ({res['seconds']:g} s)")
    for f in res["files"]:
        print(f"  {f}")
    return 0
