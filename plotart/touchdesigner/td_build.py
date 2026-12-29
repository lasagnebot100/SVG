# plotart → TouchDesigner: baut den Baustein „plotart“ samt Innenleben.
#
# In TouchDesigner im Menü Dialogs den Textport öffnen (oder F4) und die Zeile einfügen, die plotart anzeigt.
# Ein zweiter Aufruf erneuert nur das Programm im Baustein; Kabel und Einstellungen bleiben.
# Gebaut nach der Dokumentation von Derivative und an einer Nachbildung geprüft.
# Klappt ein Schritt nicht, geht es mit dem nächsten weiter, und der Textport nennt ihn.

import td

PORT = 8765
CORE = ""
# "core" is the module with the logic; me_or() wakes it up again after a project was loaded
HEAD = "def core():\n    m = mod('core')\n    m.me_or(parent())\n    return m\n\n"
CALLBACKS = {
    "cb_ws": HEAD + "def onConnect(dat):\n    core().on_connect()\n\n"
                    "def onDisconnect(dat):\n    core().on_disconnect()\n\n"
                    "def onReceiveText(dat, rowIndex, message):\n    core().on_text(message)\n\n"
                    "def onReceiveBinary(dat, contents):\n    core().on_binary(contents)\n\n"
                    "def onReceivePing(dat, contents):\n    dat.sendPong(contents)\n\n"
                    "def onReceivePong(dat, contents):\n    return\n\n"
                    "def onMonitorMessage(dat, message):\n    return\n",
    **{f"cb_{part}": HEAD + f"def onCook(scriptOp):\n    core().cook_{part}(scriptOp)\n"
       for part in ("picture", "values", "lines", "mesh")},
}
WATCH_PARS = HEAD + "def onValueChange(par, *rest):\n    core().on_value(par)\n\n" \
                    "def onPulse(par):\n    core().on_pulse(par)\n"
WATCH_FRAMES = HEAD + "def onStart():\n    mod('core').start(parent())\n\n" \
                      "def onFrameStart(*rest):\n    core().tick()\n"

# (type, name, x, y, {parameter: value})
NODES = [
    ("textDAT", "core", 0, 400, {}),
    ("websocketDAT", "ws", 0, 200, {"active": False, "callbacks": "cb_ws"}),
    ("scriptTOP", "picture", 300, 200, {"callbacks": "cb_picture"}),
    ("scriptCHOP", "values", 300, 50, {"callbacks": "cb_values"}),
    ("scriptSOP", "lines", 300, -100, {"callbacks": "cb_lines"}),
    ("scriptSOP", "mesh", 300, -250, {"callbacks": "cb_mesh"}),
    ("outTOP", "out1_bild", 600, 200, {}),
    ("outCHOP", "out2_werte", 600, 50, {}),
    ("outSOP", "out3_linien", 600, -100, {}),
    ("outSOP", "out4_koerper", 600, -250, {}),
    ("inTOP", "in_picture", 0, -400, {}),
    ("resolutionTOP", "small", 200, -400, {"outputresolution": "limit", "resolutionw": 512, "resolutionh": 512}),
    ("inCHOP", "in_values", 0, -550, {}),
    ("parameterexecuteDAT", "watch_pars", 0, 600, {"op": "..", "pars": "*", "custom": True, "builtin": False,
                                                   "valuechange": True, "onpulse": True}),
    ("executeDAT", "watch_frames", 200, 600, {"start": True, "framestart": True}),
]
WIRES = [("picture", "out1_bild"), ("values", "out2_werte"), ("lines", "out3_linien"), ("mesh", "out4_koerper"),
         ("in_picture", "small")]

