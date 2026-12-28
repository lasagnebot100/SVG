"""Bausteine für 3D, Simulationen und Shader."""
from __future__ import annotations

from . import shaders
from .catalog import O_EBENE, O_FORMEN, O_LINIEN, O_PUNKTE, PUNKTE, Port, Setting, cx, cy, node, out, use_palette
from .compiler import NodeContext
from .media import O_BILD, PALETTE, TIME

# ============================================================================ 3D
KOERPER, O_KOERPER = Port("koerper", "Körper", "koerper"), out("Körper", "koerper", "koerper")
KOERPER_JE = Port("koerper", "Körper", "koerper", field=True)
FARBE3 = Port("farbe", "Farbe", "farbe", "#c8553d")
DARSTELLUNG = Setting("art", "Darstellung", "choice", "flaeche", [("flaeche", "Fläche"), ("gitter", "Drahtgitter")])
_PROFILE = [("kugel", "Kugel"), ("halbkugel", "Halbkugel"), ("kegel", "Kegel"), ("zylinder", "Zylinder"), ("zapfen", "Zapfen")]


def _paint(c, color=True):
    """Farbe des Körpers als Fläche oder Drahtgitter."""
    if c.option("art") == "gitter":
        c.line("no_fill()")
        c.line(f"stroke({c.color('farbe')})")
        c.line("stroke_weight(1)")
    else:
        c.line("no_stroke()")
        if color:
            c.line(f"fill({c.color('farbe')})")


@node("szene", "3D-Szene", "3D", "Beleuchtet Körper und zeigt sie als Ebene. Drehung mit „Zeit → Winkel“ verbinden: Die Szene dreht sich.",
      [Port("koerper", "Körper", "koerper", multi=True), Port("drehung", "Drehung (°)", default=30, step=5),
       Port("neigung", "Neigung (°)", default=25, step=5), Port("groesse", "Größe", default=1, min=0.01, max=50, step=0.05),
       Port("licht", "Lichtfarbe", "farbe", "#cfcfcf"), Port("schatten", "Schattenfarbe", "farbe", "#585868")], [O_EBENE],
      [Setting("blick", "Blick", "choice", "perspektive", [("perspektive", "Perspektive"), ("parallel", "Ohne Fluchtpunkt")]),
       Setting("maus", "Mit Maus drehen", "bool", False)])
def _szene(c):
    ports = [p for p in c.comp.ports(c.nid) if p.type == "koerper"]
    if not ports:
        c.comp.warnings.append("An der 3D-Szene hängt noch kein Körper.")

    def body():
        if c.option("maus"):
            c.line("orbit_control()")
        if c.option("blick") == "parallel":
            c.line("ortho()")
        c.line(f"ambient_light({c.color('schatten')})")
        c.line(f"directional_light({c.color('licht')}, 0.5, 0.7, -0.8)")
        c.line("translate(width / 2, height / 2)")
        c.line(f"rotate_x(-radians({c.n('neigung')}))")
        c.line(f"rotate_y(radians({c.n('drehung')}))")
        if c.linked("groesse") or c.number("groesse") != 1:
            c.line(f"scale({c.n('groesse')})")
        for p in ports:
            c.sub(p.key)
    c.block(["with scene3d():"], body)


@node("quader", "Quader", "3D", "Würfel, Balken oder Platte. „Stehend“ stellt ihn auf den Boden, statt ihn mittig zu setzen.",
      [Port("breite", "Breite", default=200, min=0, max=5000, step=5), Port("hoehe", "Höhe", default=200, min=0, max=5000, step=5),
       Port("tiefe", "Tiefe", default=200, min=0, max=5000, step=5), FARBE3], [O_KOERPER],
      [DARSTELLUNG, Setting("stehend", "Stehend", "bool", False)])
def _quader(c):
    _paint(c)
    w, h, d = c.n("breite"), c.n("hoehe"), c.n("tiefe")
    if not c.option("stehend"):
        c.line(f"box({w}, {h}, {d})")
        return
    c.line("with push():")
    c.line(f"translate(0, -{h} / 2, 0)", 1)
    c.line(f"box({w}, {h}, {d})", 1)


@node("kugel", "Kugel", "3D", "Eine Kugel.", [Port("radius", "Radius", default=120, min=0, max=5000, step=5), FARBE3], [O_KOERPER],
      [DARSTELLUNG, Setting("feinheit", "Feinheit", "number", 20)])
def _kugel(c):
    n = int(c.number("feinheit", 3, 80))
    _paint(c)
    c.line(f"sphere({c.n('radius')}, {n}, {max(2, n * 2 // 3)})")


@node("zylinder", "Zylinder & Kegel", "3D", "Säule, Kegel oder mit wenigen Ecken ein Prisma oder eine Pyramide.",
      [Port("radius", "Radius", default=90, min=0, max=5000, step=5), Port("hoehe", "Höhe", default=220, min=0, max=5000, step=5), FARBE3],
      [O_KOERPER], [Setting("form", "Form", "choice", "cylinder", [("cylinder", "Zylinder"), ("cone", "Kegel")]),
                    Setting("ecken", "Ecken", "number", 28), DARSTELLUNG])
def _zylinder(c):
    _paint(c)
    c.line(f"{c.option('form')}({c.n('radius')}, {c.n('hoehe')}, {int(c.number('ecken', 3, 200))})")


