"""`plotart plot`: a job on the command line, from the summary to the finished sheet."""
from __future__ import annotations

import json
import signal
import sys
import threading
import time
from dataclasses import replace
from pathlib import Path

from ..core import PAPER_SIZES
from . import MachineError
from .gcode import to_gcode
from .player import player_html
from .profiles import MACHINES
from .runner import ENDED, PlotRunner
from .prepare import DUPLICATES, FITS, ORDERS
from .setup import OPERATIONS, drawing_for, job_for, machine_for, pen_drawing, read_machine_file
from .testsheet import SHEETS


def add_arguments(sp) -> None:
    sp.add_argument("file", nargs="?", help="Skizzen-Datei, SVG-Datei oder Name eines Beispiels (z. B. 180)")
    sp.add_argument("-s", "--seed", type=int, default=1)
    sp.add_argument("-p", "--param", action="append", metavar="NAME=WERT", help="Regler-Wert setzen")
    dev = sp.add_argument_group("Gerät")
    dev.add_argument("--geraete", action="store_true", help="alle Geräte und ihre Einstellungen anzeigen")
    dev.add_argument("--anschluesse", action="store_true", help="angeschlossene Geräte anzeigen (braucht pyserial)")
    dev.add_argument("--geraet", default="axidraw-a4", metavar="NAME",
                     help="Gerät aus --geraete oder eigene Datei, z. B. mein-plotter.json (Standard: axidraw-a4)")
    dev.add_argument("--geraet-speichern", metavar="DATEI.json", help="Gerät samt Änderungen als Datei speichern")
    dev.add_argument("--anschluss", default="", metavar="COM3", help="serieller Anschluss, oder „simulation“ für einen Probelauf")
    dev.add_argument("--breite", type=float, metavar="MM", help="Arbeitsbreite")
    dev.add_argument("--hoehe", type=float, metavar="MM", help="Arbeitshöhe")
    dev.add_argument("--tempo", type=float, metavar="MM/S", help="Tempo beim Zeichnen")
    dev.add_argument("--leertempo", type=float, metavar="MM/S", help="Tempo der Leerfahrten")
    dev.add_argument("--beschleunigung", type=float, metavar="MM/S²")
    dev.add_argument("--stift-oben", type=float, metavar="WERT", help="Stifthöhe: Prozent (AxiDraw), mm (Z-Achse) oder S-Wert")
    dev.add_argument("--stift-unten", type=float, metavar="WERT")
    lay = sp.add_argument_group("Lage")
    lay.add_argument("--versatz", nargs=2, type=float, metavar=("X", "Y"), help="Verschiebung vom Nullpunkt in mm")
    lay.add_argument("--drehen", choices=["auto", "ja", "nein"], default="auto", help="um 90° drehen (Standard: nur wenn nötig)")
    lay.add_argument("--stifte", metavar="1,3", help="nur diese Stifte")
    page = sp.add_argument_group("Blatt (ohne --papier gilt die Größe des Werks)")
    page.add_argument("--papier", metavar="A4", help="Papierformat, z. B. A4, A3 oder 300x400 in mm; auto: Werke in mm behalten ihre Größe, andere kommen auf A4")
    page.add_argument("--rand", type=float, metavar="MM", help="Rand, den der Stift frei lässt (Standard mit --papier: 15)")
    page.add_argument("--format", choices=["hoch", "quer"], help="Ausrichtung des Papiers (Standard: wie das Werk)")
    page.add_argument("--einpassen", choices=list(FITS), default="blatt", help="blatt: ganzes Werk, zeichnung: nur die Linien, original: Originalgröße")
    page.add_argument("--groesse", type=float, default=100.0, metavar="PROZENT")
    page.add_argument("--testblatt", choices=list(SHEETS), help="statt einer Skizze ein Testblatt für Gerät und Stifte")
    tidy = sp.add_argument_group("Linien aufräumen")
    tidy.add_argument("--reihenfolge", choices=list(ORDERS), default="kurz", help="kurz: wenig Leerfahrt, werk: genau wie gezeichnet")
    tidy.add_argument("--doppelte", choices=list(DUPLICATES), help="behalten, gleiche linien nur einmal oder auch gemeinsame kanten nur einmal (Standard: linien)")
    tidy.add_argument("--vereinfachen", type=float, metavar="MM", help="so weit dürfen Linien vom Original abweichen (Standard 0,02)")
    pen = sp.add_argument_group("Stift")
    pen.add_argument("--pen", type=float, metavar="MM", help="Stiftbreite (Standard: 0,45 oder nach --stiftset)")
    pen.add_argument("--stiftset", metavar="NAME", help="Stiftbreite aus einem Set übernehmen, z. B. stabilo-88")
    pen.add_argument("--stiftsets", action="store_true", help="alle Stift-Sets anzeigen")
    pen.add_argument("--set-farben", action="store_true", help="nur die Farben aus --stiftset verwenden")
    pen.add_argument("--ebenen", action="store_true", help="eigener Stiftdurchgang für jede Ebene des Werks")
    pen.add_argument("--hell-zuerst", action="store_true", help="mit dem hellsten Stift beginnen, damit keine Spitze dunkle Tinte aufnimmt")
    pen.add_argument("--passkreuze", action="store_true", help="jeder Stift zeichnet Kreuze in die Ecken: So siehst du, ob nach dem Wechsel alles passt")
    pen.add_argument("--durchgaenge", type=int, default=1, metavar="N", help="jede Linie N-mal, hin und zurück (1 bis 5)")
    pen.add_argument("--ab-linie", type=int, default=1, metavar="N", help="beim ersten Stift erst ab Linie N, etwa nach einem Stopp")
    pen.add_argument("--fuellung", metavar="ART", help="Flächen füllen: schraffur, kreuz, spirale, konturen, punkte")
    pen.add_argument("--abstand", type=float, metavar="MM", help="Abstand der Fülllinien (Standard: nach Helligkeit)")
    pen.add_argument("--winkel", type=float, default=45.0, metavar="GRAD")
    pen.add_argument("--farbe", action="append", metavar="#FARBE=ART", help="Füllung für eine Farbe, z. B. #ff0000=punkte oder #00ff00=keine")
    pen.add_argument("--stiftfarben", metavar="4", help="ähnliche Farben zusammenlegen: Anzahl der Stifte, oder deine "
                                                         "Stifte als Liste, z. B. \"#000000,#d2412f\"")
    pen.add_argument("--schrift", metavar="NAME", help="text() in dieser Einstrich-Schrift, z. B. sans")
    pen.add_argument("--verdeckt", action="store_true", help="von Flächen verdeckte Linien entfernen")
    las = sp.add_argument_group("Laser (Leistung in Prozent, Tempo in mm/s, Durchgänge)")
    for op in OPERATIONS:
        las.add_argument(f"--{op}", nargs="+", type=float, metavar="WERT", help="LEISTUNG [TEMPO [DURCHGÄNGE]]")
    las.add_argument("--schnittbreite", type=float, metavar="MM", help="Schnittfuge ausgleichen (braucht shapely)")
    las.add_argument("--linienabstand", type=float, metavar="MM", help="Abstand beim Gravieren von Flächen (Standard 0,15)")
    out = sp.add_argument_group("Ausgabe statt Start")
    out.add_argument("--vorschau", metavar="DATEI.html", help="Simulation Strich für Strich als Web-Seite")
    out.add_argument("--svg", metavar="DATEI.svg", help="SVG in Millimetern, eine Ebene je Stift")
    out.add_argument("--gcode", metavar="DATEI.gcode", help="G-Code-Datei (GRBL)")
    out.add_argument("--rahmen", action="store_true", help="nur den Umriss abfahren, Stift oben bzw. Laser aus")


