"""Folders with everything a program needs to talk to plotart: plugin, script, patch or project.

    write("figma", "output", 8765, key)   → output/plotart-figma/

The texts lie in templates/<program>/. __PORT__ and the like are replaced while writing. A file that
somebody changed is never overwritten: the folder remembers what plotart wrote (.plotart.json).
"""
from __future__ import annotations

import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from .. import __version__

TEMPLATES = Path(__file__).parent / "templates"
OSC_IN = 9000                                         # plotart listens here
OSC_LIVE, OSC_MAX = 9001, 9002                        # Ableton Live and Max listen here
_REMEMBER = ".plotart.json"


class KitError(Exception):
    pass


# key → name, what it is good for, needs (None, "osc": values over UDP, "leds"), steps
KITS = {
    "figma": {
        "name": "Figma", "what": "Zeichnung als Vektoren einsetzen, Änderungen zurückholen",
        "steps": ["Figma als Desktop-App öffnen (im Browser lassen sich eigene Plugins nicht laden) und eine Datei öffnen.",
                  "Plugins > Development > Import plugin from manifest … und manifest.json aus dem Ordner wählen.",
                  "Plugins > Development > plotart starten, dann „Zeichnung einsetzen“."]},
    "ableton": {
        "name": "Ableton Live", "what": "Pegel, Tempo und Makros steuern das Bild, die Skizze steuert Clips und Regler", "needs": "osc",
        "steps": ["Den Ordner „plotart“ in die User Library kopieren, dort in „Remote Scripts“ (fehlt er, anlegen). "
                  "Windows: Dokumente\\Ableton\\User Library, Mac: Musik/Ableton/User Library.",
                  "Live neu starten, in den Einstellungen „Link, Tempo & MIDI“ öffnen und als Bedienoberfläche „plotart“ wählen. "
                  "Eingang und Ausgang bleiben auf „Keine“.",
                  "Beispiel 221 öffnen und „Interaktiv“ einschalten. Ein Makro mit dem Namen „plotart Ringe“ bewegt den Regler „Ringe“."]},
    "max": {
        "name": "Max/MSP", "what": "Regler, Pegel und Noten in beide Richtungen", "needs": "osc",
        "steps": ["plotart.maxpat in Max öffnen.",
                  "Die Drehregler bewegen die ersten vier Regler der Skizze, das Mikrofon schickt den Pegel.",
                  "Was die Skizze mit osc_send(\"/max/note\", 60) schickt, spielt Max als MIDI-Note."]},
    "unity": {
        "name": "Unity", "what": "Bild, 3D-Körper und Regler live in der Szene",
        "steps": ["Den Ordner „plotart“ in Unity auf „Assets“ ziehen.",
                  "Ein Quad anlegen, die Komponente „Plotart Live“ hinzufügen und auf Play drücken. Für 3D-Körper „Bodies“ "
                  "einschalten und ein Material mit dem Shader plotart/Farben nehmen.",
                  "Die Regler der Skizze stehen im Inspector, ebenso die Knöpfe zum Behalten als Asset."]},
    "unreal": {
        "name": "Unreal Engine", "what": "Bild und 3D-Körper als Assets holen, per Menü oder Python", "needs": "osc",
        "steps": ["Unter Edit > Plugins das „Python Editor Script Plugin“ einschalten.",
                  "Beide .py-Dateien in den Ordner Content/Python des Projekts kopieren und Unreal neu starten.",
                  "Im Menü Tools unter „plotart“ das Bild oder die 3D-Körper holen."]},
    "godot": {
        "name": "Godot", "what": "Bild, 3D-Körper und Regler live, als fertiges Projekt",
        "steps": ["Godot 4 öffnen, „Importieren“ wählen und project.godot aus dem Ordner nehmen.",
                  "Mit F5 starten: Bild, Körper und Regler der offenen Skizze erscheinen.",
                  "Für ein eigenes Projekt genügt die Datei plotart.gd."]},
    "vscode": {
        "name": "VS Code", "what": "Skizzen dort schreiben, Vorschau und Regler daneben",
        "steps": ["In VS Code Strg+Umschalt+P drücken und „Extensions: Install from VSIX“ wählen, dann plotart.vsix.",
                  "Eine Skizze (.py) öffnen und Strg+Alt+P drücken (Mac: Cmd+Alt+P).",
                  "Die Skizze läuft beim Tippen mit. plotart startet von selbst, wenn es noch nicht läuft."]},
    "arduino": {
        "name": "Arduino und ESP32", "what": "LED-Streifen und Sensoren, über USB oder WLAN", "needs": "leds",
        "steps": ["In der Arduino IDE die Bibliothek „Adafruit NeoPixel“ installieren.",
                  "plotart_usb.ino öffnen (für den ESP32 mit WLAN plotart_wlan.ino und oben die drei Angaben eintragen) und hochladen.",
                  "Unten bei „LED-Streifen“ den Anschluss eintragen und Beispiel 222 öffnen."]},
}