@node("ring3d", "Ring", "3D", "Ein Ring (Torus) wie ein Reifen.",
      [Port("radius", "Radius", default=150, min=0, max=5000, step=5), Port("dicke", "Dicke", default=45, min=0, max=5000, step=5), FARBE3],
      [O_KOERPER], [DARSTELLUNG])
def _ring3d(c):
    _paint(c)
    c.line(f"torus({c.n('radius')}, {c.n('dicke')} / 2)")


@node("drehkoerper", "Drehkörper", "3D", "Zapfen, Halbkugel und andere runde Körper wie von der Töpferscheibe.",
      [Port("groesse", "Größe", default=200, min=1, max=5000, step=5), FARBE3], [O_KOERPER],
      [Setting("profil", "Profil", "choice", "zapfen", _PROFILE), DARSTELLUNG])
def _drehkoerper(c):
    form = c.hoist("drehform", lambda: f'lathe("{c.option("profil")}", {c.n("groesse")})', ["groesse"])
    _paint(c)
    c.line(f"mesh(*{form}, True)")


@node("gelaende", "Gelände", "3D", "Landschaft aus einem Wert zwischen 0 und 1, z. B. Rauschen oder Bild abtasten. Auch die Farbe darf wechseln.",
      [Port("wert", "Wert (0–1)", default=0.5, step=0.05, field=True), Port("hoehe", "Höhe", default=260, step=10),
       Port("groesse", "Seitenlänge", default=560, min=1, max=5000, step=10),
       Port("farbe", "Farbe", "farbe", "#5f8f5a", field=True)], [O_KOERPER],
      [Setting("feinheit", "Felder je Seite", "number", 36), DARSTELLUNG])
def _gelaende(c):
    n = int(c.number("feinheit", 2, 120))
    fn = c.function("gelaende", lambda: c.n("wert"))
    side, h = c.n("groesse"), c.n("hoehe")
    grid = c.var("felder", f"[({side} * (i % {n + 1} / {n} - 0.5), {side} * (i // {n + 1} / {n} - 0.5)) "
                           f"for i in range({(n + 1) ** 2})]")
    pts = c.var("gipfel", f"[(x, {h} * (0.5 - {fn}(x + width / 2, z + height / 2)), z) for x, z in {grid}]")
    faces = c.var("flaechen", f"[(i, i + 1, i + {n + 2}, i + {n + 1}) for i in range({n * (n + 1)}) if i % {n + 1} < {n}]")
    if c.varies("farbe") and c.option("art") == "flaeche":
        shade = c.function("gelaendefarbe", lambda: c.color("farbe"))
        cols = c.var("farben", f"[{shade}({grid}[f[0]][0] + width / 2, {grid}[f[0]][1] + height / 2) for f in {faces}]")
        _paint(c, False)
        c.line("fill(255)")
        c.line(f"mesh({pts}, {faces}, False, {cols})")
        return
    if c.varies("farbe"):
        from .compiler import GraphError
        raise GraphError("Im Drahtgitter hat das Gelände nur eine Farbe.", c.nid)
    _paint(c)
    c.line(f"mesh({pts}, {faces})")


@node("metakugeln", "Verschmelzende Kugeln", "3D", "Kugeln, die ineinanderfließen wie in einer Lavalampe. Umlauf mit „Zeit → 0 → 1“ verbinden.",
      [Port("anzahl", "Anzahl", default=12, min=1, max=40, step=1, int=True, fixed=True),
       Port("groesse", "Kugelgröße", default=80, min=5, max=1000, step=5), Port("weite", "Ausbreitung", default=190, min=0, max=5000, step=10),
       Port("umlauf", "Umlauf (0–1)", default=0, step=0.05), FARBE3], [O_KOERPER], [DARSTELLUNG])
def _metakugeln(c):
    paths = c.once(("bahnen", c.nid), "bahnen",
                   f"[(random(0.15, 1), random_choice([-2, -1, 1, 2]), random(TAU), random(TAU), random(0.6, 1.2)) "
                   f"for _ in range({c.n('anzahl')})]")
    w, g, u = c.n("weite"), c.n("groesse"), c.n("umlauf")
    balls = (f"[({w} * r * cos(a + TAU * k * {u}), {w} * sin(b + TAU * {u}), {w} * r * sin(a + TAU * k * {u}), {g} * p) "
             f"for r, k, a, b, p in {paths}]")
    form = c.var("tropfen", f"metaballs({balls}, cell=max(4, {g} / 6))")
    _paint(c)
    c.line(f"mesh(*{form}, True)")


_FORMELN = {
    "gyroid": ("Gyroid", "np.sin(x) * np.cos(y) + np.sin(y) * np.cos(z) + np.sin(z) * np.cos(x)"),
    "schwarz": ("Schwarz P", "np.cos(x) + np.cos(y) + np.cos(z)"),
    "diamant": ("Diamant", "np.sin(x) * np.sin(y) * np.sin(z) + np.sin(x) * np.cos(y) * np.cos(z) "
                           "+ np.cos(x) * np.sin(y) * np.cos(z) + np.cos(x) * np.cos(y) * np.sin(z)"),
}


@node("formelflaeche", "Formelfläche", "3D", "Schwammartige Fläche aus einer Formel, von einer Kugel begrenzt.",
      [Port("groesse", "Durchmesser", default=460, min=20, max=5000, step=10), Port("waben", "Wiederholungen", default=2, min=0.5, max=6, step=0.25),
       Port("dicke", "Wandstärke", default=0.6, min=0.1, max=1.5, step=0.05), Port("phase", "Verschiebung (0–1)", default=0, step=0.05),
       FARBE3], [O_KOERPER], [Setting("formel", "Formel", "choice", "gyroid", [(k, v[0]) for k, v in _FORMELN.items()]),
                              Setting("feinheit", "Feinheit", "number", 40), DARSTELLUNG])
