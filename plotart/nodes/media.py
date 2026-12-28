"""Bausteine für Bilder, Ton und Eingabe (Maus, MIDI)."""
from __future__ import annotations

from .catalog import EBENE, O_EBENE, O_FORMEN, O_LINIEN, O_PUNKTE, Port, Setting, _palettes, _quote, at, cx, cy, node, out, \
    use_palette
from .compiler import GraphError

BILD, O_BILD = Port("bild", "Bild", "bild"), out("Bild", "bild", "bild")
TIME = frozenset({"time"})
PALETTE = Setting("palette", "Palette", "choice", "nacht", _palettes())
BILDER = [("beispiel:portrait", "Porträt"), ("beispiel:kugeln", "Kugeln"), ("beispiel:schrift", "Schrift"),
          ("beispiel:verlauf", "Verlauf")]


def file_name(c, key: str, what: str) -> str:
    name = c.option(key).strip()
    if not name:
        raise GraphError(f"„{c.spec.title}“: Wähle {what} aus.", c.nid)
    return _quote(name)


# ============================================================================ Bilder
@node("bild_laden", "Bild laden", "Bilder", "Lädt ein Foto oder eine Grafik, passend zugeschnitten. Eigene Dateien über ＋ hochladen.",
      [], [O_BILD], [Setting("datei", "Datei", "bild", "beispiel:portrait", BILDER),
                     Setting("einpassen", "Einpassen", "choice", "cover", [("cover", "Fläche füllen"), ("contain", "Ganz zeigen"),
                                                                          ("resize", "Verzerren")])], var="foto")
def _bild_laden(c):
    return f"load_image({file_name(c, 'datei', 'eine Bilddatei')}).{c.option('einpassen')}(width, height)"


@node("bild_zeichnen", "Bild zeichnen", "Bilder", "Zeichnet ein Bild. Ohne Angaben füllt es die ganze Leinwand.",
      [BILD, Port("x", "Links", default=0, step=10), Port("y", "Oben", default=0, step=10),
       Port("breite", "Breite", auto="width", auto_label="ganz", min=1, step=10),
       Port("hoehe", "Höhe", auto="height", auto_label="ganz", min=1, step=10)], [O_EBENE])
def _bild_zeichnen(c):
    c.line(f"image({c.list('bild')}, {c.n('x')}, {c.n('y')}, {c.n('breite')}, {c.n('hoehe')})")


@node("bild_abtasten", "Bild abtasten", "Bilder", "Liest an jedem Punkt Helligkeit und Farbe aus dem Bild, z. B. für Punktraster.",
      [BILD, at("x"), at("y")],
      [Port("hell", "Helligkeit (0–1)", var="helligkeit"), Port("dunkel", "Dunkelheit (0–1)", var="dunkelheit"),
       Port("farbe", "Farbe", "farbe", var="bildfarbe")])
def _bild_abtasten(c):
    where = f"({c.n('x')} / width, {c.n('y')} / height)"
    img = c.list("bild")
    return {"hell": f"{img}.brightness_at{where}", "dunkel": f"1 - {img}.brightness_at{where}", "farbe": f"{img}.sample{where}"}


@node("bild_einfaerben", "Bild einfärben", "Bilder", "Färbt ein Bild nach seiner Helligkeit mit einer Palette ein.",
      [BILD], [O_BILD], [PALETTE, Setting("umkehren", "Umkehren", "bool", False)], var="gefaerbt")
def _bild_einfaerben(c):
    pal = use_palette(c)
    return f"{c.list('bild')}.recolor({pal}{'[::-1]' if c.option('umkehren') else ''})"


_FILTER = [("blur", "Weichzeichnen"), ("sharpen", "Schärfen"), ("contrast", "Kontrast"), ("brightness", "Helligkeit"),
           ("saturation", "Sättigung"), ("gray", "Graustufen"), ("sepia", "Sepia"), ("invert", "Umkehren"),
           ("posterize", "Farbstufen"), ("threshold", "Schwarzweiß"), ("dither", "Dithering"), ("pixelate", "Verpixeln"),
           ("grain", "Körnung"), ("edges", "Kanten"), ("emboss", "Relief")]
