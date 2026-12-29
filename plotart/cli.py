"""Command line interface.

    python -m plotart                         → Studio (Web-Oberfläche) starten
    python -m plotart sketch meine.py --png   → Skizze ausführen und exportieren
    python -m plotart plot meine.py           → auf Plotter oder Laser ausführen (oder simulieren)
    python -m plotart list                    → Generatoren und Parameter anzeigen
    python -m plotart render blocks -s 42     → Generator-SVG erzeugen
    python -m plotart random -n 10            → 10 zufällige Generator-Bilder
"""
from __future__ import annotations

import argparse
import os
import random
import sys

from .api import GLOBAL_PARAMS, new_seed, random_params, render
from .generators import REGISTRY
from .svg import to_png, to_svg


def safe_console():
    """Replace characters the console cannot show (✓, →) instead of crashing.

    Windows uses cp1252 when output is redirected to a file, a pipe or a CI log.
    """
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")


def _settings(args) -> dict:
    return {
        "paper": args.paper,
        "orientation": "landscape" if args.landscape else "portrait",
        "margin": args.margin,
        "pen_width": args.pen,
        "color1": args.color1,
        "color2": args.color2,
        "optimize": not args.no_optimize,
    }


def _add_common(sp):
    g = {p.name: p for p in GLOBAL_PARAMS}
    sp.add_argument("--paper", default=g["paper"].default, help="A6 … A1, Letter, 30x40, 50x70")
    sp.add_argument("--landscape", action="store_true", help="Querformat")
    sp.add_argument("--margin", type=float, default=g["margin"].default, help="Rand in mm")
    sp.add_argument("--pen", type=float, default=g["pen_width"].default, help="Stiftbreite in mm")
    sp.add_argument("--color1", default=g["color1"].default)
    sp.add_argument("--color2", default=g["color2"].default)
    sp.add_argument("--no-optimize", action="store_true", help="Pfade nicht optimieren")
    sp.add_argument("--png", action="store_true", help="zusätzlich PNG-Vorschau (braucht Pillow)")
    sp.add_argument("-o", "--out", default="output", help="Ausgabeordner oder Dateiname .svg")


def _write(d, out: str, png: bool, quiet=False) -> str:
    meta = d.meta
    if out.lower().endswith(".svg"):
        path = out
    else:
        os.makedirs(out, exist_ok=True)
        path = os.path.join(out, f"{meta['generator']}_{meta['seed']}.svg")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(to_svg(d))
    if png:
        to_png(d, path[:-4] + ".png")
    if not quiet:
        st = d.stats()
        print(f"✓ {path}  –  {st['paths']} Pfade, {st['draw_mm'] / 1000:.1f} m Linie, "
              f"ca. {st['minutes']} min Plotzeit")
    return path


def _parse_sets(items: list[str]) -> dict:
    out = {}
    for item in items or []:
        if "=" not in item:
            sys.exit(f"Parameter '{item}' bitte als name=wert angeben")
        k, v = item.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def _load_sketch_source(name: str) -> tuple[str, str]:
    """Returns (source, stem) for a file path or an example name/prefix."""
    from .sketch import data, list_examples, palettes
    if os.path.isfile(name):
        data.ASSET_DIRS[:] = data.near(name)
        palettes.set_user(palettes.load_near(name))
        if name.lower().endswith((".png", ".svg")):
            sys.exit("Bilder mit eingebettetem Code öffnet nur `plotart sketch bild.png`.")
        with open(name, encoding="utf-8") as f:
            return f.read(), os.path.splitext(os.path.basename(name))[0]
    # Eine reine Zahl meint genau diese Nummer: 25 ist nicht 250.
    start = f"{int(name):02d}_" if name.isdecimal() else name
    matches = [e for e in list_examples() if e["name"].startswith(start)]
    if len(matches) == 1:
        return matches[0]["source"], matches[0]["name"]
    names = ", ".join(e["name"] for e in list_examples())
    sys.exit(f"'{name}' ist weder eine Datei noch ein eindeutiges Beispiel.\nBeispiele: {names}")


def _find_sketch(name: str) -> str:
    """Path of a sketch file, given as path or as name/number of an example."""
    if os.path.isfile(name):
        return name
    _source, stem = _load_sketch_source(name)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "sketch", "examples", stem + ".py")


def _export_animation_cli(source, stem, params, seed, args) -> int:
    from .sketch.video import ExportError, export_animation
    formats = [f for f, on in (("mp4", args.mp4), ("webm", args.webm), ("gif", args.gif),
                               ("png", args.png_seq)) if on]
    out_dir = args.out if not args.out.lower().endswith((".svg", ".png", ".mp4", ".gif", ".webm", ".zip")) \
        else os.path.dirname(args.out) or "."
    status = 0
    for fmt in formats:
        ext = "zip" if fmt == "png" else fmt
        path = os.path.join(out_dir, f"{stem}_{seed}.{ext}")

        def progress(i, n):
            if sys.stdout.isatty():
                bar = "█" * int(30 * i / n) + "░" * (30 - int(30 * i / n))
                print(f"\r  {fmt.upper():4} {bar} {i}/{n}", end="", flush=True)

        try:
            res = export_animation(source, path, fmt, params, seed, args.scale, args.frames, args.fps,
                                   progress=progress)
        except ExportError as exc:
            print(("\n" if sys.stdout.isatty() else "") + f"✗ {exc}", file=sys.stderr)
            status = 1
            continue
        if sys.stdout.isatty():
            print()
        mb = res["bytes"] / 1048576
        print(f"✓ {path}  –  {res['frames']} Bilder, {res['fps']:g} fps, {res['width']}×{res['height']} px, {mb:.1f} MB")
    return status