def _formelflaeche(c):
    n = int(c.number("feinheit", 10, 90))

    def make():
        name, g = c.comp.name("wand"), c.n("groesse")
        k = c.var("masche", f"TAU * {c.n('waben')} / {g}")
        shift, d = c.n("phase"), c.n("dicke")
        c.line(f"def {name}(x, y, z):")
        c.line(f"rund = {g} / 2 - np.sqrt(x * x + y * y + z * z)", 1)
        c.line(f"x, y, z = {k} * x + TAU * {shift}, {k} * y, {k} * z", 1)
        c.line(f"return np.minimum(({d} - np.abs({_FORMELN[c.option('formel')][1]})) / {k}, rund)", 1)
        return f"isosurface({name}, {g} * 1.04, detail={n})"
    _numpy(c)
    form = c.hoist("formel", make, ["groesse", "waben", "dicke", "phase"])
    _paint(c)
    c.line(f"mesh(*{form}, True)")


def _numpy(c):
    if "numpy" not in c.comp.shared:
        c.comp.shared["numpy"] = "np"
        c.static_lines(["import numpy as np"])


@node("wuchskoerper", "Koralle", "3D", "Ein Körper, der wächst und sich dabei faltet wie eine Hirnkoralle. Jeder Seed ergibt eine andere.",
      [Port("zellen", "Zellen", default=2500, min=100, max=8000, step=100, int=True, fixed=True),
       Port("groesse", "Größe", default=2, min=0.1, max=50, step=0.1), FARBE3], [O_KOERPER],
      [Setting("stil", "Stil", "choice", "falten", [("falten", "Falten"), ("knospen", "Knospen")]), DARSTELLUNG])
def _wuchskoerper(c):
    key = ("koralle", c.nid)
    if key not in c.comp.shared:
        c.comp.shared[key] = name = c.static("koralle", f'SurfaceGrowth(radius=60, spacing=10, style="{c.option("stil")}")')
        c.static_lines([f"{name}.grow({c.n('zellen')})"])
    form = c.once((*key, "netz"), "korallennetz", f"{c.comp.shared[key]}.mesh")
    _paint(c)
    size = c.n("groesse")
    c.line("with push():")
    c.line(f"scale({size})", 1)
    c.line(f"mesh(*{form}, True)", 1)


@node("koerper_bewegen", "Körper bewegen", "3D", "Verschiebt, dreht und skaliert Körper im Raum. y zeigt nach unten, z nach vorne.",
      [KOERPER, *(Port(f"d{a}", f"Verschieben {a}", default=0, step=10) for a in "xyz"),
       *(Port(f"r{a}", f"Drehen um {a} (°)", default=0, step=5) for a in "xyz"),
       Port("groesse", "Größe", default=1, min=0.01, max=50, step=0.05)], [O_KOERPER])
def _koerper_bewegen(c):
    c.need_layer("koerper")

    def body():
        if any(c.linked(f"d{a}") or c.number(f"d{a}") for a in "xyz"):
            c.line(f"translate({c.n('dx')}, {c.n('dy')}, {c.n('dz')})")
        for a in "zyx":
            if c.linked(f"r{a}") or c.number(f"r{a}"):
                c.line(f"rotate_{a}(radians({c.n(f'r{a}')}))")
        if c.linked("groesse") or c.number("groesse") != 1:
            c.line(f"scale({c.n('groesse')})")
        c.sub("koerper")
    c.block(["with push():"], body)


@node("koerper_gruppe", "Körper zusammenfassen", "3D", "Fasst mehrere Körper zu einem zusammen.",
      [Port("koerper", "Körper", "koerper", multi=True)], [O_KOERPER])
def _koerper_gruppe(c):
    ports = c.comp.ports(c.nid)
    if not ports:
        c.line("pass")
    for p in ports:
        c.sub(p.key)


@node("koerper_an_punkten", "Körper an Punkten", "3D", "Stellt an jeden Punkt einen Körper. Größe und Farbe dürfen je Punkt anders sein.",
      [KOERPER_JE, PUNKTE, Port("hoehe", "Höhe über Boden", default=0, step=5, field=True)], [O_KOERPER],
      [Setting("lage", "Punkte liegen", "choice", "boden", [("boden", "Am Boden"), ("wand", "An der Wand")])])
def _koerper_an_punkten(c):
    c.need_layer("koerper")

    def before(s):
        h, floor = c.n("hoehe"), c.option("lage") == "boden"
        c.line(f"translate(x{s} - width / 2, -{h}, y{s} - height / 2)" if floor
               else f"translate(x{s} - width / 2, y{s} - height / 2, {h})")
    c.each_body(c.list("punkte"), "(x{s}, y{s})", "koerper", before)


@node("koerper_rundum", "Körper rundum", "3D", "Verteilt einen Körper gleichmäßig auf einer Kugel oder einem Kegel wie die Stacheln eines Kaktus.",
      [KOERPER_JE, Port("anzahl", "Anzahl", default=120, min=1, max=3000, step=10, int=True),
       Port("groesse", "Radius", default=200, min=0, max=5000, step=5)], [O_KOERPER],
      [Setting("profil", "Verteilt auf", "choice", "kugel", _PROFILE), Setting("ausrichten", "Nach außen drehen", "bool", True)])