# (page, kind, name, label, default, (smallest, largest) or menu)
PARS = [
    ("Verbindung", "Toggle", "Active", "Verbinden", True, None),
    ("Verbindung", "Str", "Status", "Zustand", "", None),
    ("Verbindung", "Str", "Address", "Adresse", "127.0.0.1", None),
    ("Verbindung", "Int", "Port", "Port", PORT, (1, 65535)),
    ("Verbindung", "Str", "Token", "Zugangs-Token", "", None),
    ("Verbindung", "Pulse", "Reconnect", "Neu verbinden", None, None),
    ("Empfang", "Toggle", "Image", "Bild", True, None),
    ("Empfang", "Int", "Width", "Bildbreite", 1024, (64, 1280)),
    ("Empfang", "Menu", "Format", "Format", "png", (("png", "PNG (mit Transparenz)"), ("jpeg", "JPEG (schneller)"))),
    ("Empfang", "Float", "Fps", "Höchstens Bilder je Sekunde", 30.0, (1, 60)),
    ("Empfang", "Toggle", "Lines", "Linien", False, None),
    ("Empfang", "Toggle", "Bodies", "Körper", False, None),
    ("Empfang", "Float", "Scale", "Größe der Geometrie", 1.0, (0.1, 10)),
    ("Empfang", "Float", "Spread", "Linien in die Tiefe ziehen", 0.0, (0, 3)),
    ("Empfang", "Int", "Maxpoints", "Höchstens Punkte", 20000, (1000, 200000)),
    ("Senden", "Toggle", "Sendpicture", "Bild an plotart senden", False, None),
    ("Senden", "Float", "Sendfps", "Bilder je Sekunde", 10.0, (1, 30)),
    ("Skizze", "Toggle", "Play", "Abspielen", True, None),
    ("Skizze", "Int", "Seed", "Seed", 1, (1, 1000)),
    ("Skizze", "Pulse", "Random", "Zufälliger Seed", None, None),
]


def build_plotart(where):
    problems = []

    def attempt(what, fn):
        try:
            return fn()
        except Exception as exc:
            problems.append(f"{what}: {exc}")
            return None

    comp = where.op("plotart")
    fresh = comp is None
    if fresh:
        comp = where.create(td.baseCOMP, "plotart")
        attempt("Lage", lambda: (setattr(comp, "nodeX", 0), setattr(comp, "nodeY", 0)))
    for page_name, kind, name, label, default, extra in PARS:
        if getattr(comp.par, name, None) is None:
            attempt(f"Einstellung {name}", lambda: add_par(comp, page_name, kind, name, label, default, extra))
    for kind, name, x, y, pars in NODES:
        o = comp.op(name)
        if o is not None:
            continue
        o = attempt(f"Baustein {name}", lambda: comp.create(getattr(td, kind), name, initialize=False))
        if o is None:
            continue
        attempt(f"Lage {name}", lambda: (setattr(o, "nodeX", x), setattr(o, "nodeY", y)))
    for name, text in [("core", CORE), ("watch_pars", WATCH_PARS), ("watch_frames", WATCH_FRAMES), *CALLBACKS.items()]:
        dat = comp.op(name) or attempt(f"Baustein {name}", lambda: comp.create(td.textDAT, name))
        if dat is not None:
            attempt(f"Text {name}", lambda: setattr(dat, "text", text))
    for i, name in enumerate(CALLBACKS):
        attempt(f"Lage {name}", lambda: (setattr(comp.op(name), "nodeX", 900), setattr(comp.op(name), "nodeY", 200 - i * 150)))
    if fresh:
        for kind, name, x, y, pars in NODES:
            o = comp.op(name)
            for key, v in pars.items():
                if o is not None:
                    attempt(f"{name}.{key}", lambda: setattr(o.par, key, v))
        for a, b in WIRES:
            attempt(f"Kabel {a} → {b}", lambda: comp.op(a).outputConnectors[0].connect(comp.op(b)))
    attempt("Start", lambda: comp.op("core").module.start(comp))
    print("plotart: Baustein " + ("angelegt" if fresh else "erneuert") + " unter " + str(getattr(comp, "path", "?")))
    for p in problems:
        print("  Nicht geklappt: " + p)
    if problems:
        print("  Bitte diese Zeilen an plotart weitergeben, dann lässt es sich beheben.")
    return comp


def add_par(comp, page_name, kind, name, label, default, extra):
    page = next((p for p in comp.customPages if p.name == page_name), None) or comp.appendCustomPage(page_name)
    par = getattr(page, "append" + kind)(name, label=label)[0]
    if kind == "Menu":
        par.menuNames, par.menuLabels = [k for k, _ in extra], [text for _, text in extra]
    elif extra:
        par.normMin, par.normMax = extra
        par.min, par.clampMin = extra[0], True
    if name == "Status":
        par.readOnly = True
    if default is not None:
        par.default = default
        par.val = default


build_plotart(td.op("/project1") or td.op("/"))