FILTER = Setting("filter", "Filter", "choice", "blur", _FILTER)
STAERKE_AUTO = Port("staerke", "Stärke", auto="None", auto_label="üblich", min=0, max=500, step=0.1)


@node("bild_filter", "Bildfilter", "Bilder", "Verändert ein Bild: weichzeichnen, verpixeln, Schwarzweiß, Körnung und mehr.",
      [BILD, STAERKE_AUTO], [O_BILD], [FILTER], var="gefiltert")
def _bild_filter(c):
    return f'{c.list("bild")}.filter("{c.option("filter")}", {c.n("staerke")})'


@node("pixel_sortieren", "Pixel sortieren", "Bilder", "Glitch: sortiert Abschnitte jeder Bildzeile, das Bild scheint zu tropfen.",
      [BILD, Port("winkel", "Winkel (°)", default=90, step=5),
       Port("unten", "Ab Helligkeit", default=0.25, min=0, max=1, step=0.05),
       Port("oben", "Bis Helligkeit", default=0.9, min=0, max=1, step=0.05),
       Port("laenge", "Länge", default=80, min=2, max=5000, step=5)], [O_BILD],
      [Setting("nach", "Sortieren nach", "choice", "brightness", [("brightness", "Helligkeit"), ("hue", "Farbton"),
                                                                  ("saturation", "Sättigung")]),
       Setting("abschnitte", "Abschnitte", "choice", "threshold", [("threshold", "Nach Helligkeit"), ("edges", "Zwischen Kanten"),
                                                                   ("random", "Zufällig"), ("waves", "Wellen"), ("all", "Ganze Zeilen")])],
      var="sortiert")
def _pixel_sortieren(c):
    return (f'pixel_sort({c.list("bild")}, "{c.option("nach")}", "{c.option("abschnitte")}", low={c.n("unten")}, '
            f'high={c.n("oben")}, angle={c.n("winkel")}, length=max(2, int({c.n("laenge")})))')


@node("farbversatz", "Farbkanäle versetzen", "Bilder", "Glitch: Rot und Blau rutschen auseinander wie bei einem Fehldruck.",
      [BILD, Port("dx", "Versatz x", default=10, step=1), Port("dy", "Versatz y", default=0, step=1)], [O_BILD], var="versetzt")
def _farbversatz(c):
    return f"channel_shift({c.list('bild')}, {c.n('dx')}, {c.n('dy')})"


@node("bildstoerung", "Bildstörung", "Bilder", "Glitch: Streifen und Blöcke springen zur Seite wie bei schlechtem Empfang.",
      [BILD, Port("versatz", "Versatz", default=40, min=0, max=5000, step=5),
       Port("streifen", "Streifen", default=24, min=1, max=500, step=1, int=True),
       Port("anteil", "Anteil (0–1)", default=0.4, min=0, max=1, step=0.05),
       Port("bloecke", "Blöcke", default=0, min=0, max=200, step=1, int=True)], [O_BILD], var="gestoert")
def _bildstoerung(c):
    return (f"slice_shift({c.list('bild')}, {c.n('versatz')}, max(1, {c.n('streifen')}), {c.n('anteil')}, "
            f"blocks={c.n('bloecke')})")


@node("punktieren", "Punktieren", "Bilder", "Verteilt Punkte so, dass sie zusammen das Bild ergeben: dicht im Dunklen, locker im Hellen.",
      [BILD, Port("anzahl", "Punkte", default=3000, min=10, max=20000, step=100, int=True),
       Port("klein", "Kleinster Punkt", default=1.5, min=0, max=100, step=0.5),
       Port("gross", "Größter Punkt", default=6, min=0, max=100, step=0.5),
       Port("kontrast", "Kontrast", default=1.6, min=0.1, max=10, step=0.1)],
      [O_PUNKTE, Port("groesse", "Punktgröße", field=True, var="punktgroessen", one="punktgroesse")],
      [Setting("negativ", "Helle Stellen", "bool", False)], var="punkte")