def _koerper_rundum(c):
    c.need_layer("koerper")
    places = c.hoist("plaetze", lambda: f'phyllotaxis3d({c.n("anzahl")}, {c.n("groesse")}, "{c.option("profil")}")',
                     ["anzahl", "groesse"])

    def before(s):
        c.line(f"translate(x{s}, y{s}, z{s})")
        if c.option("ausrichten"):                    # danach zeigt „oben“ des Körpers von der Oberfläche weg
            c.line(f"rotate_y(drehung{s})")
            c.line(f"rotate_z(neigung{s} + HALF_PI)")
    c.each_body(places, "(x{s}, y{s}, z{s}, drehung{s}, neigung{s})", "koerper", before)


@node("wuerfelgitter", "Würfelgitter", "3D", "Wiederholt einen Körper in alle drei Richtungen.",
      [KOERPER_JE, Port("anzahl", "Anzahl je Seite", default=4, min=1, max=15, step=1, int=True),
       Port("abstand", "Abstand", default=110, min=0, max=5000, step=5)], [O_KOERPER])
def _wuerfelgitter(c):
    c.need_layer("koerper")
    n, d = c.n("anzahl"), c.n("abstand")
    mid = f"({n} - 1) / 2"
    places = c.hoist("plaetze", lambda: f"[({d} * (a - {mid}), {d} * (b - {mid}), {d} * (k - {mid})) "
                     f"for a in range({n}) for b in range({n}) for k in range({n})]", ["anzahl", "abstand"])
    c.each_body(places, "(x{s}, y{s}, z{s})", "koerper", lambda s: c.line(f"translate(x{s}, y{s}, z{s})"))


# ============================================================================ Simulationen
def fixed(key, label, default, **kw):
    return Port(key, label, default=default, fixed=True, **kw)


VORLAUF = fixed("vorlauf", "Vorlauf (Schritte)", 60, min=0, max=5000, step=10, int=True)
SCHRITTE = Port("schritte", "Schritte je Bild", default=2, min=0, max=50, step=1, int=True)


def _create(c: NodeContext, base: str, call: str, live: dict | None = None) -> str:
    """Simulation einmal anlegen. live: Eigenschaft → Eingang; Verbundenes wird in jedem Bild neu gesetzt."""
    live = live or {}
    args = "".join(f", {attr}={c.n(key)}" for attr, key in live.items() if not c.linked(key))
    name = c.static(base, call[:-1] + args + ")")
    for attr, key in live.items():
        if c.linked(key):
            c.line(f"{name}.{attr} = {c.n(key)}")
    return name


def _warmup(c, name: str):
    if c.linked("vorlauf") or c.number("vorlauf"):
        c.static_lines([f"{name}.step({c.n('vorlauf')})"])


def sim(key, title, doc, inputs, outputs, settings=(), **kw):
    return node(key, title, "Simulation", doc, inputs, outputs, settings, **{"own": TIME, **kw})


@sim("schwarm", "Schwarm", "Vögel oder Fische, die einander folgen und ausweichen (Boids).",
     [fixed("anzahl", "Anzahl", 200, min=2, max=2000, step=10, int=True), Port("tempo", "Tempo", default=3, min=0.1, max=50, step=0.5),
      Port("trennung", "Abstand halten", default=1.5, min=0, max=10, step=0.1),
      Port("ausrichtung", "Ausrichten", default=1, min=0, max=10, step=0.1),
      Port("zusammenhalt", "Zusammenhalten", default=1, min=0, max=10, step=0.1),
      Port("groesse", "Pfeilgröße", default=8, min=0.5, max=500, step=1), VORLAUF],
     [O_PUNKTE, Port("winkel", "Flugrichtung (°)", field=True, var="flugrichtungen", one="flugrichtung"),
      Port("pfeile", "Pfeile", "linien", var="pfeile")], var="schwarm_punkte")
def _schwarm(c):
    f = _create(c, "schwarm", f"Flock({c.n('anzahl')}, width, height)",
                {"max_speed": "tempo", "separation": "trennung", "alignment": "ausrichtung", "cohesion": "zusammenhalt"})
    _warmup(c, f)
    c.line(f"{f}.step()")
    g = c.n("groesse")
    return {"punkte": f"[(b.x, b.y) for b in {f}.boids]", "winkel": f"[degrees(b.angle) for b in {f}.boids]",
            "pfeile": f"[[(b.x + {g} * r * cos(b.angle + a), b.y + {g} * r * sin(b.angle + a)) "
                      f"for r, a in ((1.4, 0), (1, 2.6), (1, -2.6))] for b in {f}.boids]"}


_PILZ = {"adern": (15, 45, 9, 6, 0.15), "waben": (45, 45, 9, 6, 0.15), "faeden": (30, 10, 20, 10, 0.33)}


@sim("schleimpilz", "Schleimpilz", "Teilchen folgen ihrer eigenen Duftspur und bilden Adernetze (Physarum).",
     [Port("maschen", "Maschenweite", default=1, min=0.2, max=4, step=0.1), Port("verblassen", "Verblassen", default=0.1, min=0.01, max=1, step=0.01),
      SCHRITTE, fixed("aufloesung", "Auflösung", 260, min=40, max=800, step=20, int=True), VORLAUF], [O_BILD],
     [Setting("stil", "Stil", "choice", "adern", [("adern", "Adern"), ("waben", "Waben"), ("faeden", "Fäden")]),
      Setting("start", "Start", "choice", "zufall", [("zufall", "Überall"), ("kreis", "Kreis"), ("ring", "Ring"), ("mitte", "Mitte")])],
     var="pilz_bild")