def _make_blend_cli(source, params, seed, args) -> int:
    from .blender.make import BlenderError, make_blend
    from .blender.scene import SceneError
    out = args.blend if args.count == 1 else args.blend.replace(".blend", f"_{seed}.blend")
    options = {"relief": args.relief, "relief_height": args.relief_height, "stroke_mode": args.lines,
               "material_mode": args.material, "camera": args.camera}
    try:
        res = make_blend(source, out, params=params, seed=seed, width=args.width, frame=args.image,
                         max_frames=args.frames, options=options, render=args.render, engine=args.engine)
    except (BlenderError, SceneError) as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 1
    print(f"✓ {res['out']}  –  {res['objects']} Objekte, {res['frames']} Bild(er)"
          + (f", gerendert nach {args.render}" if args.render else ""))
    return 0


def _load_recipe(name: str) -> dict:
    """Code, seed, sliders and palettes stored in a picture (see sketch/recipe.py)."""
    from .sketch import data, palettes, recipe
    r = recipe.read_file(name)
    if not r:
        sys.exit(f"In {name} steckt kein plotart-Code. Vielleicht wurde er beim Speichern oder Hochladen entfernt.")
    if r["lang"] != "python":
        sys.exit(f"In {name} steckt Code in einer anderen Sprache ({r['lang']}). Bitte im Studio öffnen.")
    data.ASSET_DIRS[:] = data.near(name)
    palettes.set_user({**palettes.load_near(name), **r["palettes"]})
    return r


