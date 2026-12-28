"""Alle Bausteine des Baustein-Editors: Anschlüsse, Einstellungen und der Code, den sie erzeugen."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

TYPES = {"zahl": "Zahl", "farbe": "Farbe", "punkte": "Punkte", "linien": "Linien & Formen", "ebene": "Ebene",
         "bild": "Bild", "ton": "Ton", "koerper": "3D-Körper"}
CATEGORIES = ["Ausgabe", "Zeichnen", "Ebenen", "Punkte", "Linien & Formen", "Werte", "Mathe", "Farbe", "Bilder",
              "Ton & Eingabe", "3D", "Simulation", "Shader"]


@dataclass
class Port:
    """Anschluss. auto = Ausdruck, wenn nichts verbunden und nichts eingetragen ist.
    field = darf sich je Punkt bzw. Linie ändern (Ausgang: Liste mit einem Wert je Punkt, einzeln heißt er one);
    multi = beliebig viele Verbindungen (ebene1, ebene2 …); fixed = gilt nur beim Start; var = Name der Variablen."""
    key: str
    label: str
    type: str = "zahl"
    default: object = None
    min: float | None = None
    max: float | None = None
    step: float | None = None
    auto: str = ""
    auto_label: str = ""
    field: bool = False
    int: bool = False
    multi: bool = False
    fixed: bool = False
    optional: bool = False
    var: str = ""
    one: str = ""

    def to_json(self) -> dict:
        return {k: v for k, v in self.__dict__.items()
                if v is not None and v != "" and v is not False and k not in ("var", "one")}


@dataclass
class Setting:
    key: str
    label: str
    kind: str                       # "choice", "bool", "text", "number", "code" (mehrzeilig), "bild"/"ton"/"svg" (Datei)
    default: object = None
    choices: list = field(default_factory=list)

    def to_json(self) -> dict:
        return dict(self.__dict__)


@dataclass
class Node:
    key: str
    title: str
    category: str
    doc: str
    emit: Callable
    inputs: list = field(default_factory=list)
    outputs: list = field(default_factory=list)
    settings: list = field(default_factory=list)
    own: object = frozenset()       # eigene Abhängigkeiten: Menge oder Funktion(compiler, id)
    atom: bool = False              # Ausdruck direkt einsetzen statt als Variable
    provides_copy: bool = False
    var: str = ""

    def port(self, key: str):
        for p in self.inputs:
            if p.key == key:
                return p
            if p.multi and key.startswith(p.key) and key[len(p.key):].isdecimal() and key.isascii():
                return Port(key, p.label, p.type)
        return None

    def output(self, key: str):
        return next((o for o in self.outputs if o.key == key), None)

    def setting(self, key: str):
        return next((s for s in self.settings if s.key == key), None)

    def to_json(self) -> dict:
        return {"key": self.key, "title": self.title, "category": self.category, "doc": self.doc,
                "inputs": [p.to_json() for p in self.inputs], "outputs": [p.to_json() for p in self.outputs],
                "settings": [s.to_json() for s in self.settings]}


NODES: dict[str, Node] = {}


def node(key, title, category, doc, inputs=(), outputs=(), settings=(), **kw):
    def deco(fn):
        NODES[key] = Node(key, title, category, doc, fn, list(inputs), list(outputs), list(settings), **kw)
        return fn
    return deco


def catalog() -> dict:
    from .compiler import CASTS
    order = sorted(NODES.values(), key=lambda n: CATEGORIES.index(n.category))
    return {"nodes": [n.to_json() for n in order], "types": TYPES, "categories": CATEGORIES,
            "casts": [list(c) for c in sorted(CASTS)]}


# ---------------------------------------------------------------------------- Kurzschreibweisen
def out(label, type_="zahl", key="wert"):
    return Port(key, label, type_)


def cx(label="Mitte x"):
    return Port("cx", label, auto="width / 2", auto_label="Mitte")


def cy(label="Mitte y"):
    return Port("cy", label, auto="height / 2", auto_label="Mitte")


def at(axis):
    return Port(axis, axis, auto=axis, auto_label="Position")


RAND = Port("rand", "Rand", default=80, min=0, max=2000, step=5)
FARBE = Port("farbe", "Farbe", "farbe", "#1f5fbf", field=True)
STAERKE = Port("staerke", "Linienstärke", default=2, min=0, max=200, step=0.5, field=True)
PUNKTE = Port("punkte", "Punkte", "punkte")
LINIEN = Port("linien", "Linien", "linien")
EBENE = Port("ebene", "Ebene", "ebene")
O_PUNKTE, O_LINIEN, O_EBENE = out("Punkte", "punkte", "punkte"), out("Linien", "linien", "linien"), out("Ebene", "ebene", "ebene")
O_FORMEN = out("Formen", "linien", "linien")
ART = Setting("art", "Art", "choice", "flaeche", [("flaeche", "Fläche"), ("umriss", "Umriss")])


# ============================================================================ Ausgabe
@node("bild", "Bild", "Ausgabe", "Das fertige Bild. Ebenen werden der Reihe nach übereinander gezeichnet.",
      [Port("hintergrund", "Hintergrund", "farbe", "#f4f1ea"), Port("ebene", "Ebene", "ebene", multi=True)], [],
      [Setting("breite", "Breite", "number", 800), Setting("hoehe", "Höhe", "number", 800),
       Setting("bilder", "Anzahl Bilder", "number", 150), Setting("fps", "Bilder/Sek.", "number", 30)])
def _bild(c):
    raise AssertionError("wird vom Compiler selbst übersetzt")


# ============================================================================ Zeichnen
def _style(c, fill: bool, varying: bool):
    """Stil als Zeilen: Festes vor der Schleife, was sich je Punkt ändert, darin."""
    if c.varies("farbe") == varying:
        c.line(f"{'fill' if fill else 'stroke'}({c.color('farbe')})")
    if not fill and c.varies("staerke") == varying:
        c.line(f"stroke_weight({c.n('staerke')})")


def _start(c) -> bool:
    fill = c.spec.setting("art") is not None and c.option("art") == "flaeche"
    c.line("no_stroke()" if fill else "no_fill()")
    _style(c, fill, False)
    return fill


@node("kreise", "Kreise", "Zeichnen", "Zeichnet an jedem Punkt einen Kreis. Größe und Farbe dürfen je Punkt anders sein.",
      [PUNKTE, Port("groesse", "Durchmesser", default=20, min=0, max=2000, step=1, field=True), FARBE, STAERKE],
      [O_EBENE], [ART])
def _kreise(c):
    pts, fill = c.list("punkte"), _start(c)

    def body():
        _style(c, fill, True)
        c.line(f"circle({c.item('x')}, {c.item('y')}, {c.n('groesse')})")
    c.each_point(pts, body)


@node("vielecke", "Vielecke", "Zeichnen", "Zeichnet an jedem Punkt ein regelmäßiges Vieleck: Dreieck, Quadrat, Sechseck …",
      [PUNKTE, Port("ecken", "Ecken", default=4, min=3, max=60, step=1, int=True, field=True),
       Port("groesse", "Größe", default=24, min=0, max=2000, step=1, field=True),
       Port("drehung", "Drehung (°)", default=0, step=5, field=True), FARBE, STAERKE], [O_EBENE], [ART])
def _vielecke(c):
    pts, fill = c.list("punkte"), _start(c)

    def body():
        _style(c, fill, True)
        n, r = c.var("ecken", f"max(3, {c.n('ecken')})"), c.var("radius", f"{c.n('groesse')} / 2")
        w = c.var("start", f"radians({c.n('drehung')}) - HALF_PI + PI / {n}")
        c.line(f"polygon([({c.item('x')} + {r} * cos({w} + TAU * k / {n}), "
               f"{c.item('y')} + {r} * sin({w} + TAU * k / {n})) for k in range({n})])")
    c.each_point(pts, body)


@node("striche", "Striche", "Zeichnen", "Zeichnet durch jeden Punkt einen kurzen Strich. Mit Rauschen am Winkel entsteht ein Strömungsbild.",
      [PUNKTE, Port("laenge", "Länge", default=24, min=0, max=2000, step=1, field=True),
       Port("winkel", "Winkel (°)", default=45, step=5, field=True), FARBE, STAERKE], [O_EBENE])
def _striche(c):
    pts = c.list("punkte")
    _start(c)

    def body():
        _style(c, False, True)
        w = c.var("richtung", f"radians({c.n('winkel')})")
        half = c.n("laenge")
        dx, dy = c.var("dx", f"cos({w}) * {half} / 2"), c.var("dy", f"sin({w}) * {half} / 2")
        x, y = c.item("x"), c.item("y")
        c.line(f"line({x} - {dx}, {y} - {dy}, {x} + {dx}, {y} + {dy})")
    c.each_point(pts, body)


@node("linien_zeichnen", "Linien zeichnen", "Zeichnen", "Zeichnet Linien oder die Umrisse von Formen.",
      [LINIEN, Port("farbe", "Farbe", "farbe", "#1d1d1f", field=True), STAERKE], [O_EBENE],
      [Setting("zu", "Schließen", "bool", False), Setting("glatt", "Glätten", "bool", False)])
def _linien_zeichnen(c):
    lines = c.list("linien")
    _start(c)

    def body():
        _style(c, False, True)
        if c.option("glatt"):
            c.line(f"curve(linie, closed={c.option('zu')})")
        else:
            c.line("polygon(linie)" if c.option("zu") else "polyline(linie)")
    c.each_line(lines, body)


@node("flaechen", "Flächen füllen", "Zeichnen", "Füllt Formen mit Farbe. Mit „Skalieren“ unter 1 bleibt zwischen den Formen Luft.",
      [Port("linien", "Formen", "linien"), FARBE,
       Port("skalieren", "Skalieren", default=0.92, min=0, max=3, step=0.02, field=True)], [O_EBENE],
      [Setting("glatt", "Glätten", "bool", False)])
def _flaechen(c):
    shapes = c.list("linien")
    c.line("no_stroke()")
    _style(c, True, False)

    def body():
        _style(c, True, True)
        s = c.n("skalieren")
        shape = "linie"
        if s != "1":
            x, y = c.item("x"), c.item("y")
            shape = c.var("form", f"[({x} + (px - {x}) * {s}, {y} + (py - {y}) * {s}) for px, py in linie]")
        c.line(f"curve({shape}, closed=True)" if c.option("glatt") else f"polygon({shape})")
    c.each_line(shapes, body)


# ============================================================================ Ebenen
@node("drehkopien", "Drehkopien", "Ebenen", "Wiederholt eine Ebene rund um die Mitte, wie in einem Kaleidoskop.",
      [EBENE, Port("anzahl", "Anzahl", default=6, min=1, max=200, step=1, int=True),
       Port("winkel", "Bogen (°)", default=360, step=15), Port("drehung", "Drehung (°)", default=0, step=5),
       Port("groesse", "Größe je Kopie", default=1, min=0.01, max=5, step=0.01), cx(), cy()], [O_EBENE],
      [Setting("spiegeln", "Abwechselnd spiegeln", "bool", False)], provides_copy=True)
def _drehkopien(c):
    c.need_layer()
    n = c.n("anzahl")
    n = c.var("kopien", n) if not n.isdigit() else n

    def before():
        c.line(f"translate({c.n('cx')}, {c.n('cy')})")
        c.line(f"rotate(radians({c.n('drehung')} + {c.n('winkel')} * kopie / {n}))")
        if c.linked("groesse") or c.number("groesse") != 1:
            c.line(f"scale({c.n('groesse')} ** kopie)")
        if c.option("spiegeln"):
            c.line("scale(1, -1 if kopie % 2 else 1)")
        c.line(f"translate(-{c.n('cx')}, -{c.n('cy')})")
    c.copies(n, before, "ebene")


@node("reihe", "Kopien in Reihe", "Ebenen", "Wiederholt eine Ebene und rückt jede Kopie ein Stück weiter.",
      [EBENE, Port("anzahl", "Anzahl", default=5, min=1, max=200, step=1, int=True),
       Port("dx", "Versatz x", default=40, step=5), Port("dy", "Versatz y", default=0, step=5)],
      [O_EBENE], provides_copy=True)
def _reihe(c):
    c.need_layer()
    n = c.n("anzahl")
    n = c.var("kopien", n) if not n.isdigit() else n
    c.copies(n, lambda: c.line(f"translate({c.n('dx')} * kopie, {c.n('dy')} * kopie)"), "ebene")


@node("bewegen", "Verschieben & Drehen", "Ebenen", "Verschiebt, dreht und skaliert eine ganze Ebene um die Mitte.",
      [EBENE, Port("dx", "Verschieben x", default=0, step=5), Port("dy", "Verschieben y", default=0, step=5),
       Port("drehung", "Drehung (°)", default=0, step=5), Port("groesse", "Größe", default=1, min=0.01, max=20, step=0.05),
       cx(), cy()], [O_EBENE])
def _bewegen(c):
    c.need_layer()

    def before():
        c.line(f"translate({c.n('cx')} + {c.n('dx')}, {c.n('cy')} + {c.n('dy')})")
        c.line(f"rotate(radians({c.n('drehung')}))")
        c.line(f"scale({c.n('groesse')})")
        c.line(f"translate(-{c.n('cx')}, -{c.n('cy')})")
    c.with_push(before, "ebene")


@node("mischmodus", "Mischmodus", "Ebenen", "Legt fest, wie sich eine Ebene mit dem Bild darunter mischt, z. B. wie Druckfarbe.",
      [EBENE], [O_EBENE],
      [Setting("modus", "Modus", "choice", "MULTIPLY", [("MULTIPLY", "Multiplizieren"), ("SCREEN", "Aufhellen"),
       ("OVERLAY", "Überlagern"), ("DIFFERENCE", "Differenz"), ("DARKEN", "Abdunkeln"), ("LIGHTEN", "Heller"),
       ("ADD", "Licht addieren")])])
def _mischmodus(c):
    c.need_layer()
    c.with_push(lambda: c.line(f"blend_mode({c.option('modus')})"), "ebene")


@node("gruppe", "Ebenen zusammenfassen", "Ebenen", "Fasst mehrere Ebenen zu einer zusammen, z. B. um sie gemeinsam zu drehen.",
      [Port("ebene", "Ebene", "ebene", multi=True)], [O_EBENE])
def _gruppe(c):
    ports = c.comp.ports(c.nid)
    if not ports:
        c.line("pass")
    for p in ports:
        c.comp.layer(c.comp.links[(c.nid, p.key)][0])


# ============================================================================ Punkte
@node("raster", "Raster", "Punkte", "Punkte in Spalten und Zeilen.",
      [Port("spalten", "Spalten", default=20, min=1, max=300, step=1, int=True),
       Port("zeilen", "Zeilen", default=20, min=1, max=300, step=1, int=True), RAND], [O_PUNKTE],
      [Setting("versetzt", "Zeilen versetzt", "bool", False)], var="raster")
def _raster(c):
    r = c.n("rand")
    x = "x + b / 2 + (zeile % 2 - 0.5) * b / 2" if c.option("versetzt") else "x + b / 2"
    return (f"[({x}, y + h / 2) for x, y, b, h, spalte, zeile in "
            f"grid({c.n('spalten')}, {c.n('zeilen')}, {r}, {r}, width - 2 * {r}, height - 2 * {r})]")


@node("zufallspunkte", "Zufallspunkte", "Punkte", "Punkte an zufälligen Stellen. Der Seed bestimmt, wo sie liegen.",
      [Port("anzahl", "Anzahl", default=300, min=1, max=20000, step=10, int=True), RAND], [O_PUNKTE])
def _zufallspunkte(c):
    r = c.n("rand")
    return f"[(random({r}, width - {r}), random({r}, height - {r})) for _ in range({c.n('anzahl')})]"


@node("streuung", "Gleichmäßig gestreut", "Punkte", "Zufällige Punkte mit Mindestabstand, wirkt natürlicher als reiner Zufall.",
      [Port("abstand", "Abstand", default=30, min=3, max=500, step=1), RAND], [O_PUNKTE], var="streuung")
def _streuung(c):
    r = c.n("rand")
    return f"poisson_disc(width - 2 * {r}, height - 2 * {r}, {c.n('abstand')}, x0={r}, y0={r})"


@node("kreispunkte", "Punkte im Kreis", "Punkte", "Punkte gleichmäßig auf einem Kreis.",
      [Port("anzahl", "Anzahl", default=24, min=1, max=5000, step=1, int=True),
       Port("radius", "Radius", default=250, min=0, max=5000, step=5), Port("drehung", "Drehung (°)", default=0, step=5),
       cx(), cy()], [O_PUNKTE])
def _kreispunkte(c):
    n, r, w = c.n("anzahl"), c.n("radius"), c.n("drehung")
    a = f"radians({w} + 360 * k / {n})"
    return f"[({c.n('cx')} + {r} * cos({a}), {c.n('cy')} + {r} * sin({a})) for k in range({n})]"


@node("blattspirale", "Blattspirale", "Punkte", "Punkte im goldenen Winkel wie in der Sonnenblume.",
      [Port("anzahl", "Anzahl", default=500, min=1, max=10000, step=10, int=True),
       Port("abstand", "Abstand", default=14, min=0.1, max=200, step=0.5),
       Port("winkel", "Winkel (°)", default=137.508, step=0.01), cx(), cy()], [O_PUNKTE], var="spirale")
def _blattspirale(c):
    return (f"[({c.n('cx')} + x, {c.n('cy')} + y) for x, y in "
            f"phyllotaxis({c.n('anzahl')}, {c.n('abstand')}, {c.n('winkel')})]")


@node("punkte_auf_linien", "Punkte auf Linien", "Punkte", "Setzt entlang von Linien in gleichem Abstand Punkte.",
      [LINIEN, Port("abstand", "Abstand", default=20, min=1, max=1000, step=1)], [O_PUNKTE])
def _punkte_auf_linien(c):
    return f"[p for linie in {c.list('linien')} for p in resample(linie, max(0.5, {c.n('abstand')}))]"


@node("punkte_verschieben", "Punkte verschieben", "Punkte", "Verschiebt jeden Punkt einzeln, z. B. mit Zufall oder Rauschen.",
      [PUNKTE, Port("dx", "Versatz x", default=0, step=1, field=True), Port("dy", "Versatz y", default=0, step=1, field=True)],
      [O_PUNKTE])
def _punkte_verschieben(c):
    pts, res = c.list("punkte"), c.var("verschoben", "[]")
    c.each_point(pts, lambda: c.line(
        f"{res}.append(({c.item('x')} + {c.n('dx')}, {c.item('y')} + {c.n('dy')}))"))
    return res


@node("punkte_filtern", "Punkte auswählen", "Punkte", "Behält nur Punkte, deren Wert über der Schwelle liegt.",
      [PUNKTE, Port("wert", "Wert", default=1, step=0.05, field=True),
       Port("schwelle", "Schwelle", default=0.5, step=0.05, field=True)], [O_PUNKTE])
def _punkte_filtern(c):
    pts, res = c.list("punkte"), c.var("auswahl", "[]")

    def body():
        c.line(f"if {c.n('wert')} > {c.n('schwelle')}:")
        c.line(f"{res}.append(({c.item('x')}, {c.item('y')}))", 1)
    c.each_point(pts, body)
    return res


# ============================================================================ Linien & Formen
@node("parallelen", "Parallele Linien", "Linien & Formen", "Gerade Linien nebeneinander. Mit „Linien verformen“ werden Wellen daraus.",
      [Port("anzahl", "Anzahl", default=40, min=1, max=1000, step=1, int=True), RAND,
       Port("schritt", "Punktabstand", default=6, min=1, max=200, step=1)], [O_LINIEN],
      [Setting("richtung", "Richtung", "choice", "waagrecht", [("waagrecht", "Waagrecht"), ("senkrecht", "Senkrecht")])],
      var="linien")
def _parallelen(c):
    n, r = c.n("anzahl"), c.n("rand")
    flat = c.option("richtung") == "waagrecht"
    along, across = ("width", "height") if flat else ("height", "width")
    steps = c.var("schritte", f"max(1, int(({along} - 2 * {r}) / {c.n('schritt')}))")
    u = f"lerp({r}, {along} - {r}, k / {steps})"
    v = f"lerp({r}, {across} - {r}, (nr + 0.5) / {n})"
    point = f"({u}, {v})" if flat else f"({v}, {u})"
    return f"[[{point} for k in range({steps} + 1)] for nr in range({n})]"


@node("ringe", "Ringe", "Linien & Formen", "Konzentrische Kreise als Linien.",
      [Port("anzahl", "Anzahl", default=20, min=1, max=500, step=1, int=True),
       Port("innen", "Innenradius", default=30, min=0, max=5000, step=5),
       Port("aussen", "Außenradius", default=320, min=0, max=5000, step=5), cx(), cy()], [O_FORMEN], var="ringe")
def _ringe(c):
    n = c.n("anzahl")
    r = f"lerp({c.n('innen')}, {c.n('aussen')}, nr / max(1, {n} - 1))"
    return f"[circle_shape({c.n('cx')}, {c.n('cy')}, 2 * {r}, 180) for nr in range({n})]"


@node("superform", "Superform", "Linien & Formen", "Eine Form von Kreis über Stern bis Blüte (Superformel nach Gielis).",
      [Port("ecken", "Zacken", default=6, min=0, max=60, step=1), Port("n1", "Form 1", default=0.4, min=0.05, max=50, step=0.05),
       Port("n2", "Form 2", default=1, min=0, max=50, step=0.1), Port("n3", "Form 3", default=1, min=0, max=50, step=0.1),
       Port("radius", "Radius", default=250, min=1, max=5000, step=5), cx(), cy()], [O_FORMEN], var="superform")
def _superform(c):
    return (f"[superformula({c.n('ecken')}, {c.n('n1')}, {c.n('n2')}, {c.n('n3')}, "
            f"cx={c.n('cx')}, cy={c.n('cy')}, r={c.n('radius')})]")


@node("spirograph", "Spirograph", "Linien & Formen", "Ein Rad rollt in einem Ring und zeichnet eine verschlungene Linie.",
      [Port("ring", "Ring", default=300, min=1, max=5000, step=1), Port("rad", "Rad", default=115, min=1, max=5000, step=1),
       Port("stift", "Stiftabstand", default=95, min=0, max=5000, step=1), cx(), cy()], [O_LINIEN], var="spirograph_linie")
def _spirograph(c):
    return f"[spirograph({c.n('ring')}, {c.n('rad')}, {c.n('stift')}, cx={c.n('cx')}, cy={c.n('cy')})]"


@node("stroemung", "Strömungslinien", "Linien & Formen", "Linien, die einem Winkelfeld folgen und dabei gleichen Abstand halten.",
      [Port("winkel", "Winkel (°)", default=30, step=5, field=True),
       Port("abstand", "Abstand", default=12, min=3, max=200, step=1), RAND], [O_LINIEN], var="stroemung")
def _stroemung(c):
    r, d = c.n("rand"), c.n("abstand")
    fn = c.function("richtung", lambda: f"radians({c.n('winkel')})")
    return f"streamlines({fn}, width - 2 * {r}, height - 2 * {r}, {d}, step=3, x0={r}, y0={r})"


@node("hoehenlinien", "Höhenlinien", "Linien & Formen", "Linien gleicher Höhe wie auf einer Wanderkarte. Der Wert liegt zwischen 0 und 1.",
      [Port("wert", "Höhe (0–1)", default=0.5, step=0.05, field=True),
       Port("anzahl", "Anzahl", default=14, min=1, max=200, step=1, int=True),
       Port("feinheit", "Rastergröße", default=8, min=2, max=100, step=1), RAND], [O_LINIEN], var="hoehenlinien")
def _hoehenlinien(c):
    r, n, d = c.n("rand"), c.n("anzahl"), c.n("feinheit")
    fn = c.function("hoehe", lambda: c.n("wert"))
    return f"contours({fn}, {n}, width - 2 * {r}, height - 2 * {r}, {d}, x0={r}, y0={r})"


@node("voronoi", "Zellen (Voronoi)", "Linien & Formen", "Teilt die Fläche in Zellen, eine rund um jeden Punkt.", [PUNKTE], [O_FORMEN],
      var="zellen")
def _voronoi(c):
    return f"[zelle for zelle in voronoi_cells({c.list('punkte')}, 0, 0, width, height) if len(zelle) > 2]"


@node("netz", "Netz", "Linien & Formen", "Verbindet benachbarte Punkte zu einem Dreiecksnetz.", [PUNKTE], [O_LINIEN], var="netz")
def _netz(c):
    pts = c.named(c.list("punkte"), "punktliste")
    return f"[[{pts}[a], {pts}[b]] for a, b in delaunay_edges({pts})]"


@node("rundreise", "Eine Linie durch alle", "Linien & Formen", "Eine einzige kurze Linie durch alle Punkte.", [PUNKTE], [O_LINIEN],
      var="rundreise")
def _rundreise(c):
    return f"[tsp_path({c.list('punkte')})]"


@node("kreispackung", "Kreispackung", "Linien & Formen", "Füllt die Fläche mit Kreisen, die einander nicht überlappen.",
      [Port("klein", "Kleinster Radius", default=4, min=1, max=1000, step=1),
       Port("gross", "Größter Radius", default=60, min=1, max=2000, step=1),
       Port("luft", "Zwischenraum", default=3, min=0, max=200, step=1), RAND], [O_FORMEN], var="kreispackung")
def _kreispackung(c):
    r = c.n("rand")
    return (f"[circle_shape(x, y, 2 * r) for x, y, r in circle_packing(width - 2 * {r}, height - 2 * {r}, "
            f"{c.n('klein')}, {c.n('gross')}, padding={c.n('luft')}, x0={r}, y0={r})]")


@node("parkett", "Parkettierung", "Linien & Formen", "Lückenlose Muster aus Vielecken.",
      [Port("groesse", "Kantenlänge", default=40, min=8, max=500, step=1)], [O_FORMEN],
      [Setting("muster", "Muster", "choice", "sechsecke", [("quadrate", "Quadrate"), ("dreiecke", "Dreiecke"),
       ("sechsecke", "Sechsecke"), ("3.6.3.6", "Dreiecke & Sechsecke"), ("4.8.8", "Achtecke & Quadrate"),
       ("3.4.6.4", "Drei-, Vier-, Sechsecke"), ("penrose", "Penrose (nie wiederholt)"), ("spectre", "Spectre (nie wiederholt)")])],
      var="parkett")
def _parkett(c):
    return f"tiling({_quote(c.option('muster'))}, width, height, {c.n('groesse')})"


@node("truchet", "Truchet-Kacheln", "Linien & Formen", "Zufällig gedrehte Kacheln, deren Bögen sich zu Schlingen verbinden.",
      [Port("groesse", "Kachelgröße", default=50, min=8, max=500, step=1),
       Port("anteil", "Drehung (0–1)", default=0.5, min=0, max=1, step=0.05)], [O_LINIEN],
      [Setting("stil", "Stil", "choice", "boegen", [("boegen", "Bögen"), ("diagonal", "Diagonalen")])], var="kacheln")
def _truchet(c):
    g = c.n("groesse")
    return (f"truchet(int(width / {g}) + 1, int(height / {g}) + 1, {g}, \"{c.option('stil')}\", bias={c.n('anteil')})")


@node("textform", "Text", "Linien & Formen", "Buchstaben als Formen: zum Füllen, Verformen oder Besetzen mit Punkten.",
      [Port("groesse", "Schriftgröße", default=200, min=5, max=5000, step=5), cx(), cy()], [O_FORMEN],
      [Setting("text", "Text", "text", "plotart")], var="buchstaben")
def _textform(c):
    g = c.n("groesse")
    return f"text_paths({_quote(c.option('text'))}, {c.n('cx')}, {c.n('cy')} + {g} * 0.35, {g}, align=CENTER)"


@node("verformen", "Linien verformen", "Linien & Formen", "Verschiebt jeden Punkt jeder Linie, z. B. mit Rauschen oder Wellen.",
      [LINIEN, Port("dx", "Versatz x", default=0, step=1, field=True), Port("dy", "Versatz y", default=0, step=1, field=True)],
      [O_LINIEN])
def _verformen(c):
    lines, res = c.list("linien"), c.var("verformt", "[]")
    c.each_line_point(lines, lambda: f"({c.item('x')} + {c.n('dx')}, {c.item('y')} + {c.n('dy')})", res)
    return res


@node("schraffur", "Schraffieren", "Linien & Formen", "Füllt Formen mit parallelen Linien, ideal für den Plotter.",
      [Port("linien", "Formen", "linien"), Port("abstand", "Abstand", default=6, min=1, max=200, step=0.5, field=True),
       Port("winkel", "Winkel (°)", default=45, step=5, field=True)], [O_LINIEN])
def _schraffur(c):
    shapes, res = c.list("linien"), c.var("schraffur", "[]")

    def body():
        d, w = c.n("abstand"), c.n("winkel")
        c.line(f"{res}.extend([a, b] for a, b in hatch_polygon(linie, max(0.5, {d}), radians({w})))")
    c.each_line(shapes, body)
    return res


# ============================================================================ Werte
@node("zahl", "Zahl", "Werte", "Eine feste Zahl für mehrere Bausteine.", [], [out("Zahl")],
      [Setting("wert", "Wert", "number", 10)], atom=True)
def _zahl(c):
    from .compiler import num
    return num(c.number("wert"))


@node("regler", "Regler", "Werte", "Ein Schieberegler rechts im Studio. Regler lassen sich würfeln, aufnehmen und per MIDI steuern.",
      [], [out("Wert")], [Setting("name", "Name", "text", "Regler"), Setting("wert", "Wert", "number", 50),
                          Setting("min", "Von", "number", 0), Setting("max", "Bis", "number", 100),
                          Setting("ganz", "Ganze Zahlen", "bool", False)])
def _regler(c):
    from .compiler import GraphError, num
    name = " ".join(c.option("name").split())
    if not name:
        raise GraphError("Der Regler braucht einen Namen.", c.nid)
    for other, spec in c.comp.nodes.items():
        if spec.key == "regler" and other != c.nid and " ".join(
                str(c.comp.values[other].get("name", spec.setting("name").default)).split()) == name:
            raise GraphError(f"Zwei Regler heißen „{name}“. Gib jedem einen eigenen Namen.", c.nid)
    lo, hi, v = c.number("min"), c.number("max"), c.number("wert")
    if hi <= lo:
        raise GraphError("Beim Regler muss „Bis“ größer als „Von“ sein.", c.nid)
    v = min(hi, max(lo, v))
    if c.option("ganz"):
        val = num(int(round(v)))
        return f"param({_quote(name)}, {val}, {num(int(lo))}, {num(int(hi))})"
    return f"param({_quote(name)}, {float(num(v))!r}, {num(lo)}, {num(hi)})"


def _quote(s: str) -> str:
    import json
    return json.dumps(s, ensure_ascii=False)


@node("zeit", "Zeit", "Werte", "Läuft während der Animation von 0 bis 1. Sobald sie verbunden ist, bewegt sich das Bild.",
      [], [out("0 → 1", key="t"), out("Hin und zurück", key="pendel"), out("Winkel (0–360°)", key="winkel")], own=frozenset({"time"}))
def _zeit(c):
    return {"t": "t", "pendel": "wave(t)", "winkel": "360 * t"}


@node("nummer", "Nummer", "Werte", "Der wievielte Punkt oder die wievielte Linie gerade gezeichnet wird.", [],
      [out("Nummer", key="nr"), out("Anteil (0–1)", key="anteil")], own=frozenset({"item"}), var="anteil")
def _nummer(c):
    return {"nr": c.item("i"), "anteil": c.item("anteil")}


@node("position", "Position", "Werte", "Wo der Punkt liegt, der gerade gezeichnet wird.", [],
      [out("x", key="x"), out("y", key="y")], own=frozenset({"item"}), atom=True)
def _position(c):
    return {"x": c.item("x"), "y": c.item("y")}


@node("kopie", "Nummer der Kopie", "Werte", "Zählt die Kopien in „Drehkopien“ und „Kopien in Reihe“ mit.", [],
      [out("Nummer", key="nr"), out("Anteil (0–1)", key="anteil")], own=frozenset({"copy"}), var="kopie_anteil")
def _kopie(c):
    env = c.comp.env
    while "copy" not in env.provides:
        env = env.parent
    return {"nr": "kopie", "anteil": f"kopie / max(1, {env.items} - 1)"}


@node("leinwand", "Leinwand", "Werte", "Breite und Höhe des Bildes.", [], [out("Breite", key="b"), out("Höhe", key="h")], atom=True)
def _leinwand(c):
    return {"b": "width", "h": "height"}


@node("zufall", "Zufall", "Werte", "Für jeden Punkt eine eigene Zufallszahl, die während der Animation gleich bleibt.",
      [Port("von", "Von", default=0, step=1), Port("bis", "Bis", default=1, step=1)], [out("Wert")], own=frozenset({"item"}))
def _zufall(c):
    # Reihe nach der Kennung des Bausteins: andere Bausteine zu löschen ändert das Bild nicht
    key = int("".join(ch for ch in c.nid if ch in "0123456789")[:9] or 0)
    return f"random_at({c.item('i')}, {key}, {c.n('von')}, {c.n('bis')})"


def _noise_time(comp, nid):
    v = comp.values[nid].get("bewegung")
    return frozenset({"time"}) if (nid, "bewegung") in comp.links or v not in (None, "", 0) else frozenset()


@node("rauschen", "Rauschen", "Werte", "Weicher Zufall wie Wolken oder Hügel, Werte zwischen 0 und 1. Mit „Bewegung“ über 0 lebt das Bild.",
      [at("x"), at("y"), Port("groesse", "Fleckengröße", default=200, min=1, max=5000, step=10),
       Port("bewegung", "Bewegung", default=0, min=0, max=10, step=0.1)], [out("0 bis 1")], own=_noise_time, var="rauschen")
def _rauschen(c):
    g = c.n("groesse")
    x, y = f"{c.n('x')} / {g}", f"{c.n('y')} / {g}"
    if _noise_time(c.comp, c.nid):
        return f"loop_noise({x}, {y}, t, speed={c.n('bewegung')})"
    return f"noise({x}, {y})"


@node("abstand", "Abstand zur Mitte", "Werte", "Wie weit der Punkt von der Mitte (oder einer anderen Stelle) entfernt ist.",
      [cx("Ziel x"), cy("Ziel y"), at("x"), at("y")], [out("Abstand")])
def _abstand(c):
    return f"dist({c.n('x')}, {c.n('y')}, {c.n('cx')}, {c.n('cy')})"


@node("winkel_zu", "Winkel zur Mitte", "Werte", "In welche Richtung die Mitte (oder eine andere Stelle) liegt, in Grad.",
      [cx("Ziel x"), cy("Ziel y"), at("x"), at("y")], [out("Winkel (°)")])
def _winkel_zu(c):
    return f"degrees(atan2({c.n('cy')} - {c.n('y')}, {c.n('cx')} - {c.n('x')}))"


# ============================================================================ Mathe
_OPS = {"+": "{a} + {b}", "-": "{a} - {b}", "*": "{a} * {b}", "/": "{a} / ({b} or 1e-9)", "%": "{a} % ({b} or 1e-9)",
        "min": "min({a}, {b})", "max": "max({a}, {b})", "pow": "abs({a}) ** {b}"}


@node("rechnen", "Rechnen", "Mathe", "Verknüpft zwei Zahlen.",
      [Port("a", "a", default=0, step=1), Port("b", "b", default=1, step=1)], [out("Ergebnis")],
      [Setting("op", "Rechnung", "choice", "*", [("+", "a + b"), ("-", "a − b"), ("*", "a × b"), ("/", "a ÷ b"),
       ("%", "Rest von a ÷ b"), ("min", "kleinere Zahl"), ("max", "größere Zahl"), ("pow", "a hoch b")])])
def _rechnen(c):
    return _OPS[c.option("op")].format(a=c.n("a"), b=c.n("b"))


_FN = {"sin": "sin(radians({a}))", "cos": "cos(radians({a}))", "abs": "abs({a})", "sqrt": "sqrt(abs({a}))",
       "floor": "floor({a})", "round": "round({a})", "neg": "0 - {a}", "inv": "1 - {a}", "ease": "ease_in_out({a})"}


@node("funktion", "Funktion", "Mathe", "Rechnet eine Zahl um, z. B. Sinus eines Winkels in Grad.",
      [Port("a", "a", default=0, step=1)], [out("Ergebnis")],
      [Setting("fn", "Funktion", "choice", "sin", [("sin", "Sinus (°)"), ("cos", "Kosinus (°)"), ("abs", "Betrag"),
       ("sqrt", "Wurzel"), ("floor", "Abrunden"), ("round", "Runden"), ("neg", "Vorzeichen umkehren"), ("inv", "1 − a"),
       ("ease", "Sanft (0–1)")])])
def _funktion(c):
    return _FN[c.option("fn")].format(a=c.n("a"))


@node("umrechnen", "Bereich umrechnen", "Mathe", "Bildet einen Zahlenbereich auf einen anderen ab, z. B. 0–1 auf 5–40.",
      [Port("wert", "Wert", default=0.5, step=0.05), Port("a1", "Von", default=0, step=0.1), Port("a2", "Bis", default=1, step=0.1),
       Port("b1", "Neu von", default=0, step=1), Port("b2", "Neu bis", default=100, step=1)], [out("Ergebnis")],
      [Setting("begrenzen", "Begrenzen", "bool", True)], var="umgerechnet")
def _umrechnen(c):
    lim = ", clamp=True" if c.option("begrenzen") else ""
    return f"map_range({c.n('wert')}, {c.n('a1')}, {c.n('a2')}, {c.n('b1')}, {c.n('b2')}{lim})"


@node("welle", "Welle", "Mathe", "Weiche Schwingung zwischen 0 und 1. „Länge“ ist der Weg für eine ganze Schwingung.",
      [Port("wert", "Wert", auto="x", auto_label="x"), Port("laenge", "Länge", default=200, min=0.001, step=10),
       Port("phase", "Phase (0–1)", default=0, step=0.05)], [out("0 bis 1")])
def _welle(c):
    length = c.n("laenge")
    if c.linked("laenge") or length == "0":
        length = f"({length} or 1e-9)"               # nicht durch null teilen
    return f"wave({c.n('wert')} / {length}, phase={c.n('phase')})"


@node("wenn", "Wenn … dann", "Mathe", "Wählt zwischen zwei Zahlen: Ist a größer als b, gilt „dann“, sonst „sonst“.",
      [Port("a", "a", default=0, step=0.1), Port("b", "b", default=0.5, step=0.1), Port("dann", "dann", default=1, step=1),
       Port("sonst", "sonst", default=0, step=1)], [out("Ergebnis")])
def _wenn(c):
    return f"{c.n('dann')} if {c.n('a')} > {c.n('b')} else {c.n('sonst')}"


@node("formel", "Formel", "Mathe", "Eigene Rechnung mit a, b, c und d, z. B. sin(a) * 40 + b. ^ steht für hoch.",
      [Port(k, k, default=0, step=1) for k in "abcd"], [out("Ergebnis")], [Setting("text", "Formel", "text", "a * 2 + b")])
def _formel(c):
    from .compiler import formula_expr
    return formula_expr(c.option("text"), {k: (lambda k=k: c.n(k)) for k in "abcd"}, c.nid)


# ============================================================================ Farbe
@node("farbe", "Farbe", "Farbe", "Eine feste Farbe für mehrere Bausteine.", [Port("farbe", "Farbe", "farbe", "#c8553d")],
      [out("Farbe", "farbe", "aus")], atom=True)
def _farbe(c):
    return c.color("farbe")


def _palettes():
    from ..sketch.color import PALETTES
    return [("", "Zufällig (je Seed)")] + [(p, p.replace("_", " ").capitalize()) for p in sorted(PALETTES)]


def use_palette(c, key="palette") -> str:
    """Name der Farbliste; dieselbe Palette wird nur einmal geladen."""
    name = c.option(key)
    return c.once(("palette", name), "palette_farben", f"palette({_quote(name) if name else ''})")


@node("palette", "Farbverlauf", "Farbe", "Farbe aus einer fertigen Palette. Die Stelle läuft von 0 bis 1.",
      [Port("stelle", "Stelle (0–1)", default=0.5, min=0, max=1, step=0.05)], [out("Farbe", "farbe", "farbe")],
      [Setting("palette", "Palette", "choice", "nacht", _palettes()), Setting("stufen", "Harte Stufen", "bool", False)],
      var="farbton")
def _palette(c):
    pal, s = use_palette(c), c.n("stelle")
    if c.option("stufen"):
        return f"{pal}[int(constrain({s}, 0, 0.9999) * len({pal}))]"
    return f'color_ramp({pal}, constrain({s}, 0, 1), "oklab")'


@node("farbton", "Farbton", "Farbe", "Farbe aus Farbton (0–360), Sättigung und Helligkeit (0–100).",
      [Port("h", "Farbton", default=210, min=0, max=360, step=5), Port("s", "Sättigung", default=70, min=0, max=100, step=5),
       Port("b", "Helligkeit", default=90, min=0, max=100, step=5)], [out("Farbe", "farbe", "farbe")], var="farbton")
def _farbton(c):
    return f"hsb({c.n('h')} % 360, {c.n('s')}, {c.n('b')})"


@node("farben_mischen", "Farben mischen", "Farbe", "Mischt zwei Farben. 0 ist ganz A, 1 ganz B.",
      [Port("a", "A", "farbe", "#1f5fbf"), Port("b", "B", "farbe", "#f2b84b"),
       Port("anteil", "Anteil (0–1)", default=0.5, min=0, max=1, step=0.05)], [out("Farbe", "farbe", "farbe")],
      [Setting("art", "Art", "choice", "oklab", [("oklab", "Gleichmäßig"), ("pigment", "Wie Malfarbe"), ("rgb", "Bildschirm")])],
      var="mischung")
def _farben_mischen(c):
    return f'lerp_color({c.color("a")}, {c.color("b")}, constrain({c.n("anteil")}, 0, 1), "{c.option("art")}")'


@node("deckkraft", "Deckkraft", "Farbe", "Macht eine Farbe durchscheinend.",
      [Port("farbe", "Farbe", "farbe", "#1f5fbf"), Port("deckkraft", "Deckkraft (0–1)", default=0.5, min=0, max=1, step=0.05)],
      [out("Farbe", "farbe", "aus")], var="durchscheinend")
def _deckkraft(c):
    return f"color({c.color('farbe')}).alpha(constrain({c.n('deckkraft')}, 0, 1))"


from . import media, scenes  # noqa: E402,F401  – Bilder, Ton, 3D, Simulationen und Shader melden sich selbst an