def _schleimpilz(c):
    sensor, turn, distance, sat, density = _PILZ[c.option("stil")]
    n = c.static("aufloesung", c.n("aufloesung"))
    p = _create(c, "pilz", f"Physarum({n}, max(8, int({n} * height / width)), agents=int({n} ** 2 * {density} * height / width), "
                f'sensor_angle={sensor}, turn_angle={turn}, saturation={sat}, start="{c.option("start")}")', {"decay": "verblassen"})
    c.line(f"{p}.sensor_distance = {distance} * {c.n('maschen')}")
    _warmup(c, p)
    c.line(f"{p}.step({c.n('schritte')})")
    return f"to_image({p}.field())"


@sim("tinte", "Tinte im Wasser", "Farbige Strahlen, die sich in einer Flüssigkeit zu Wirbeln einrollen.",
     [Port("papier", "Wasserfarbe", "farbe", "#f4f1ea"), fixed("strahlen", "Strahlen", 4, min=1, max=12, step=1, int=True),
      Port("kraft", "Kraft", default=0.5, min=0, max=5, step=0.1), Port("wirbel", "Wirbel", default=0.25, min=0, max=1, step=0.05),
      Port("verblassen", "Verblassen", default=0.002, min=0, max=0.2, step=0.002),
      fixed("aufloesung", "Auflösung", 140, min=30, max=400, step=10, int=True), VORLAUF], [O_BILD], [PALETTE], var="tinte_bild")
def _tinte(c):
    pal, n = use_palette(c), c.static("aufloesung", c.n("aufloesung"))
    rows = c.static("zeilen", f"max(8, int({n} * height / width))")
    f = _create(c, "wasser", f"Fluid({n}, {rows})", {"swirl": "wirbel", "fade": "verblassen"})
    fn, m = c.comp.name("tinte_schritt"), c.n("strahlen")
    c.static_lines([
        f"def {fn}(nr, kraft):", f"    for k in range({m}):", f"        a = TAU * k / {m} + 0.4",
        "        b = a + PI + 0.7 * sin(nr * 0.05 + k * 2)              # Düsen schwenken hin und her",
        f"        {f}.paint({n} / 2 + cos(a) * {n} * 0.38, {rows} / 2 + sin(a) * {rows} * 0.38, cos(b) * kraft, sin(b) * kraft,",
        f"                {pal}[k % len({pal})], radius={n} / 26)", f"    {f}.step()"])
    if c.linked("vorlauf") or c.number("vorlauf"):
        c.static_lines([f"for nr in range({c.n('vorlauf')}):", f"    {fn}(nr - {c.n('vorlauf')}, 0.5)"])
    c.line(f"{fn}(frame_count, {c.n('kraft')})")
    return f"to_image({f}.image({c.color('papier')}))"


@sim("leben", "Game of Life", "Zellen, die nach einfachen Regeln leben und sterben. Das Alter eignet sich für Farben.",
     [fixed("groesse", "Zellgröße", 12, min=3, max=200, step=1, int=True), fixed("dichte", "Dichte (0–1)", 0.3, min=0.01, max=1, step=0.05),
      Port("takt", "Bilder je Schritt", default=3, min=1, max=100, step=1, int=True)],
     [O_PUNKTE, Port("quadrate", "Quadrate", "linien", var="quadrate"),
      Port("alter", "Alter (0–1)", field=True, var="alterswerte", one="alter")],
     [Setting("regel", "Regel", "choice", "B3/S23", [("B3/S23", "Conway"), ("B36/S23", "HighLife"), ("B3678/S34678", "Tag & Nacht"),
                                                     ("B35678/S5678", "Diamoeba"), ("B2/S", "Samen")])], var="zellpunkte")
def _leben(c):
    g = c.static("zelle", c.n("groesse"))
    f = c.static("leben", f'Life(max(3, int(width) // {g}), max(3, int(height) // {g}), {c.n("dichte")}, rule="{c.option("regel")}")')
    c.line(f"if frame_count % max(1, {c.n('takt')}) == 0:")
    c.line(f"{f}.step()", 1)
    cells = c.var("lebende", f"[(i, k, a) for k, zeile in enumerate({f}.age) for i, a in enumerate(zeile) if a]")
    return {"punkte": f"[((i + 0.5) * {g}, (k + 0.5) * {g}) for i, k, a in {cells}]",
            "quadrate": f"[rect_shape(i * {g}, k * {g}, {g} - 1, {g} - 1) for i, k, a in {cells}]",
            "alter": f"[min(1, a / 30) for i, k, a in {cells}]"}


@sim("teilchenleben", "Particle Life", "Teilchenarten, die einander mögen oder meiden. Daraus werden Zellen, Ketten und Jäger.",
     [fixed("anzahl", "Teilchen", 1000, min=10, max=5000, step=100, int=True), fixed("arten", "Arten", 5, min=1, max=12, step=1, int=True),
      fixed("reichweite", "Reichweite", 70, min=5, max=400, step=5), Port("kraft", "Kraft", default=1, min=0, max=10, step=0.1),
      Port("reibung", "Reibung", default=0.3, min=0, max=1, step=0.05), VORLAUF],
     [O_PUNKTE, Port("art", "Art (0–1)", field=True, var="arten", one="art")], var="teilchen")