def _run_sketch_cmd(args) -> int:
    from .sketch import execute, render_png, render_svg, to_plotter
    from .sketch.color import USER_PALETTES
    from .sketch.palettes import used_in
    from .sketch.recipe import into_png, into_svg
    from .sketch.recipe import make as make_recipe
    from .svg import to_svg

    if args.file.lower().endswith((".png", ".svg")) and os.path.isfile(args.file):
        r = _load_recipe(args.file)
        source, stem = r["source"], os.path.splitext(os.path.basename(args.file))[0]
        params = {**r["params"], **_parse_sets(args.param)}
        if r["keys"]:
            params["__keys__"] = r["keys"]
        args.seed = r["seed"] if args.seed is None else args.seed
    else:
        source, stem = _load_sketch_source(args.file)
        params = _parse_sets(args.param)
        args.seed = 1 if args.seed is None else args.seed
    status = 0
    animated_out = args.mp4 or args.webm or args.gif or args.png_seq
    if args.sheet:
        from .sketch.series import export_series
        seeds = list(range(args.seed, args.seed + args.count))
        formats = (["png"] if args.png else []) + ([] if args.no_svg else ["svg"]) + (["plotter"] if args.plotter else [])
        out_dir = os.path.join(args.out, f"{stem}_serie_{seeds[0]}-{seeds[-1]}")

        def progress(i, n):
            if sys.stdout.isatty():
                print(f"\r  Variante {i}/{n}", end="", flush=True)
        res = export_series(source, out_dir, seeds, params, formats=formats, scale=args.scale, stem=stem,
                            pen_width=args.pen, hidden_lines=args.hidden_lines, progress=progress,
                            artist=args.artist, recipe=not args.no_recipe)
        if sys.stdout.isatty():
            print()
        print(f"✓ {res['dir']}  –  {res['count']} Varianten" + (f", {res['errors']} mit Fehler" if res["errors"] else "")
              + (f", Kontaktbogen: {os.path.basename(res['sheet'])}" if res.get("sheet") else "")
              + (", Galerie: galerie.html" if res.get("gallery") else ""))
        return 1 if res["errors"] else 0
    for i in range(args.count):
        seed = args.seed + i
        if args.blend:
            status |= _make_blend_cli(source, params, seed, args)
            if not animated_out:
                continue
        if animated_out:
            status |= _export_animation_cli(source, stem, params, seed, args)
            continue
        sk, log, err, ms = execute(source, params, seed)
        if log:
            print(log, end="" if log.endswith("\n") else "\n")
        if err:
            where = f"Zeile {err['line']}: " if err.get("line") else ""
            print(f"✗ {where}{err['message']}", file=sys.stderr)
            status = 1
            continue
        unknown = {n for n in params if not n.startswith("__")} - {p.name for p in sk.param_specs}
        if unknown:
            print(f"Hinweis: unbekannte Parameter {', '.join(sorted(unknown))}", file=sys.stderr)
        out = args.out
        if out.lower().endswith((".svg", ".png")):
            base = out[:-4] + (f"_{seed}" if args.count > 1 else "")
            want_png = args.png or out.lower().endswith(".png")
            want_svg = not args.no_svg and out.lower().endswith(".svg")
        else:
            os.makedirs(out, exist_ok=True)
            base = os.path.join(out, f"{stem}_{seed}")
            want_png, want_svg = args.png, not args.no_svg
        os.makedirs(os.path.dirname(os.path.abspath(base)) or ".", exist_ok=True)
        written = []
        meta = {"seed": seed, "params": {p.name: params.get(p.name, p.default) for p in sk.param_specs}}
        if args.tiles:
            from .sketch.tiles import TileError, export_tiles
            from .viewer import sketch_doc
            try:
                res = export_tiles(sk, f"{base}_grossformat_{args.tiles}", args.tiles, None, args.print_width,
                                   args.overlap, dpi=args.dpi or 200, title=sketch_doc(source)[0])
            except TileError as exc:
                print(f"✗ {exc}", file=sys.stderr)
                status = 1
            else:
                w, h = res["size_mm"]
                written.append(f"{res['dir']} ({res['sheets']} Blätter {args.tiles}, {w / 10:g} × {h / 10:g} cm)")
        book = None if args.no_recipe else make_recipe(source, seed, params, palettes=used_in(source, params, USER_PALETTES))
        if args.pdf:
            from .sketch.printpdf import PrintError, export_print_pdf
            from .viewer import sketch_doc
            try:
                res = export_print_pdf(sk, base + "_druck.pdf", args.print_width, args.bleed, not args.no_marks,
                                       args.dpi or 300, "mirror" if args.mirror_edge else "zoom", sketch_doc(source)[0])
            except PrintError as exc:
                print(f"✗ {exc}", file=sys.stderr)
                status = 1
            else:
                w, h = res["size_mm"]
                written.append(f"{res['path']} ({w:g} × {h:g} mm, Beschnitt {res['bleed']:g} mm, {res['dpi']} dpi)")
        if want_svg:
            svg = render_svg(sk, meta)
            with open(base + ".svg", "w", encoding="utf-8") as f:
                f.write(into_svg(svg, book) if book else svg)
            written.append(base + ".svg")
        if want_png:
            try:
                png = render_png(sk, scale=args.scale)
            except ImportError as exc:
                print(f"✗ {exc}", file=sys.stderr)
                status = 1
            else:
                with open(base + ".png", "wb") as f:
                    f.write(into_png(png, book) if book else png)
                written.append(base + ".png")
        if args.plotter:
            d = to_plotter(sk, pen_width=args.pen, hidden_lines=args.hidden_lines)
            with open(base + "_plotter.svg", "w", encoding="utf-8") as f:
                f.write(to_svg(d))
            st = d.stats()
            written.append(f"{base}_plotter.svg ({st['paths']} Pfade, ca. {st['minutes']} min)")
        if args.html:
            from .viewer import build_viewer
            with open(base + ".html", "w", encoding="utf-8") as f:
                f.write(build_viewer(source, seed, params))
            written.append(base + ".html")
        if args.embed:
            from .embed import EmbedError, build_embed, write_files
            try:
                folder = write_files(build_embed(source, seed, params, url=args.url), base + "_einbetten")
            except EmbedError as exc:
                print(f"✗ {exc}", file=sys.stderr)
                status = 1
            else:
                written.append(f"{folder} (einbetten.html öffnen: dort stehen die Schnipsel zum Kopieren)")
        if args.export3d and sk.meshes3d:
            from .sketch.export3d import to_glb, to_obj
            if args.export3d == "glb":
                with open(base + ".glb", "wb") as f:
                    f.write(to_glb(sk.meshes3d, sk.width, sk.height))
                written.append(base + ".glb")
            else:
                obj, mtl = to_obj(sk.meshes3d, sk.width, sk.height, name=os.path.basename(base))
                with open(base + ".obj", "w", encoding="utf-8") as f:
                    f.write(obj)
                with open(base + ".mtl", "w", encoding="utf-8") as f:
                    f.write(mtl)
                written.append(base + ".obj")
        elif args.export3d:
            print("Hinweis: keine 3D-Formen in der Skizze – kein 3D-Export.")
        try:
            written += _export_machines(sk, base, args)
        except Exception as exc:                 # noqa: BLE001 – wrong size, shapely or Pillow missing …
            print(f"✗ {exc}", file=sys.stderr)
            status = 1
        if written:
            print(f"✓ Seed {seed} in {ms:.0f} ms → " + ", ".join(written))
    return status


def _react_cmd(args) -> int:
    """plotart react [skizze]: a starter project with <PlotartWerk> and React Three Fiber."""
    from .embed import EmbedError, build_react_project, write_files
    source, stem = _load_sketch_source(args.file)
    try:
        files = build_react_project(source, args.seed, _parse_sets(args.param))
        folder = write_files(files, args.out or os.path.join("output", f"react-{stem}"), keep_existing=True)
    except EmbedError as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 1
    print(f"✓ {folder}\n  Starten (braucht Node.js ab 22.12), Zeile für Zeile:\n"
          f"    cd \"{folder}\"\n    npm install\n    npm run dev")
    return 0