def catalog() -> list[dict]:
    return [{"key": k, "name": v["name"], "what": v["what"], "needs": v.get("needs"), "steps": v["steps"]}
            for k, v in KITS.items()]


def files_for(program: str, port: int, key: str) -> dict[str, bytes]:
    """Path inside the folder → content."""
    if program not in KITS:
        raise KitError(f"„{program}“ gibt es nicht. Möglich: {', '.join(KITS)}")
    fill = {"__PORT__": str(port), "__KEY__": key, "__OSC_IN__": str(OSC_IN), "__OSC_OUT__": str(OSC_LIVE),
            "__VERSION__": __version__, "__PYTHON__": json.dumps(sys.executable)}
    out = {}
    base = TEMPLATES / program
    for path in sorted(base.rglob("*")) if base.exists() else []:
        if path.is_dir() or "__pycache__" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        for k, v in fill.items():
            text = text.replace(k, v)
        out[path.relative_to(base).as_posix()] = text.encode("utf-8")
    if program == "vscode":
        return {"plotart.vsix": vsix(out)}
    if program == "max":
        return {"plotart.maxpat": max_patch().encode("utf-8")}
    return out


def write(program: str, out_dir, port: int, key: str) -> dict:
    """→ {"folder", "steps", "kept": files somebody changed, they stay as they are}."""
    files = files_for(program, port, key)
    folder = Path(out_dir).resolve() / f"plotart-{program}"
    memory = folder / _REMEMBER
    try:
        known = json.loads(memory.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        known = {}
    kept = []
    for name, data in files.items():
        target = folder / name
        if target.exists():
            old = hashlib.sha256(target.read_bytes()).hexdigest()
            if old != hashlib.sha256(data).hexdigest() and old != known.get(name):
                kept.append(name)
                continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        known[name] = hashlib.sha256(data).hexdigest()
    memory.write_text(json.dumps(known, indent=1), encoding="utf-8")
    return {"program": program, "name": KITS[program]["name"], "folder": str(folder), "kept": kept,
            "steps": KITS[program]["steps"], "files": sorted(files)}


# --------------------------------------------------------------------- VS Code: a .vsix is a zip with a manifest
def vsix(files: dict[str, bytes]) -> bytes:
    info = json.loads(files["package.json"])
    manifest = f"""<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">
  <Metadata>
    <Identity Language="en-US" Id="{escape(info['name'])}" Version="{escape(info['version'])}" Publisher="{escape(info['publisher'])}"/>
    <DisplayName>{escape(info['displayName'])}</DisplayName>
    <Description xml:space="preserve">{escape(info['description'])}</Description>
    <Categories>Other</Categories>
    <Properties>
      <Property Id="Microsoft.VisualStudio.Code.Engine" Value="{escape(info['engines']['vscode'])}"/>
      <Property Id="Microsoft.VisualStudio.Code.ExtensionKind" Value="workspace"/>
    </Properties>
  </Metadata>
  <Installation><InstallationTarget Id="Microsoft.VisualStudio.Code"/></Installation>
  <Dependencies/>
  <Assets><Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/></Assets>
</PackageManifest>
"""
    types = ('<?xml version="1.0" encoding="utf-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
             + "".join(f'<Default Extension="{e}" ContentType="{t}"/>' for e, t in (
                 ("json", "application/json"), ("js", "application/javascript"), ("css", "text/css"),
                 ("vsixmanifest", "text/xml"))) + "</Types>\n")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in [("extension.vsixmanifest", manifest.encode()), ("[Content_Types].xml", types.encode()),
                           *(("extension/" + n, d) for n, d in files.items())]:
            z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)     # same input, same file
    return buf.getvalue()