def _teilchenleben(c):
    p = _create(c, "teilchenleben", f"ParticleLife({c.n('anzahl')}, width, height, kinds={c.n('arten')}, radius={c.n('reichweite')})",
                {"force": "kraft", "friction": "reibung"})
    _warmup(c, p)
    c.line(f"{p}.step()")
    return {"punkte": f"[(x, y) for x, y, k in {p}]", "art": f"[k / max(1, {c.n('arten')} - 1) for x, y, k in {p}]"}


@sim("urzellen", "Urzellen", "Ein einziges Bewegungsgesetz lässt Sporen zu Zellen heranwachsen (Primordial Particles).",
     [fixed("radius", "Blickweite", 20, min=8, max=200, step=1), fixed("dichte", "Dichte", 2.5, min=0.5, max=8, step=0.1), SCHRITTE,
      fixed("vorlauf", "Vorlauf (Schritte)", 200, min=0, max=5000, step=50, int=True)],
     [O_PUNKTE, Port("nachbarn", "Nachbarn (0–1)", field=True, var="nachbarwerte", one="nachbarn")], var="zellteilchen")
def _urzellen(c):
    p = c.static("urzellen", f"PrimordialParticles(width, height, radius={c.n('radius')}, density={c.n('dichte')})")
    _warmup(c, p)
    c.line(f"{p}.step({c.n('schritte')})")
    return {"punkte": f"[(x, y) for x, y, k in {p}]", "nachbarn": f"[min(1, k / 36) for x, y, k in {p}]"}


@sim("lenia", "Lenia", "Stufenloses Game of Life mit weichen Wesen, die über das Feld gleiten.",
     [fixed("groesse", "Größe der Wesen", 13, min=5, max=40, step=1), SCHRITTE,
      fixed("aufloesung", "Auflösung", 200, min=40, max=600, step=20, int=True), VORLAUF], [O_BILD],
     [Setting("stil", "Stil", "choice", "wesen", [("wesen", "Wesen"), ("zellen", "Zellen"), ("labyrinth", "Labyrinth"),
                                                  ("koralle", "Koralle")])], var="lenia_bild")
def _lenia(c):
    n = c.static("aufloesung", c.n("aufloesung"))
    f = c.static("lenia", f'Lenia({n}, max(40, int({n} * height / width)), "{c.option("stil")}", radius={c.n("groesse")})')
    _warmup(c, f)
    c.line(f"{f}.step({c.n('schritte')})")
    return f"to_image({f}.field())"


@sim("weiche_koerper", "Weiche Körper", "Geleetropfen, die fallen, quetschen und sich stapeln.",
     [fixed("anzahl", "Anzahl", 20, min=1, max=80, step=1, int=True), fixed("groesse", "Größe", 62, min=8, max=500, step=2),
      fixed("formtreue", "Formtreue", 0.02, min=0, max=0.5, step=0.01), VORLAUF], [O_FORMEN], var="koerperformen")
def _weiche_koerper(c):
    w, g = c.static("welt", "SoftBodies(width, height)"), c.static("groesse", c.n("groesse"))
    cols = c.static("spalten", f"max(1, int(width / ({g} * 2.1)))")
    c.static_lines([f"for k in range({c.n('anzahl')}):", f"    r = {g} * random(0.55, 1)",
                    f"    x = (k % {cols} + 0.5) * width / {cols} + random(-12, 12)",
                    f"    {w}.blob(constrain(x, r, width - r), height * 0.6 - k // {cols} * {g} * 2.1, r, stiffness={c.n('formtreue')}, kind=k)"])
    _warmup(c, w)
    c.line(f"{w}.step()")
    return f"[chaikin(k.points, 2, closed=True) for k in {w}.bodies]"


@sim("tuch", "Tuch", "Ein Stoff aus Fäden, der hängt und im Wind weht.",
     [fixed("spalten", "Fäden quer", 24, min=2, max=80, step=1, int=True), fixed("zeilen", "Fäden längs", 20, min=2, max=80, step=1, int=True),
      fixed("abstand", "Abstand", 22, min=2, max=300, step=1), Port("wind", "Wind", default=0.15, min=-3, max=3, step=0.05),
      Port("schwerkraft", "Schwerkraft", default=0.3, min=-3, max=3, step=0.05), VORLAUF], [O_LINIEN],
     [Setting("halt", "Aufgehängt", "choice", "top", [("top", "Ganze Oberkante"), ("corners", "An den Ecken")])], var="faeden")
def _tuch(c):
    w, d = c.static("stoff", "Physics(gravity=(0, 0.3))"), c.static("masche", c.n("abstand"))
    c.static_lines([f'{w}.cloth(width / 2 - ({c.n("spalten")} - 1) * {d} / 2, height / 2 - ({c.n("zeilen")} - 1) * {d} / 2, '
                    f'{c.n("spalten")}, {c.n("zeilen")}, {d}, pin="{c.option("halt")}")'])
    _warmup(c, w)
    c.line(f"{w}.gravity = ({c.n('wind')} * (0.5 + noise(frame_count / 40)), {c.n('schwerkraft')})")
    c.line(f"{w}.step()")
    return f"[[(a, b), (x, y)] for a, b, x, y in {w}.lines]"