def _options(args) -> dict:
    fills = {}
    for item in args.farbe or []:
        color, eq, how = item.partition("=")
        if not eq:
            raise MachineError(f"--farbe {item}: erwartet wird #FARBE=ART")
        fills[color] = None if how == "keine" else how
    pens = args.stiftfarben
    if pens:
        pens = int(pens) if pens.isdigit() else [c.strip() for c in pens.split(",") if c.strip()]
    laser = {"kerf": args.schnittbreite, "line_distance": args.linienabstand}
    for op in OPERATIONS:
        values = getattr(args, op)
        if values:
            if len(values) > 3:
                raise MachineError(f"--{op}: höchstens Leistung, Tempo und Durchgänge")
            laser[op] = dict(zip(("power", "speed", "passes"), values))
    try:
        only = [int(n) for n in args.stifte.split(",")] if args.stifte else None
    except ValueError:
        raise MachineError(f"--stifte {args.stifte}: erwartet werden Nummern wie 1,3") from None
    if args.set_farben and not args.stiftset:
        raise MachineError("--set-farben braucht ein Set, z. B. --stiftset stabilo-88")
    more = {}
    if args.papier or args.rand is not None or args.einpassen != "blatt" or args.groesse != 100 or args.format:
        paper, sizes = args.papier or "werk", {}
        known = {k.lower(): k for k in ("auto", "werk", "eigen", *PAPER_SIZES)}
        if "x" in paper.lower() and paper.lower() not in known:
            try:
                w, h = (float(v.replace(",", ".")) for v in paper.lower().split("x"))
            except ValueError:
                raise MachineError(f"--papier {paper}: erwartet wird ein Format wie A4 oder 300x400") from None
            paper, sizes = "eigen", {"width": w, "height": h}
        more["sheet"] = {"paper": known.get(paper.lower(), paper), **sizes, "fit": args.einpassen, "scale": args.groesse,
                         "margin": args.rand if args.rand is not None else 15.0 if args.papier else 0.0,
                         "landscape": {"hoch": False, "quer": True}.get(args.format)}
    if args.testblatt:
        more["test"] = args.testblatt
    if args.file and args.file.lower().endswith(".svg"):
        try:
            more["source"] = {"kind": "svg", "text": Path(args.file).read_text(encoding="utf-8")}
        except (OSError, UnicodeDecodeError) as exc:
            raise MachineError(f"{args.file} lässt sich nicht lesen: {exc}") from None
    return {**more, "tidy": {"order": args.reihenfolge, "duplicates": args.doppelte or "linien", "simplify": args.vereinfachen},
            "device": args.geraet, "machine": _changes(args), "offset": args.versatz, "only": only,
            "light_first": args.hell_zuerst, "marks": args.passkreuze, "repeat": args.durchgaenge, "first_line": args.ab_linie,
            "rotate": {"auto": None, "ja": True, "nein": False}[args.drehen],
            "pens": {"pen_width": args.pen, "pen_set": args.stiftset, "set_colors": args.set_farben, "fill": args.fuellung, "fill_spacing": args.abstand, "fill_angle": args.winkel,
                     "by_layer": args.ebenen, "in_order": args.reihenfolge == "werk",
                     "fills": fills or None, "text_font": args.schrift, "hidden_lines": args.verdeckt,
                     "pens": pens or None}, "laser": laser}


