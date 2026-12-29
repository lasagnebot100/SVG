# plotart → TouchDesigner: das Innenleben des Bausteins „plotart“ (Text DAT „core“).
#
# Läuft in TouchDesigner und braucht dort nichts Zusätzliches: Das Bild kommt fertig gerendert
# über die WebSocket-Verbindung (siehe docs/live-verbindung.md im plotart-Ordner).
# Diese Datei wird von plotart geschrieben. Eigene Ideen bitte in eigene DATs.

import json
import time

COMP = None                       # the Base COMP, set by start()
S = {}                            # state: connected, sketch, picture, lines, mesh, values, names, known …


def start(comp):
    """After building or loading: remember the COMP, forget the old connection."""
    global COMP
    COMP = comp
    S.clear()
    S.update(connected=False, sketch=None, picture=None, type=".png", lines=None, mesh=None, frame={},
             osc={}, names={}, known={}, sent={}, retry=0.0, last_picture=0.0)
    apply_address()


def me_or(comp):
    if COMP is None:
        start(comp)
    return COMP


def node(name):
    return COMP.op(name)


def value(name, default=None):
    par = getattr(COMP.par, name, None)
    return default if par is None else par.eval()


def note(text):
    par = getattr(COMP.par, "Status", None)
    if par is not None and par.eval() != text:
        S["known"]["Status"] = text
        par.val = text


# ------------------------------------------------------------------ connection
def apply_address():
    ws = node("ws")
    ws.par.active = False
    S["connected"] = False
    ws.par.netaddress = value("Address", "127.0.0.1")
    ws.par.port = value("Port", 8765)
    S["retry"] = time.time() + 0.2                    # tick() switches it on again
    note("verbinde …" if value("Active", True) else "aus")


def send(message):
    if S.get("connected"):
        node("ws").sendText(json.dumps(message))


def hello():
    want = [kind for kind, par in (("image", "Image"), ("lines", "Lines"), ("mesh", "Bodies")) if value(par, False)]
    send({"type": "hello", "name": "touchdesigner", "token": value("Token", ""), "want": want + ["osc"],
          "format": str(value("Format", "png")), "width": int(value("Width", 1024)), "fps": float(value("Fps", 30))})


def on_connect():
    S["connected"] = True
    S["sent"] = {}
    note("verbunden")
    hello()


def on_disconnect():
    S["connected"] = False
    S["retry"] = time.time() + 3
    note("nicht verbunden, läuft plotart?" if value("Active", True) else "aus")
    refresh("values")


def on_text(text):
    m = json.loads(text)
    kind = m.get("type")
    if kind == "sketch":
        S["sketch"] = m
        build_sliders(m)
    elif kind == "param":
        show_slider(m.get("name"), m.get("value"))
    elif kind == "frame":
        S["frame"] = m
        refresh("values")
    elif kind == "osc":
        S["osc"][m["address"]] = m["values"]
        refresh("values")
    elif kind in ("lines", "mesh"):
        S[kind] = m
        refresh(kind)
    elif kind == "error":
        note("Skizze: " + m["message"] if m.get("message") else "verbunden")


def on_binary(data):
    S["picture"] = bytes(data)
    S["type"] = ".jpg" if S["picture"][:2] == b"\xff\xd8" else ".png"
    refresh("picture")


def refresh(name):
    target = node(name)
    if target is not None:
        target.cook(force=True)


# ------------------------------------------------------------------ sliders of the sketch → custom parameters
UMLAUTS = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "é": "e", "è": "e", "à": "a"}