@sim("klangsand", "Klangfiguren (Sand)", "Sandkörner sammeln sich auf den ruhigen Linien einer schwingenden Platte (Chladni).",
     [fixed("anzahl", "Körner", 4000, min=10, max=20000, step=500, int=True), fixed("m", "Ton m", 3, min=1, max=20, step=1, int=True),
      fixed("n", "Ton n", 5, min=1, max=20, step=1, int=True), Port("schritte", "Schritte je Bild", default=1, min=0, max=20, step=1, int=True),
      fixed("vorlauf", "Vorlauf (Schritte)", 30, min=0, max=2000, step=10, int=True)], [O_PUNKTE], var="koerner")
def _klangsand(c):
    s = c.static("sand", f"ChladniSand({c.n('anzahl')}, width, height, ({c.n('m')}, {c.n('n')}))")
    _warmup(c, s)
    c.line(f"{s}.step({c.n('schritte')})")
    return f"list({s}.grains)"


_MUSTER = {"korallen": (0.055, 0.062), "punkte": (0.030, 0.062), "labyrinth": (0.029, 0.057), "flecken": (0.014, 0.054)}


@sim("reaktion", "Reaktion & Diffusion", "Muster wie auf Fischen und Raubkatzen, die aus zwei Stoffen entstehen (Turing).",
     [Port("schritte", "Schritte", default=3000, min=100, max=20000, step=500, int=True, fixed=True),
      fixed("aufloesung", "Auflösung", 160, min=30, max=500, step=10, int=True)], [O_BILD],
     [Setting("muster", "Muster", "choice", "korallen", [("korallen", "Korallen"), ("punkte", "Punkte"), ("labyrinth", "Labyrinth"),
                                                         ("flecken", "Flecken")])], own=frozenset(), var="reaktion_bild")
def _reaktion(c):
    feed, kill = _MUSTER[c.option("muster")]
    n = c.static("aufloesung", c.n("aufloesung"))
    field = c.static("feld", f"reaction_diffusion({n}, max(8, int({n} * height / width)), {c.n('schritte')}, {feed}, {kill})")
    c.static_lines([f"{field} = {field} / max(1e-9, {field}.max())"])
    return f"to_image({field})"


ANTEIL = Port("anteil", "Gewachsen (0–1)", default=1, min=0, max=1, step=0.05)
O_ALTER = Port("alter", "Alter (0–1)", field=True, var="alterswerte", one="alter")


@sim("koralle", "Koralle (DLA)", "Teilchen irren umher und bleiben haften. Mit „Zeit“ an „Gewachsen“ wächst sie im Bild.",
     [Port("anzahl", "Teilchen", default=1500, min=10, max=20000, step=100, int=True), Port("schritt", "Astlänge", default=6, min=1, max=100, step=0.5),
      ANTEIL, cx(), cy()], [O_LINIEN, O_ALTER], own=frozenset(), var="aeste")
def _koralle(c):
    tree = c.hoist("koralle", lambda: f"dla({c.n('anzahl')}, [({c.n('cx')}, {c.n('cy')})], {c.n('schritt')})",
                   ["anzahl", "schritt", "cx", "cy"])
    grown = c.var("gewachsen", f"{tree}[:max(1, int(len({tree}) * constrain({c.n('anteil')}, 0, 1)))]")
    return {"linien": f"[[(a, b), (x, y)] for a, b, x, y in {grown}]", "alter": f"[k / len({tree}) for k in range(len({grown}))]"}


@sim("blitz", "Blitz", "Blitz oder Lichtenberg-Figur. Die Zweigstärke macht den Hauptast dicker als die Spitzen.",
     [Port("schritte", "Schritte", default=2500, min=10, max=10000, step=100, int=True),
      Port("eta", "Verzweigung", default=1.8, min=0.3, max=8, step=0.1), Port("feinheit", "Feinheit", default=8, min=3, max=60, step=1), ANTEIL],
     [O_LINIEN, Port("staerke", "Zweigstärke (0–1)", field=True, var="zweigstaerken", one="zweigstaerke")],
     [Setting("form", "Form", "choice", "scheibe", [("scheibe", "Lichtenberg-Scheibe"), ("blitz", "Blitz von oben")])],
     own=frozenset(), var="zweiglinien")
def _blitz(c):
    def make():
        cell, eta, steps = c.n("feinheit"), c.n("eta"), c.n("schritte")
        if c.option("form") == "blitz":
            b = c.var("blitz", f"Lightning(width, height, (width / 2, 0), eta={eta} * 2.3, cell={cell}, pull=(0, 1.5))")
            c.line(f"{b}.grow({steps}, until=lambda x, y: y > height - 2 * {cell})")
        else:
            b = c.var("blitz", f"Lightning(width, height, (width / 2, height / 2), eta={eta}, cell={cell}, "
                               "inside=lambda x, y: dist(x, y, width / 2, height / 2) < 0.46 * min(width, height))")
            c.line(f"{b}.grow({steps})")
        return f"{b}.branches"
    all_ = c.hoist("zweige", make, ["schritte", "eta", "feinheit"])
    top = c.hoist("staerkster", lambda: f"log(1 + max(r for *_, r in {all_}))", ["schritte", "eta", "feinheit"])
    grown = c.var("gewachsen", f"{all_}[:max(1, int(len({all_}) * constrain({c.n('anteil')}, 0, 1)))]")
    return {"linien": f"[[(a, b), (x, y)] for a, b, x, y, _ in {grown}]", "staerke": f"[log(1 + r) / {top} for *_, r in {grown}]"}