def _punktieren(c):
    dots = c.hoist("punktierung", lambda: f"stipple({c.list('bild')}, {c.n('anzahl')}, width, height, "
                   f"r=({c.n('klein')} / 2, {c.n('gross')} / 2), contrast={c.n('kontrast')}, invert={c.option('negativ')})",
                   ["bild", "anzahl", "klein", "gross", "kontrast"])
    return {"punkte": f"[(x, y) for x, y, r in {dots}]", "groesse": f"[2 * r for x, y, r in {dots}]"}


@node("ebene_als_bild", "Ebene als Bild", "Bilder", "Macht aus Gezeichnetem ein Bild. So lassen sich Glitch und Filter auf Bausteine anwenden.",
      [EBENE, Port("grund", "Hintergrund", "farbe", "#f4f1ea")], [O_BILD], [Setting("durchsichtig", "Durchsichtig", "bool", False)])
def _ebene_als_bild(c):
    c.need_layer()
    name = c.comp.name("eingefangen")
    bg = "" if c.option("durchsichtig") else c.color("grund")
    c.block([f"with capture({bg}) as {name}:"], lambda: c.sub("ebene"))
    return name


@node("zeitversatz", "Zeitversatz (Slit-Scan)", "Bilder", "Jede Zeile zeigt einen anderen Moment, Bewegtes verdreht sich. Braucht ein bewegtes Bild.",
      [BILD, Port("tiefe", "Zeitspanne (Bilder)", default=60, min=2, max=300, step=5, int=True, fixed=True)], [O_BILD],
      [Setting("achse", "Richtung", "choice", "y", [("y", "Zeilen"), ("x", "Spalten")]),
       Setting("folge", "Verlauf", "choice", "linear", [("linear", "Oben ist jetzt"), ("center", "Mitte ist jetzt")])], own=TIME)
def _zeitversatz(c):
    scan = c.static("scan", f'SlitScan({c.n("tiefe")}, "{c.option("achse")}", "{c.option("folge")}", smooth=True)')
    c.line(f"{scan}.push({c.list('bild')}.resize(400))")
    return c.var("zeitbild", f"to_image({scan}.image())")


@node("nachbearbeiten", "Filter auf alles darunter", "Bilder", "Filtert alles, was bis dahin gezeichnet ist. Die Reihenfolge am Bild entscheidet.",
      [STAERKE_AUTO], [O_EBENE], [Setting("filter", "Filter", "choice", "grain", _FILTER)])
def _nachbearbeiten(c):
    c.line(f'filter("{c.option("filter")}", {c.n("staerke")})')


@node("svg_laden", "SVG laden", "Bilder", "Holt die Linien aus einer SVG-Datei, z. B. zum Verformen, Schraffieren oder Punktieren.",
      [Port("groesse", "Breite", default=600, min=1, max=10000, step=10), cx(), cy()], [O_FORMEN],
      [Setting("datei", "Datei", "svg", "")], var="svg_linien")
def _svg_laden(c):
    name = file_name(c, "datei", "eine SVG-Datei")
    svg = c.once(("svg", name), "zeichnung", f"load_svg({name})")
    k = c.hoist("mass", lambda: f"{c.n('groesse')} / {svg}.width", ["groesse"])
    return (f"[[({c.n('cx')} + (x - {svg}.width / 2) * {k}, {c.n('cy')} + (y - {svg}.height / 2) * {k}) for x, y in p] "
            f"for p, _ in {svg}.all_paths()]")


# ============================================================================ Ton & Eingabe
TON = Port("ton", "Ton", "ton")