def _export_machines(sk, base: str, args) -> list[str]:
    """Files for laser, cutting plotter and 3D printer; returns what was written."""
    written, name = [], os.path.basename(base)

    def write(path, data, note):
        with open(path, "wb") as f:
            f.write(data if isinstance(data, bytes) else data.encode("utf-8"))
        written.append(f"{path} ({note})")
    if args.laser:
        from .sketch.laser import laser_svg, plan_laser
        plan = plan_laser(sk, cut_all=args.alles_schneiden, kerf=args.schnittbreite, title=name)
        st = plan.stats()
        write(base + "_laser.svg", laser_svg(plan),
              f"{st['areas']} Flächen gravieren, {st['mark_mm']:.0f} mm ritzen, {st['cut_mm']:.0f} mm schneiden")
    if args.schneiden:
        from .sketch.laser import cutter_svg
        svg, st = cutter_svg(sk, mirror=args.spiegeln, title=name)
        write(base + "_schneideplotter.svg", svg, f"{len(st['colors'])} Farben, {st['paths']} Konturen")
    for wanted, end, relief in ((args.stl, ".stl", False), (args.relief_stl, "_relief.stl", True)):
        if wanted is None:
            continue
        from .sketch.stl import mesh_stl, relief_stl
        data, info = relief_stl(sk, wanted, args.relief_hoch, args.relief_boden, args.lithophanie, name=name) \
            if relief else mesh_stl(sk, wanted, name=name)
        for w in info["warnings"]:
            print(f"Hinweis: {w}", file=sys.stderr)
        write(base + end, data, " × ".join(f"{v:g}" for v in info["size"]) + f" mm, {info['triangles']} Dreiecke")
    return written


def _pde_cmd(args) -> int:
    """plotart pde datei.pde [--run]: convert to plotart Python, or run with Processing and save the frames."""
    from pathlib import Path
    src_path = Path(args.file)
    if not src_path.is_file():
        print(f"✗ {src_path} gibt es nicht", file=sys.stderr)
        return 1
    source = src_path.read_text(encoding="utf-8")
    if not args.run:
        from .languages.pde_convert import convert_pde
        r = convert_pde(source)
        target = src_path.with_suffix(".py")
        if target.exists():
            print(f"✗ {target} existiert bereits – bitte umbenennen oder löschen", file=sys.stderr)
            return 1
        target.write_text(r["source"], encoding="utf-8")
        print(f"✓ {target}" + (f"  ({len(r['warnings'])} Hinweise oben in der Datei)" if r["warnings"] else ""))
        return 0
    from .languages.processing import ProcessingError, run_pde
    try:
        r = run_pde(source, args.frames, args.seed)
    except ProcessingError as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 1
    return _save_frames(r, src_path.stem, args)


def _kotlin_cmd(args) -> int:
    """plotart kotlin datei.kt: run a Kotlin piece and save its pictures."""
    from pathlib import Path
    from .languages.kotlin import KotlinError, run_kotlin
    src_path = Path(args.file)
    if not src_path.is_file():
        print(f"✗ {src_path} gibt es nicht", file=sys.stderr)
        return 1
    params = {}
    for item in args.param:
        name, eq, value = item.partition("=")
        if not eq:
            print(f"✗ -p {item}: erwartet wird NAME=WERT", file=sys.stderr)
            return 1
        params[name] = value
    try:
        r = run_kotlin(src_path.read_text(encoding="utf-8"), params, args.seed, args.frames,
                       report=lambda text: print(f"  {text}", file=sys.stderr))
    except KotlinError as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 1
    return _save_frames(r, src_path.stem, args)


def _save_frames(r: dict, stem: str, args) -> int:
    """Log, error message and pictures of a run in another language (Processing, Kotlin)."""
    from pathlib import Path
    if r["log"]:
        print(r["log"])
    if r["error"]:
        where = f"Zeile {r['error']['line']}: " if r["error"].get("line") else ""
        print(f"✗ {where}{r['error']['message']}", file=sys.stderr)
        return 1
    out = Path(args.out) / f"{stem}_{args.seed}"
    out.mkdir(parents=True, exist_ok=True)
    for i, png in enumerate(r["frames"], 1):
        (out / f"bild_{i:04d}.png").write_bytes(png)
    n = len(r["frames"])
    print(f"✓ {out}  –  {n} {'Bild' if n == 1 else 'Bilder'}, {r['width']} × {r['height']} px, {r['ms'] / 1000:.1f} s")
    return 0