# ============================================================================ Shader
def _moves(comp, nid) -> frozenset:
    v = comp.values[nid].get("bewegung", comp.nodes[nid].port("bewegung").default)
    return TIME if (nid, "bewegung") in comp.links or v not in (None, "", 0) else frozenset()


def _phase(c) -> str:
    """Winkel 0 … 2π · Bewegung: bei ganzen Zahlen läuft die Schleife nahtlos."""
    return f"TAU * t * {c.n('bewegung')}" if _moves(c.comp, c.nid) else "0"


def _bewegung(default):
    return Port("bewegung", "Bewegung (Umläufe)", default=default, min=0, max=20, step=1)


@node("shader_muster", "Shader-Muster", "Shader", "Fließende Muster, die die Grafikkarte berechnet. Am Computer einmalig nötig: pip install moderngl.",
      [Port("farbe1", "Farbe 1", "farbe", "#1b1b3a"), Port("farbe2", "Farbe 2", "farbe", "#e0567a"), Port("farbe3", "Farbe 3", "farbe", "#ffd9a0"),
       Port("groesse", "Größe", default=1, min=0.05, max=20, step=0.1), Port("form", "Form", default=0.5, min=0, max=3, step=0.05), _bewegung(1)],
      [O_EBENE], [Setting("muster", "Muster", "choice", "wolken", [(k, v[0]) for k, v in shaders.PATTERNS.items()])], own=_moves)
def _shader_muster(c):
    kind = c.option("muster")
    sh = c.static_text(("muster", kind), f"shader_{kind}", "create_shader(", shaders.pattern(kind), ")")
    c.line(f"shader_image({sh}, groesse={c.n('groesse')}, form={c.n('form')}, zeit={_phase(c)}, farbe_a={c.color('farbe1')}, "
           f"farbe_b={c.color('farbe2')}, farbe_c={c.color('farbe3')})")


@node("shader_effekt", "Shader-Effekt", "Shader", "Verändert alles, was bis dahin gezeichnet ist: glühen, verzerren, spiegeln. Braucht moderngl.",
      [Port("staerke", "Stärke (0–1)", default=0.5, min=0, max=3, step=0.05), Port("groesse", "Größe", default=1, min=0.05, max=20, step=0.1),
       _bewegung(0)], [O_EBENE],
      [Setting("effekt", "Effekt", "choice", "gluehen", [(k, v[0]) for k, v in shaders.EFFECTS.items()])], own=_moves)
def _shader_effekt(c):
    kind = c.option("effekt")
    sh = c.static_text(("effekt", kind), f"effekt_{kind}", "create_shader(", shaders.effect(kind), ")")
    c.line(f"apply_shader({sh}, staerke={c.n('staerke')}, groesse=max(0.01, {c.n('groesse')}), zeit={_phase(c)})")


@node("nachleuchten", "Nachleuchten", "Shader", "Bewegtes zieht Spuren aus früheren Bildern hinter sich her. Wirkt auf alle Ebenen darunter.",
      [Port("bleiben", "Dauer (0–1)", default=0.94, min=0, max=1, step=0.01), Port("drehung", "Drehung (°)", default=0, step=0.5),
       Port("zoom", "Zoom", default=1.01, min=0.5, max=2, step=0.005)], [O_EBENE],
      [Setting("spur", "Spuren", "choice", "hell", [("hell", "Hell auf Dunkel"), ("dunkel", "Dunkel auf Hell")])], own=TIME)
def _nachleuchten(c):
    sh = c.static_text("spur", "spur_shader", "create_shader(", shaders.TRAIL, ")")
    last = c.static("letztes", "[None]")
    stay, turn, zoom = c.n("bleiben"), c.n("drehung"), c.n("zoom")
    c.line(f"if {last}[0] is not None:")
    c.line(f"apply_shader({sh}, iChannel1={last}[0], bleiben={stay}, drehung=radians({turn}), zoom={zoom}, "
           f"hell={int(c.option('spur') == 'hell')})", 1)
    c.line(f"{last}[0] = snapshot(1)")


def _own_time(comp, nid) -> frozenset:
    text = str(comp.values[nid].get("code", shaders.OWN))
    return TIME if any(w in text for w in ("iTime", "iFrame", "iMouse")) else frozenset()


@node("shader_eigen", "Eigener Shader", "Shader", "Eigener GLSL-Code wie auf shadertoy.com. a, b, c, d und farbe1, farbe2 gehen als uniform hinein.",
      [*(Port(k, k, default=0, step=0.1) for k in "abcd"), Port("farbe1", "farbe1", "farbe", "#ff7a59"), Port("farbe2", "farbe2", "farbe", "#1b1b3a"),
       Port("bild", "iChannel1", "bild", optional=True)], [O_EBENE],
      [Setting("code", "GLSL", "code", shaders.OWN),
       Setting("darunter", "Auf das Bild darunter (iChannel0)", "bool", False)], own=_own_time)
def _shader_eigen(c):
    text = c.option("code")
    sh = c.static_text(("eigen", text), "eigener_shader", "create_shader(", text, ")")
    args = ", ".join([*(f"{k}={c.n(k)}" for k in "abcd"), f"farbe1={c.color('farbe1')}", f"farbe2={c.color('farbe2')}"])
    if c.linked("bild"):
        args += f", iChannel1={c.list('bild')}"
    c.line(f"{'apply_shader' if c.option('darunter') else 'shader_image'}({sh}, {args})")