def _changes(args) -> dict:
    values = {"width": args.breite, "height": args.hoehe, "draw_speed": args.tempo, "travel_speed": args.leertempo,
              "accel": args.beschleunigung, "pen_up": args.stift_oben, "pen_down": args.stift_unten}
    return {k: v for k, v in values.items() if v is not None}


def _show_machines() -> None:
    for m in MACHINES.values():
        print(f"{m.key:14} {m.title}\n{'':14} {m.width:g} × {m.height:g} mm, zeichnet mit {m.draw_speed:g} mm/s"
              + (f", Stift oben {m.pen_up:g}, unten {m.pen_down:g}" if m.tool == "stift" else ", Leistung muss angegeben werden"))
    print("\nDie Werte sind Startwerte und nicht an echten Geräten geprüft. Eigenes Gerät: docs/plotter-selbstbau.md")


def _show_pens() -> None:
    from ..sketch.pens import PEN_SETS
    for p in PEN_SETS.values():
        print(f"{p.key:12} {p.title}\n{'':12} {', '.join(n for n, _c in p.colors)}\n{'':12} {p.hint}")
    print("\nDie Farben sind Näherungen. Deine echten Stifte zeigt die Mischkarte: python -m plotart plot 259")


def _save_machine(args) -> None:
    machine_for({"device": args.geraet, "machine": _changes(args)})             # refuses impossible values
    basis, own = read_machine_file(args.geraet) if args.geraet.lower().endswith(".json") else (args.geraet, {})
    target = Path(args.geraet_speichern)
    if target.exists():
        raise MachineError(f"{target} gibt es schon. Bitte einen anderen Namen wählen")
    data = {"basis": basis, "title": own.get("title", target.stem), **own, **_changes(args)}
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"✓ {target}  –  verwenden mit --geraet {target}")


def _write(path: str, text: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding="utf-8")
    print(f"✓ {path}")