# --------------------------------------------------------------------- Max: a patch is JSON
def max_patch() -> str:
    boxes, lines = [], []

    def box(kind: str, text: str, x: int, y: int, w: int = 0, ins: int = 1, outs: int = 1, h: int = 22, **more) -> str:
        b = {"id": f"obj-{len(boxes) + 1}", "maxclass": kind, "numinlets": ins, "numoutlets": outs,
             "outlettype": [""] * outs, "patching_rect": [x, y, w or max(40, len(text) * 7 + 12), h], **more}
        if text:
            b["text"] = text
        boxes.append({"box": b})
        return b["id"]

    def link(a: str, b: str, out: int = 0, into: int = 0):
        lines.append({"patchline": {"source": [a, out], "destination": [b, into]}})

    box("comment", "plotart und Max. In plotart unter Verbinden den Empfang auf 9000 und das Senden an 127.0.0.1:9002 einschalten.", 30, 20, 760, outs=0)
    box("comment", "Regler 1 bis 4 der Skizze. Statt der Nummer geht auch der Name: /regler/Ringe", 30, 60, 560, outs=0)
    send = box("newobj", f"udpsend 127.0.0.1 {OSC_IN}", 30, 290, outs=0)
    for i in range(4):
        dial = box("dial", "", 30 + i * 140, 90, 40, h=40, parameter_enable=0)
        scale = box("newobj", "scale 0 127 0. 1.", 30 + i * 140, 150, 110, ins=6)
        name = box("newobj", f"prepend /regler/{i + 1}", 30 + i * 140, 200, 125)
        link(dial, scale)
        link(scale, name)
        link(name, send)
    box("comment", "Pegel vom Mikrofon. In der Skizze: osc(\"/max/pegel\")", 620, 60, 330, outs=0)
    adc = box("ezadc~", "", 620, 90, 45, outs=2, h=45)
    peak = box("newobj", "peakamp~ 33", 620, 150, ins=2)
    level = box("newobj", "prepend /max/pegel", 620, 200)
    link(adc, peak)
    link(peak, level)
    link(level, send)
    box("comment", "Von plotart. In der Skizze: osc_send(\"/max/note\", 60) oder osc_send(\"/max/wert\", 0.5)", 30, 350, 620, outs=0)
    recv = box("newobj", f"udpreceive {OSC_MAX}", 30, 380)
    route = box("newobj", "route /max/note /max/wert", 30, 420, outs=3)
    make = box("newobj", "makenote 100 250", 30, 470, ins=3, outs=2)
    note = box("newobj", "noteout", 30, 520, ins=3, outs=0)
    value = box("flonum", "", 220, 470, 70, outs=2)
    link(recv, route)
    link(route, make)
    link(make, note)
    link(make, note, 1, 1)
    link(route, value, 1)
    return json.dumps({"patcher": {
        "fileversion": 1, "appversion": {"major": 8, "minor": 5, "revision": 0, "architecture": "x64", "modernui": 1},
        "classnamespace": "box", "rect": [80, 100, 1000, 620], "boxes": boxes, "lines": lines}}, ensure_ascii=False, indent=1) + "\n"