@node("ton_laden", "Ton laden", "Ton & Eingabe", "Spielt Musik zum Bild und misst sie. Das Bild läuft dann so lange wie der Ton.", [],
      [out("Ton", "ton", "ton"), Port("laut", "Lautstärke (0–1)", var="lautstaerke"), Port("bass", "Bässe (0–1)", var="baesse"),
       Port("mitten", "Mitten (0–1)", var="mitten"), Port("hoehen", "Höhen (0–1)", var="hoehen"),
       Port("schlag", "Schlag (1 → 0)", var="schlag")],
      [Setting("datei", "Datei", "ton", "beispiel:beat.wav", [("beispiel:beat.wav", "Beispiel-Beat")])], own=TIME)
def _ton_laden(c):
    name = file_name(c, "datei", "eine Tondatei")
    ton = c.once(("ton", name), "ton", f"load_audio({name})")
    return {"ton": ton, "laut": f"{ton}.level(smooth=2)", "bass": f"{ton}.bass()", "mitten": f"{ton}.mid()",
            "hoehen": f"{ton}.treble()", "schlag": f"exp(-6 * {ton}.since_beat())"}


@node("frequenzband", "Frequenzband", "Ton & Eingabe", "Wie laut eine Tonhöhe gerade ist. Mit „Nummer → Anteil“ bekommt jeder Punkt sein eigenes Band.",
      [TON, Port("stelle", "Tonhöhe (0–1)", default=0.5, min=0, max=1, step=0.05)], [out("Stärke (0–1)")],
      [Setting("baender", "Bänder", "number", 32)], var="band")
def _frequenzband(c):
    n, ton = int(c.number("baender", 1, 256)), c.list("ton")
    spectrum = c.per_frame(("spektrum", ton, n), "spektrum", f"{ton}.spectrum({n})")
    return f"{spectrum}[int(constrain({c.n('stelle')}, 0, 0.9999) * {n})]"


@node("wellenform", "Wellenform", "Ton & Eingabe", "Die Schwingung des Tons als Linie wie auf einem Oszilloskop.",
      [TON, Port("hoehe", "Höhe", default=200, min=0, max=5000, step=10), Port("rand", "Rand", default=80, min=0, max=2000, step=5),
       cy()], [O_LINIEN], var="wellenform")
def _wellenform(c):
    r = c.n("rand")
    return (f"[[(lerp({r}, width - {r}, k / 255), {c.n('cy')} + p * {c.n('hoehe')}) "
            f"for k, p in enumerate({c.list('ton')}.waveform(256))]]")


@node("takt", "Takt", "Ton & Eingabe", "Gibt ein Tempo vor, auch ohne Ton. Im Studio folgt er dem eingetippten Takt und Ableton Link.",
      [Port("bpm", "Schläge/Minute", default=120, min=1, max=999, step=1, fixed=True)],
      [Port("puls", "Puls (1 → 0)", var="puls"), Port("phase", "Im Schlag (0–1)"), Port("nr", "Schlag Nummer", var="schlag_nr")], own=TIME)
def _takt(c):
    if sum(spec.key == "takt" for spec in c.comp.nodes.values()) > 1:
        raise GraphError("Es darf nur einen Baustein „Takt“ geben.", c.nid)
    c.static_lines([f"tempo({c.n('bpm')})"])
    return {"puls": "beat_pulse()", "phase": "beat_phase", "nr": "floor(beat)"}


@node("maus", "Maus", "Ton & Eingabe", "Wo Maus oder Finger auf dem Bild sind. Wirkt, wenn 🎮 Interaktiv eingeschaltet ist.", [],
      [out("x", key="x"), out("y", key="y"), Port("druck", "Gedrückt (0/1)", var="gedrueckt")], own=TIME)
def _maus(c):
    return {"x": "mouse_x", "y": "mouse_y", "druck": "1 if mouse_is_pressed else 0"}


@node("midi", "MIDI-Regler", "Ton & Eingabe", "Wert eines Drehreglers am angeschlossenen MIDI-Gerät, zwischen 0 und 1.",
      [Port("start", "Startwert", default=0.5, min=0, max=1, step=0.05)], [out("0 bis 1")],
      [Setting("cc", "Reglernummer", "number", 1)], own=TIME, var="midi_wert")
def _midi(c):
    return f"midi({int(c.number('cc', 0, 127))}, {c.n('start')})"