def par_name(name, taken):
    """TouchDesigner allows one capital letter, then only small letters and digits."""
    plain = "".join(UMLAUTS.get(c, c) for c in str(name).lower())
    plain = "".join(c for c in plain if c.isascii() and c.isalnum()).lstrip("0123456789") or "regler"
    base = plain = plain.capitalize()
    n = 0
    while plain in taken:
        n += 1
        plain = base + "abcdefghijklmnopqrstuvwxyz"[(n - 1) % 26] * (1 + (n - 1) // 26)
    return plain


def build_sliders(sketch):
    specs = sketch.get("params") or []
    shape = [[p.get(k) for k in ("name", "kind", "min", "max", "choices")] for p in specs]
    if shape != S.get("shape"):
        old = COMP.fetch("plotart_sliders", [], search=False)       # remembered in the project file
        for par in list(COMP.customPars):
            if par.name in old:
                par.destroy()
        S["shape"], S["names"] = shape, {}
        page = next((p for p in COMP.customPages if p.name == "Skizze"), None) or COMP.appendCustomPage("Skizze")
        taken = {p.name for p in COMP.customPars}
        for p in specs:
            name = par_name(p["name"], taken)
            taken.add(name)
            S["names"][p["name"]] = name
            add_slider(page, name, p)
        COMP.store("plotart_sliders", list(S["names"].values()))
    for p in specs:
        show_slider(p["name"], p.get("value"))
    show("Seed", int(sketch.get("seed") or 1))
    show("Play", bool(sketch.get("playing")))


def add_slider(page, name, p):
    label, kind = p.get("label") or p["name"], p.get("kind")
    if kind in ("int", "float"):
        par = (page.appendInt if kind == "int" else page.appendFloat)(name, label=label)[0]
        if p.get("min") is not None and p.get("max") is not None:
            par.normMin = par.min = p["min"]
            par.normMax = par.max = p["max"]
            par.clampMin = par.clampMax = True
    elif kind == "bool":
        page.appendToggle(name, label=label)
    elif kind == "choice":
        par = page.appendMenu(name, label=label)[0]
        par.menuNames = [str(c[0]) for c in p["choices"]]
        par.menuLabels = [str(c[1]) for c in p["choices"]]
    else:
        page.appendStr(name, label=label)


def show(name, v):
    """Sets a parameter without sending the value back to plotart."""
    par = getattr(COMP.par, name, None)
    if par is None:
        return
    S["known"][name] = v
    par.val = v


def show_slider(name, v):
    if name in S["names"]:
        p = next(p for p in S["sketch"]["params"] if p["name"] == name)
        show(S["names"][name], str(v) if p["kind"] in ("choice", "str", "color") else v)


SETUP = ("Image", "Lines", "Bodies", "Format", "Width", "Fps")


def on_value(par):
    v, name = par.eval(), par.name
    if S["known"].get(name, S) == v:                  # set by show()
        return
    S["known"][name] = v
    if name in ("Address", "Port", "Token", "Active"):
        apply_address()
    elif name in SETUP:
        hello()
    elif name == "Seed":
        send({"type": "seed", "value": int(v)})
    elif name == "Play":
        send({"type": "play" if v else "pause"})
    else:
        original = next((o for o, n in S["names"].items() if n == name), None)
        if original is not None:
            send({"type": "param", "name": original, "value": v})


def on_pulse(par):
    if par.name == "Random":
        send({"type": "random"})
    elif par.name == "Reconnect":
        apply_address()


# ------------------------------------------------------------------ every frame: connection, values, picture
def tick():
    now = time.time()
    if not S["connected"]:
        if value("Active", True) and now >= S["retry"]:
            ws = node("ws")
            if ws.par.active.eval():                  # the last attempt failed: off now, on again right after
                ws.par.active = False
                S["retry"] = now + 0.2
            else:
                ws.par.active = True
                S["retry"] = now + 5
        return
    source = node("in_values")
    if source is not None and source.numChans:
        changed = {}
        for c in source.chans():
            v = round(float(c.eval()), 5)
            if S["sent"].get(c.name) != v:
                S["sent"][c.name] = v
                changed["/td/" + c.name.lstrip("/")] = v
        if changed:
            send({"type": "values", "values": changed})
    picture = node("in_picture")
    if value("Sendpicture", False) and picture is not None and picture.inputs \
            and now - S["last_picture"] >= 1 / max(0.1, float(value("Sendfps", 10))):
        S["last_picture"] = now
        node("ws").sendBinary(bytes(node("small").saveByteArray(".jpg", quality=0.85)))


# ------------------------------------------------------------------ what the Script operators show
def cook_picture(script):
    if S.get("picture"):
        if not script.loadByteArray(S["type"], S["picture"]):
            script.addWarning("Das Bild von plotart ließ sich nicht lesen")


def cook_values(script):
    script.clear()
    script.numSamples = 1
    f, sketch = S.get("frame") or {}, S.get("sketch") or {}
    rows = [("connected", 1 if S.get("connected") else 0), ("seed", sketch.get("seed") or 0),
            ("frame", f.get("index") or 0), ("bpm", f.get("bpm") or 0), ("beat", f.get("beat") or 0)]
    for address, values in sorted(S.get("osc", {}).items()):
        name = address.lstrip("/")
        rows += [(name if len(values) == 1 else name + str(i + 1), v) for i, v in enumerate(values)]
    for name, v in rows:
        if isinstance(v, (int, float)):
            script.appendChan(name)[0] = float(v)


def cook_lines(script):
    script.clear()
    m = S.get("lines")
    if not m or not value("Lines", False):
        return
    scale, spread, limit = float(value("Scale", 1)), float(value("Spread", 0)), int(value("Maxpoints", 20000))
    script.pointAttribs.create("Cd")
    pts, colors, n, k = m["points"], m["colors"], len(m["counts"]), 0
    for i, count in enumerate(m["counts"]):
        if k + count > limit:
            script.addWarning("Nicht alle Linien passen hinein, siehe „Höchstens Punkte“")
            break
        z = (i / (n - 1) - 0.5) * spread * scale if n > 1 else 0.0
        poly = script.appendPoly(count, closed=False, addPoints=True)
        cd = tuple(colors[i * 4:i * 4 + 4])
        for j in range(count):
            p = poly[j].point
            q = (k + j) * 3
            p.P = (pts[q] * scale, pts[q + 1] * scale, z)
            p.Cd = cd
        k += count


def cook_mesh(script):
    script.clear()
    m = S.get("mesh")
    if not m or not value("Bodies", False):
        return
    scale, limit = float(value("Scale", 1)), int(value("Maxpoints", 20000))
    script.pointAttribs.create("N")
    script.pointAttribs.create("Cd")
    v, nor, col = m["vertices"], m["normals"], m["colors"]
    total = len(v) // 3
    if total > limit:
        script.addWarning("Nicht alle Flächen passen hinein, siehe „Höchstens Punkte“")
    for t in range(0, min(total, limit) - 2, 3):
        poly = script.appendPoly(3, closed=True, addPoints=True)
        for j in range(3):
            p, i = poly[j].point, t + j
            p.P = (v[i * 3] * scale, v[i * 3 + 1] * scale, v[i * 3 + 2] * scale)
            p.N = tuple(nor[i * 3:i * 3 + 3])
            p.Cd = tuple(col[i * 4:i * 4 + 4])