def main(argv=None):
    safe_console()
    ap = argparse.ArgumentParser(prog="plotart", description="Generative SVG-Kunst für Stiftplotter")
    sub = ap.add_subparsers(dest="cmd")

    w = sub.add_parser("web", aliases=["studio"], help="Studio / Web-Oberfläche starten (Standard)")
    w.add_argument("--port", type=int, default=8765)
    w.add_argument("--host", default="127.0.0.1",
                   help="0.0.0.0 = im Netzwerk erreichbar (z. B. fürs iPad, mit Zugangs-Token)")
    w.add_argument("--no-browser", action="store_true")
    w.add_argument("--timeout", type=float, default=30.0, help="Zeitlimit pro Skizze in Sekunden")
    w.add_argument("--ordner", default="skizzen", help="Ordner für deine Skizzen (Standard: ./skizzen)")
    w.add_argument("--osc-in", type=int, metavar="PORT",
                   help="OSC empfangen (z. B. 9000): Regler, Seed, Play fernsteuern; osc() in Skizzen")
    w.add_argument("--osc-out", metavar="HOST:PORT",
                   help="osc_send() aus Skizzen dorthin senden (z. B. 127.0.0.1:9001), mehrere Ziele mit Komma")

    w.add_argument("--leds", metavar="ZIEL", help="leds() dorthin schicken: wled:192.168.1.50 oder usb:COM5")
    w.add_argument("--live-web", action="store_true",
                   help="auch Patches auf der Website cables.gl dürfen sich verbinden (sonst nur Programme am Computer)")

    lv = sub.add_parser("live", help="Skizze ohne Studio laufen lassen, für cables, TouchDesigner und Installationen")
    lv.add_argument("file", help="Skizzen-Datei oder Name eines Beispiels (z. B. 170); Speichern übernimmt Änderungen")
    lv.add_argument("-s", "--seed", type=int, default=1)
    lv.add_argument("-p", "--param", action="append", metavar="NAME=WERT", help="Regler-Wert setzen")
    lv.add_argument("--port", type=int, default=8765)
    lv.add_argument("--host", default="127.0.0.1", help="0.0.0.0 = auch für andere Computer (mit Zugangs-Token)")
    lv.add_argument("--osc-in", type=int, metavar="PORT", help="OSC empfangen (z. B. 9000)")
    lv.add_argument("--osc-out", metavar="HOST:PORT", help="osc_send() aus der Skizze dorthin senden")
    lv.add_argument("--leds", metavar="ZIEL", help="leds() dorthin schicken: wled:192.168.1.50 oder usb:COM5")
    lv.add_argument("--live-web", action="store_true", help="auch Patches auf cables.gl dürfen sich verbinden")

    cb = sub.add_parser("cables", help="Ordner für cables schreiben: Bausteine und ein fertiger Patch")
    cb.add_argument("-o", "--out", default="output", help="Zielordner (Standard: output)")
    cb.add_argument("--port", type=int, default=8765, help="Port von plotart (Standard 8765)")

    kt_ = sub.add_parser("verbinden", help="Dateien für Figma, Ableton, Max, Unity, Unreal, Godot, VS Code, Arduino anlegen")
    kt_.add_argument("programm", nargs="?", help="figma, ableton, max, unity, unreal, godot, vscode, arduino (ohne Angabe: Liste)")
    kt_.add_argument("-o", "--out", default="output", help="Zielordner (Standard: output)")
    kt_.add_argument("--port", type=int, default=8765, help="Port von plotart (Standard 8765)")
    kt_.add_argument("--ordner", default="skizzen", help="Ordner für deine Skizzen (Standard: ./skizzen)")

    sk = sub.add_parser("sketch", help="Skizze (.py) ausführen und exportieren")
    sk.add_argument("file", help="Skizzen-Datei, Name eines Beispiels (z. B. 03) oder ein Bild mit eingebettetem Code")
    sk.add_argument("-s", "--seed", type=int, help="Standard: 1, bei einem Bild dessen Seed")
    sk.add_argument("--no-recipe", action="store_true", help="Code, Seed und Regler nicht in PNG und SVG speichern")
    sk.add_argument("-p", "--param", action="append", metavar="NAME=WERT", help="Regler-Wert setzen")
    sk.add_argument("-n", "--count", type=int, default=1, help="mehrere Seeds (seed, seed+1, …)")
    sk.add_argument("-o", "--out", default="output", help="Ausgabeordner oder Datei (.svg / .png)")
    sk.add_argument("--png", action="store_true", help="zusätzlich PNG")
    sk.add_argument("--scale", type=float, help="PNG-Pixel pro Einheit (Standard: 1 bei px, 300 dpi bei mm)")
    sk.add_argument("--plotter", action="store_true", help="zusätzlich Plotter-SVG (nur Linien, optimiert)")
    sk.add_argument("--pen", type=float, default=0.45, help="Stiftbreite für --plotter (mm)")
    sk.add_argument("--hidden-lines", "--verdeckt", dest="hidden_lines", action="store_true",
                    help="Plotter: von Flächen verdeckte Linien entfernen (3D, Überlappungen)")
    sk.add_argument("--3d", dest="export3d", choices=("glb", "obj"), help="3D-Formen als .glb oder .obj exportieren")
    sk.add_argument("--html", action="store_true",
                    help="zusätzlich eigenständige Web-Seite (Seed-Navigation, Regler; Python per Pyodide)")
    sk.add_argument("--embed", action="store_true",
                    help="zusätzlich Ordner zum Einbetten in Websites: Werk, Vorschaubild, iframe-Schnipsel, React-Komponente")
    sk.add_argument("--url", help="--embed: Adresse, unter der werk.html liegen wird (steht dann in den Schnipseln)")
    sk.add_argument("--no-svg", action="store_true", help="kein Farb-SVG schreiben")
    sk.add_argument("--sheet", action="store_true",
                    help="Serie: alle Seeds (-s, -n) in einen Ordner mit Kontaktbogen und serie.json "
                         "(mit feature() auch Galerie-Seite und Metadaten)")
    sk.add_argument("--artist", default="", help="Serie: Künstler/in für Galerie und Metadaten")
    big = sk.add_argument_group("Großformat (auf mehrere Blätter verteilt, braucht Pillow)")
    big.add_argument("--tiles", metavar="PAPIER", help="Blätter erzeugen, z. B. A4 oder A3")
    big.add_argument("--print-width", type=float, metavar="MM", help="Druckbreite in mm (bei Skizzen in Pixeln nötig)")
    big.add_argument("--overlap", type=float, default=10.0, metavar="MM", help="Überlappung zum Kleben (Standard 10)")
    big.add_argument("--dpi", type=int, help="Auflösung (Standard: Blätter 200, Druck-PDF 300)")
    pdf = sk.add_argument_group("Druck-PDF für die Druckerei (braucht Pillow; Größe mit --print-width)")
    pdf.add_argument("--pdf", action="store_true", help="ein Blatt mit Beschnitt und Schnittmarken als PDF")
    pdf.add_argument("--bleed", "--beschnitt", dest="bleed", type=float, default=3.0, metavar="MM",
                     help="Beschnitt pro Seite (Standard 3)")
    pdf.add_argument("--no-marks", action="store_true", help="keine Schnittmarken")
    pdf.add_argument("--mirror-edge", action="store_true", help="Beschnitt durch Spiegeln des Randes statt Vergrößern")
    anim = sk.add_argument_group("Animation (Skizzen mit draw())")
    anim.add_argument("--mp4", action="store_true", help="als MP4-Video exportieren (braucht ffmpeg)")
    anim.add_argument("--webm", action="store_true", help="als WebM-Video exportieren (braucht ffmpeg)")
    anim.add_argument("--gif", action="store_true", help="als GIF-Animation exportieren")
    anim.add_argument("--png-seq", action="store_true", help="alle Bilder als PNG-Sequenz (ZIP)")
    anim.add_argument("--frames", type=int, help="Anzahl Bilder (überschreibt animation())")
    anim.add_argument("--fps", type=float, help="Bilder pro Sekunde (überschreibt animation())")
    bl = sk.add_argument_group("Blender (braucht Blender oder `pip install bpy`)")
    bl.add_argument("--blend", metavar="DATEI.blend", help="Blender-Datei erzeugen")
    bl.add_argument("--render", metavar="BILD", help="zusätzlich rendern (bei Animationen z. B. frames/bild_####.png)")
    bl.add_argument("--relief", choices=["none", "constant", "order", "brightness"], default="none",
                    help="Flächen hochziehen: gleich hoch, nach Reihenfolge oder nach Helligkeit")
    bl.add_argument("--relief-height", type=float, default=0.5, help="Relief-Höhe in Blender-Einheiten")
    bl.add_argument("--lines", choices=["flat", "tube"], default="flat", help="Linien flach oder als 3D-Röhren")
    bl.add_argument("--material", choices=["flat", "physical"], default="flat",
                    help="flat = exakte 2D-Farben, physical = reagiert auf Licht")
    bl.add_argument("--camera", choices=["top", "perspective"], default="top")
    bl.add_argument("--width", type=float, default=10.0, help="Breite in Blender-Einheiten")
    bl.add_argument("--image", type=int, metavar="N", help="nur Bild N der Animation (inkl. Spuren)")
    bl.add_argument("--engine", choices=["CYCLES", "BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "BLENDER_WORKBENCH"],
                    help="Render-Engine")

    out = sk.add_argument_group("Laser, Schneideplotter, 3D-Druck")
    out.add_argument("--laser", action="store_true", help="SVG für Laser-Cutter: gravieren schwarz, ritzen blau, schneiden rot")
    out.add_argument("--alles-schneiden", action="store_true", help="Laser: alle Umrisse schneiden, nicht nur rote")
    out.add_argument("--schnittbreite", type=float, default=0.0, metavar="MM", help="Laser: Schnittfuge ausgleichen (braucht shapely)")
    out.add_argument("--schneiden", action="store_true", help="SVG für Schneideplotter: Konturen, eine Ebene je Folienfarbe")
    out.add_argument("--spiegeln", action="store_true", help="Schneideplotter: spiegeln (für Bügelfolie)")
    out.add_argument("--stl", type=float, nargs="?", const=80.0, metavar="MM", help="3D-Formen als STL, längste Seite in mm (Standard 80)")
    out.add_argument("--relief-stl", type=float, nargs="?", const=100.0, metavar="MM", help="Bild als Relief-STL, Breite in mm (Standard 100)")
    out.add_argument("--relief-hoch", type=float, default=3.0, metavar="MM", help="Höhe des Reliefs über dem Boden (Standard 3)")
    out.add_argument("--relief-boden", type=float, default=1.0, metavar="MM", help="Dicke des Bodens (Standard 1)")
    out.add_argument("--lithophanie", action="store_true", help="Relief umkehren: dunkel wird dick (gegen das Licht betrachtet)")

    from .machines.console import add_arguments
    add_arguments(sub.add_parser("plot", help="Skizze auf einem Plotter oder Laser ausführen (AxiDraw, iDraw, GRBL)"))

    from .prints.console import add_arguments as print_arguments
    print_arguments(sub.add_parser("druck", help="Kunstdruck: Dateien für Fine-Art-Labor, Druckerei oder eigenen Drucker"))

    ba = sub.add_parser("blender-addon", help="Blender-Erweiterung (ZIP) bauen")
    ba.add_argument("-o", "--out", default=os.path.join("output", "plotart_blender.zip"))

    td = sub.add_parser("touchdesigner", aliases=["td"],
                        help="Callbacks-Datei für einen Script TOP in TouchDesigner schreiben")
    td.add_argument("-o", "--out", default=os.path.join("output", "plotart_script_top.py"))
    td.add_argument("--live", action="store_true",
                    help="stattdessen das Skript für den verbundenen Baustein anlegen (Bild, Regler, Linien, Körper)")
    td.add_argument("--port", type=int, default=8765, help="Port von plotart (Standard 8765)")

    re_ = sub.add_parser("react", help="React-Projekt mit deinem Werk und einer 3D-Szene (React Three Fiber) anlegen")
    re_.add_argument("file", nargs="?", default="25_3d_saeulenstadt",
                     help="Skizzen-Datei oder Name eines Beispiels (Standard: 25)")
    re_.add_argument("-s", "--seed", type=int, default=1)
    re_.add_argument("-p", "--param", action="append", metavar="NAME=WERT", help="Regler-Wert setzen")
    re_.add_argument("-o", "--out", help="neuer Ordner (Standard: output/react-<skizze>)")

    pd = sub.add_parser("pde", help="Processing-Sketch (.pde) nach plotart übertragen oder mit Processing ausführen")
    pd.add_argument("file", help="Pfad zur .pde-Datei")
    pd.add_argument("--run", action="store_true", help="mit dem installierten Processing ausführen, Bilder nach output/")
    pd.add_argument("--frames", type=int, help="--run: Anzahl Bilder (Standard 120 bei draw(), sonst 1)")
    pd.add_argument("-s", "--seed", type=int, default=1, help="Seed für random() und noise()")
    pd.add_argument("-o", "--out", default="output", help="--run: Ausgabeordner")

    kt = sub.add_parser("kotlin", help="Kotlin-Programm (.kt, gȧrt) ausführen, Bilder nach output/")
    kt.add_argument("file", help="Pfad zur .kt-Datei")
    kt.add_argument("--frames", type=int, help="Anzahl Bilder bei Animationen (Standard 120)")
    kt.add_argument("-s", "--seed", type=int, default=1, help="Seed für Random und Math.random()")
    kt.add_argument("-p", "--param", action="append", default=[], metavar="NAME=WERT", help="Regler setzen (mehrfach möglich)")
    kt.add_argument("-o", "--out", default="output", help="Ausgabeordner")

    sub.add_parser("list", help="Generatoren und Parameter auflisten")

    r = sub.add_parser("render", help="ein Bild erzeugen")
    r.add_argument("generator", choices=list(REGISTRY))
    r.add_argument("-s", "--seed", type=int, help="Zufalls-Seed (gleicher Seed = gleiches Bild)")
    r.add_argument("-p", "--param", action="append", metavar="NAME=WERT",
                   help="Parameter setzen, mehrfach möglich (siehe 'list')")
    r.add_argument("-n", "--count", type=int, default=1, help="mehrere Varianten (Seeds) erzeugen")
    _add_common(r)

    rnd = sub.add_parser("random", help="Zufallsbilder mit zufälligen Parametern")
    rnd.add_argument("-g", "--generator", choices=list(REGISTRY), help="nur dieser Generator")
    rnd.add_argument("-n", "--count", type=int, default=6)
    _add_common(rnd)

    args = ap.parse_args(argv)

    if args.cmd in (None, "web", "studio"):
        from .web import serve
        serve(host=getattr(args, "host", "127.0.0.1"), port=getattr(args, "port", 8765),
              open_browser=not getattr(args, "no_browser", False),
              timeout=getattr(args, "timeout", 30.0), sketch_dir=getattr(args, "ordner", "skizzen"),
              osc_in=getattr(args, "osc_in", None), osc_out=getattr(args, "osc_out", None),
              live_web=getattr(args, "live_web", False), leds=getattr(args, "leds", None))
        return

    if args.cmd == "live":
        from .web import serve
        path = _find_sketch(args.file)
        print(f"Skizze: {path}")
        serve(host=args.host, port=args.port, open_browser=False, sketch_dir=os.path.dirname(os.path.abspath(path)),
              osc_in=args.osc_in, osc_out=args.osc_out, live_web=args.live_web,
              play=path, seed=args.seed, params=_parse_sets(args.param), leds=args.leds)
        return

    if args.cmd == "cables":
        from .live.kit import write_kit
        kit = write_kit("cables", args.out, args.port)
        print(f"✓ {kit['folder']}\n  In cables: Datei öffnen › {kit['open']}\n  Anleitung: docs/cables.md")
        if kit["kept"]:
            print(f"  Nicht überschrieben, weil schon bearbeitet: {', '.join(kit['kept'])}")
        return

    if args.cmd == "verbinden":
        from .apps.commands import Apps
        from .apps.kits import KitError, catalog, write
        from .web import Handler
        if not args.programm:
            for k in catalog():
                print(f"{k['key']:10} {k['name']:20} {k['what']}")
            return
        try:
            kit = write(args.programm, args.out, args.port, Apps(Handler, args.ordner, args.out).key())
        except KitError as exc:
            sys.exit(str(exc))
        print(f"✓ {kit['folder']}")
        for i, step in enumerate(kit["steps"], 1):
            print(f"  {i}. {step}")
        if kit["kept"]:
            print(f"  Nicht überschrieben, weil schon bearbeitet: {', '.join(kit['kept'])}")
        return

    if args.cmd == "sketch":
        sys.exit(_run_sketch_cmd(args))

    if args.cmd == "react":
        sys.exit(_react_cmd(args))

    if args.cmd == "plot":
        from .machines.console import run_command
        sys.exit(run_command(args, _load_sketch_source, _parse_sets))

    if args.cmd == "druck":
        from .prints.console import run_command as run_print
        sys.exit(run_print(args, _load_sketch_source, _parse_sets))

    if args.cmd == "pde":
        sys.exit(_pde_cmd(args))

    if args.cmd == "kotlin":
        sys.exit(_kotlin_cmd(args))

    if args.cmd == "blender-addon":
        from .blender.package import build_addon
        path = build_addon(args.out)
        print(f"✓ {path}\n  In Blender: Bearbeiten › Einstellungen › Erweiterungen › ▾ (oben rechts) › "
              "„Von Datenträger installieren …“ → diese ZIP wählen.\n"
              "  Danach im 3D-Viewport die Seitenleiste (Taste N) öffnen › Reiter „plotart“.")
        return

    if args.cmd in ("touchdesigner", "td") and args.live:
        from .live.kit import write_kit
        kit = write_kit("touchdesigner", os.path.dirname(args.out) or ".", args.port)
        print(f"✓ {kit['open']}\n  In TouchDesigner: Menü Dialogs › Textport, diese Zeile einfügen, Enter:\n\n  {kit['command']}\n\n"
              "  Anleitung: docs/touchdesigner.md")
        return

    if args.cmd in ("touchdesigner", "td"):
        from .touchdesigner import callbacks_template
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        text = callbacks_template().replace('PLOTART_PATH = r""', f"PLOTART_PATH = r{root!r}", 1)
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"✓ {args.out}\n"
              "  In TouchDesigner: Script TOP anlegen › Parameter „Callbacks DAT“ › Text DAT mit dieser Datei\n"
              "  (Text DAT › Parameter „File“ = diese Datei). Dann Seite „plotart“ › Skizze (.py) wählen.\n"
              "  Pillow für Python 3.11 nötig – Anleitung: docs/touchdesigner.md")
        return

    if args.cmd == "list":
        for g in REGISTRY.values():
            print(f"\n{g.name:13} {g.title} – {g.description}")
            for p in g.params:
                extra = ""
                if p.kind == "choice":
                    extra = " [" + "|".join(c[0] for c in p.choices) + "]"
                elif p.min is not None:
                    extra = f" [{p.min} … {p.max}]"
                print(f"    {p.name:15} = {str(p.default):10} {p.label}{extra}")
        return

    settings = _settings(args)
    if args.cmd == "render":
        params = _parse_sets(args.param)
        unknown = set(params) - {p.name for p in REGISTRY[args.generator].params}
        if unknown:
            sys.exit(f"Unbekannte Parameter: {', '.join(sorted(unknown))} (siehe 'plotart list')")
        for i in range(args.count):
            seed = args.seed + i if args.seed is not None else new_seed()
            out = args.out
            if args.count > 1 and out.lower().endswith(".svg"):
                out = out[:-4] + f"_{seed}.svg"
            _write(render(args.generator, params, seed, settings), out, args.png)
        return

    if args.cmd == "random":
        rng = random.Random()
        for _ in range(args.count):
            name = args.generator or rng.choice(list(REGISTRY))
            seed = new_seed()
            d = render(name, random_params(name, seed), seed, settings)
            _write(d, args.out, args.png)