def _print_summary(job) -> None:
    s = job.summary()
    x0, y0, x1, y1 = s["bounds"]
    print(f"{s['machine_title']}: Blatt {s['width']:g} × {s['height']:g} mm" + (" (um 90° gedreht)" if s["rotated"] else "")
          + f", Zeichnung von ({x0:g}, {y0:g}) bis ({x1:g}, {y1:g}) mm")
    for la in s["layers"][:12]:
        extra = f", {la['power']:g} %, {la['speed']:g} mm/s, {la['passes']}-mal" if "power" in la else ""
        print(f"  {la['name']:12} {la['color']}  {la['paths']:5} Linien  {la['draw_mm'] / 1000:6.1f} m  ca. {la['time']}{extra}")
    if len(s["layers"]) > 12:
        print(f"  … und {len(s['layers']) - 12} weitere Stifte")
        print("  Tipp: --stiftfarben 4 legt ähnliche Farben auf vier Stifte zusammen.")
    print(f"  Geschätzte Zeit: {s['time']}" + (", ohne Stiftwechsel" if len(s["layers"]) > 1 and s["tool"] == "stift" else ""))
    if s.get("saved"):
        before, after = (s["saved"][k]["travel_mm"] / 1000 for k in ("before", "after"))
        print(f"  Leerfahrt: {before:.1f} m → {after:.1f} m".replace(".", ","))
    for f in s.get("findings", []):
        print(("ℹ " if f["level"] == "hinweis" else "⚠ ") + f["text"])
    for w in s["warnings"]:
        print(f"⚠ {w}")


def run_command(args, load, parse_sets) -> int:
    """load(name) → (source, stem) and parse_sets(list) → dict come from cli.py."""
    try:
        if args.geraete:
            _show_machines()
            return 0
        if args.stiftsets:
            _show_pens()
            return 0
        if args.anschluesse:
            from .drivers import list_ports
            ports = list_ports()
            for p in ports:
                print(f"{p['port']:14} {p['name']}" + (f"  → passt zu {p['protocol']}" if p["protocol"] else ""))
            if not ports:
                print("Kein serieller Anschluss gefunden. Ist das Gerät eingeschaltet und das USB-Kabel angesteckt?")
            return 0
        if args.geraet_speichern:
            _save_machine(args)
            return 0
        if not args.file and not args.testblatt:
            raise MachineError("Bitte eine Skizze angeben, z. B.: plotart plot 180 --anschluss simulation")
        from ..sketch import execute
        options = _options(args)
        if "test" in options or "source" in options:
            source, stem = 'size("A4")\n', "Testblatt" if "test" in options else Path(args.file).stem
        else:
            source, stem = load(args.file)
        sk, log, err, _ms = execute(source, parse_sets(args.param), args.seed)
        if log:
            print(log, end="" if log.endswith("\n") else "\n")
        if err:
            raise MachineError((f"Zeile {err['line']}: " if err.get("line") else "") + err["message"])
        machine = machine_for(options)
        d, settings = drawing_for(sk, machine.tool, options)
        if args.svg and not (args.vorschau or args.gcode):              # a file may be larger than the machine
            machine = replace(machine, title="SVG-Datei", width=1e5, height=1e5)
        job = job_for(d, settings, machine, options, stem)
        _print_summary(job)
        if args.vorschau:
            _write(args.vorschau, player_html(job))
        if args.svg:
            from ..svg import to_svg
            _write(args.svg, to_svg(pen_drawing(d, settings, machine, options)))
        if args.gcode:
            if job.machine.protocol == "ebb":
                raise MachineError("AxiDraw-Geräte verstehen keinen G-Code, sie werden direkt angesteuert")
            _write(args.gcode, to_gcode(job))
        if args.vorschau or args.gcode or args.svg:
            return 0
        return _plot(job, args)
    except (MachineError, ValueError, ImportError) as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 1
    except Exception as exc:                       # noqa: BLE001 – e.g. GeometryError: shapely is missing
        print(f"✗ {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


class _Keys:
    """Lines typed by the person, read in a thread, so that the job goes on meanwhile."""

    def __init__(self):
        self.lines: list[str] = []
        self.closed = False
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in sys.stdin:
            self.lines.append(line.strip().lower())
        self.closed = True

    def get(self) -> str | None:
        return self.lines.pop(0) if self.lines else None

    def ask(self, question: str) -> str:
        """Not input(): the thread is already reading. Empty when the terminal is gone."""
        self.lines.clear()
        print(question, end="", flush=True)
        while not self.lines and not self.closed:
            time.sleep(0.05)
        return self.get() or ""


def _plot(job, args) -> int:
    run = PlotRunner(job, args.anschluss, "rahmen" if args.rahmen else "alles")
    if args.anschluss == "simulation":
        return _simulate(run)
    if not sys.stdin.isatty():
        raise MachineError("Ein Gerät startet nur, wenn du es in einem Terminal selbst bestätigst. "
                           "Zum Ausprobieren: --anschluss simulation")
    print("\nVor dem Start: Motoren stromlos, Kopf von Hand an den Nullpunkt schieben "
          f"({'vorne' if job.machine.origin == 'unten' else 'hinten'} links), "
          + ("Material einlegen." if job.machine.tool == "laser" else f"{job.layers[0].name} einsetzen."))
    word = run.confirm_word
    if input(f"Zum Starten „{word}“ tippen und Enter drücken, alles andere bricht ab: ").strip().lower() != word:
        print("Nicht gestartet, es wurde nichts bewegt.")
        return 1
    print("Während der Arbeit: p + Enter = Pause, w + Enter = weiter, s + Enter oder Strg+C = sofort stoppen")

    def end(*_):                                   # window closed or process ended: stop the machine first
        raise KeyboardInterrupt
    for name in ("SIGTERM", "SIGHUP", "SIGBREAK"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), end)
    keys = _Keys()
    try:
        run.start(word)
        _watch(run, keys)
    except KeyboardInterrupt:
        run.stop()
    except BaseException:
        run.stop()
        raise
    run.wait(10)
    return _result(run, keys)


def _watch(run: PlotRunner, keys) -> None:
    shown = ""
    while run.state not in ENDED:
        key = keys.get()
        if key == "s" or keys.closed:
            run.stop()
            return
        if key == "p":
            run.pause()
        elif key == "w" or (key == "" and run.state == "stiftwechsel"):
            run.resume()
        st = run.status()
        if st["state"] != shown:
            shown = st["state"]
            hint = {"pausiert": "Pause. w + Enter = weiter, s + Enter = stoppen",
                    "stiftwechsel": f"{st['message']}, dann Enter drücken"}.get(shown, st["message"])
            if hint:
                print(f"\n{hint}")
        if shown == "läuft":
            print(f"\r  {st['layer_name']}: {st['progress'] * 100:3.0f} %, noch ca. {st['time_left']}     ", end="", flush=True)
        time.sleep(0.1)


def _result(run: PlotRunner, keys) -> int:
    print()
    st = run.status()
    if st["state"] == "fertig":
        print("✓ Fertig, der Kopf steht wieder am Nullpunkt.")
        return 0
    if st["state"] == "fehler":
        print(f"✗ {st['message']}", file=sys.stderr)
        return 1
    print(f"Gestoppt. {st['message']}")
    if run.job.machine.tool == "stift" and run.mode == "alles":
        left = ",".join(str(la.number) for la in run.job.layers[run.layer:])
        print(f"Später weiterzeichnen: denselben Befehl mit --stifte {left} --ab-linie {st['line']} aufrufen, "
              "das Blatt liegen lassen und den Kopf wieder genau an den Nullpunkt stellen.")
    try:
        if run.job.machine.tool == "stift" and keys.ask("Zum Nullpunkt zurückfahren? „ja“ tippen, alles andere lässt den Kopf stehen: ") == "ja":
            print("Der Kopf steht wieder am Nullpunkt." if run.go_home()
                  else "Das geht jetzt nicht. Bitte Motoren ausschalten und den Kopf von Hand schieben.")
    except KeyboardInterrupt:
        run.stop()
        print()
    finally:
        run.close()
    return 1


def _simulate(run: PlotRunner) -> int:
    """The whole job on a simulated board: same commands, nothing real, no waiting."""
    run.start(run.confirm_word)
    while not run.wait(0.02):
        if run.state == "stiftwechsel":
            print(f"  Stiftwechsel: {run.message}")
            run.resume()
            time.sleep(0.02)
    if run.state != "fertig":
        print(f"✗ {run.message}", file=sys.stderr)
        return 1
    print("✓ Probelauf fertig: Das simulierte Gerät hat alle Befehle verstanden, der Kopf steht wieder am Nullpunkt.")
    return 0
