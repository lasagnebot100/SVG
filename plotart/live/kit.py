"""Ready-made folders for the programs plotart connects to.

    write_kit("cables", "output")          → output/plotart-cables/        five patches and the ops
    write_kit("touchdesigner", "output")   → output/plotart-touchdesigner/ one script that builds the network

Files a person has probably worked on (the patches) are never overwritten.
"""
from __future__ import annotations

import json
import shutil
import textwrap
import uuid
from pathlib import Path

PROGRAMS = ("cables", "touchdesigner")
CABLES_OPS = Path(__file__).parent.parent / "cables" / "ops"
_SPACE = uuid.UUID("6f1c1c0a-6d0f-4f6a-9d6b-3d1f0c5a7e10")

# ops that come with cables: short name → (name, id), from cables 0.9.0
CORE_OPS = {
    "MainLoop": ("Ops.Gl.MainLoop_v2", "f1029550-d877-42da-9b1e-63a5163a0350"),
    "Sequence": ("Ops.Trigger.Sequence", "a466bc1f-06e9-4595-8849-bffb9fe22f99"),
    "ClearColor": ("Ops.Gl.ClearColor", "19b441eb-9f63-4f35-ba08-b87841517c4d"),
    "Fullscreen": ("Ops.Gl.Meshes.FullscreenRectangle_v2", "fb70721a-eac2-4ff5-a5a2-5c59e2393972"),
    "RenderToTexture": ("Ops.Gl.RenderToTexture_v3", "41eec5c7-c480-477a-be81-04c3efac8357"),
    "Spline": ("Ops.Gl.Meshes.SimpleSpline_v2", "b9cca0c1-17ac-466a-96ed-bb3916433e6f"),
    "Material": ("Ops.Gl.Shader.BasicMaterial_v3", "ec55d252-3843-41b1-b731-0482dbd9e72b"),
    "Light": ("Ops.Gl.Phong.PointLight_v5", "54e5d3f5-e3f4-4381-990d-d5e32b9a2d39"),
    "Lambert": ("Ops.Gl.Phong.LambertMaterial_v2", "d69316f1-bde9-4645-8280-c635a8982e0d"),
    "RenderGeometry": ("Ops.Gl.RenderGeometry_v2", "0a9bdb39-8250-460e-8d99-50fe6825d956"),
    "Timer": ("Ops.Anim.Timer_v2", "aac7f721-208f-411a-adb3-79adae2e471a"),
    "LFO": ("Ops.Anim.LFO_v3", "5bdbe26b-dea3-4266-850c-1b66ed29936e"),
    "Orbit": ("Ops.Graphics.OrbitControls_v3", "0655b098-d2a8-4ce2-a0b9-ecb2c78f873a"),
    "DepthTest": ("Ops.Graphics.DepthTest", "3996ed5d-8143-4bec-9cfd-c1b193a295af"),
    "Transform": ("Ops.Graphics.Transform", "650baeb1-db2d-4781-9af6-ab4e9d4277be"),
    "Torus": ("Ops.Gl.Meshes.Torus_v3", "bfe60760-6cf6-43d0-96da-b4848c2b146a"),
    "Mouse": ("Ops.Devices.Mouse.Mouse_v4", "c86eb411-a996-47cd-a149-264903dc408c"),
    "Comment": ("Ops.Ui.Comment_v2", "93492eeb-bf35-4a62-98f7-d85b0b79bfe5"),
}


class Patch:
    """Writes a cables project file (.cables is JSON: ops with their ports, links at the output ports)."""

    def __init__(self, name: str):
        self.name, self.ops = name, []

    def _id(self, key: str) -> str:
        return str(uuid.uuid5(_SPACE, f"{self.name}/{key}"))

    def op(self, kind: str, x: int, y: int, title: str = "", **values) -> dict:
        """Port names with blanks are written with "_": Line_Strip=False. Colours must be given: cables starts with random ones."""
        if kind.startswith("Plotart"):
            name = "Ops.Local." + kind
            op_id = json.loads((CABLES_OPS / name / f"{name}.json").read_text(encoding="utf-8"))["id"]
        else:
            name, op_id = CORE_OPS[kind]
        ui = {"translate": {"x": x, "y": y}}
        if title:
            ui["extendTitle"] = title
        o = {"opId": op_id, "objName": name, "id": self._id(str(len(self.ops))), "attribs": {}, "uiAttribs": ui,
             "portsIn": [{"name": k.replace("_", " "), "value": v} for k, v in values.items()], "portsOut": []}
        self.ops.append(o)
        return o

    def note(self, x: int, y: int, title: str, text: str):
        text = "\n".join(textwrap.fill(line, 62) for line in text.splitlines())      # cables does not wrap
        o = self.op("Comment", x, y)
        o["uiAttribs"].update(comment_title=title, comment_text=text)
        o["portsIn"] = [{"name": "title", "value": title}, {"name": "text", "value": text}]

    def link(self, a: dict, out: str, b: dict, into: str):
        port = next((p for p in a["portsOut"] if p["name"] == out), None)
        if port is None:
            port = {"name": out, "links": []}
            a["portsOut"].append(port)
        port["links"].append({"portIn": into, "portOut": out, "objIn": b["id"], "objOut": a["id"]})

    def json(self) -> str:
        pid = self._id("project").replace("-", "")[:24]
        when = "2026-12-29T00:00:00.000Z"
        doc = {"_id": pid, "shortId": pid[:6], "name": self.name, "description": "", "userId": "", "cachedUsername": "",
               "created": when, "updated": when, "visibility": "private", "ops": self.ops,
               "settings": {"licence": "none"}, "userList": [], "teams": [], "log": []}
        return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def cables_patches(port: int = 8765) -> dict[str, str]:
    """File name → content. Each patch shows one thing and stands on its own."""
    url = f"ws://127.0.0.1:{port}"
    out = {}

    p = Patch("1 Bild")
    p.note(-240, -380, "1 · Das Bild deiner Skizze",
           "plotart starten, im Studio eine Skizze öffnen: Ihr Bild erscheint hier als Textur.\n"
           "\"Texture\" passt an jeden Baustein, der eine Textur annimmt.")
    loop, live = p.op("MainLoop", 0, 0), p.op("PlotartLive", 200, 0, Address=url)
    clear, full = p.op("ClearColor", 0, 100, r=0.08, g=0.08, b=0.09, a=1), p.op("Fullscreen", 0, 200, Scale="Fit")
    p.link(loop, "trigger", clear, "render")
    p.link(clear, "trigger", full, "render")
    p.link(live, "Texture", full, "Texture")
    out["1-bild.cables"] = p.json()

    p = Patch("2 Regler und Werte")
    p.note(-240, -380, "2 · Regler und Werte steuern",
           "\"PlotartSlider\" anklicken, rechts einen Regler deiner Skizze wählen und \"Send\" einschalten: "
           "Die Schwingung (LFO) bewegt ihn.\n"
           "\"PlotartSendValue\" schickt die Maus an die Skizze, dort liest sie osc(\"/cables/maus_x\"). Beispiel 170 zeigt beides.")
    loop, live = p.op("MainLoop", 0, 0), p.op("PlotartLive", 200, 0, Address=url)
    clear, full = p.op("ClearColor", 0, 300, r=0.08, g=0.08, b=0.09, a=1), p.op("Fullscreen", 0, 400, Scale="Fit")
    p.link(loop, "trigger", clear, "render")
    p.link(clear, "trigger", full, "render")
    p.link(live, "Texture", full, "Texture")
    timer, lfo = p.op("Timer", 460, -80), p.op("LFO", 460, 0, Frequency=0.1, Range_Min=0, Range_Max=1)
    p.link(timer, "Time", lfo, "Time")
    slider = p.op("PlotartSlider", 400, 120, Send=False, Mode="0-1")
    p.link(live, "Connection", slider, "Connection")
    p.link(lfo, "Result", slider, "Value")
    mouse = p.op("Mouse", 700, 0, Coordinates="0 to 1")
    for i, axis in enumerate("xy"):
        send = p.op("PlotartSendValue", 640 + i * 220, 120, Name=f"/cables/maus_{axis}")
        p.link(live, "Connection", send, "Connection")
        p.link(mouse, axis, send, "Value")
    control = p.op("PlotartControl", 400, 220)
    p.link(live, "Connection", control, "Connection")
    out["2-regler.cables"] = p.json()

    p = Patch("3 Linien im Raum")
    p.note(-240, -380, "3 · Die Linien als echte Geometrie",
           "Keine Pixel, sondern alle Linien der Skizze. Mit der Maus drehen, mit dem Mausrad näher kommen.\n"
           "\"Z Spread\" bei PlotartLines zieht die Linien in die Tiefe. Beispiel 171 passt gut dazu.")
    loop, live = p.op("MainLoop", 0, 0), p.op("PlotartLive", 480, 0, Address=url, Receive_Picture=False)
    clear, orbit = p.op("ClearColor", 0, 100, r=0.96, g=0.95, b=0.92, a=1), p.op("Orbit", 0, 180)
    lines, mat = p.op("PlotartLines", 480, 240, Z_Spread=0.6), p.op("Material", 0, 260, r=1, g=1, b=1, a=1, Vertex_Colors=True)
    spline = p.op("Spline", 0, 360, Line_Strip=False)
    p.link(loop, "trigger", clear, "render")
    p.link(clear, "trigger", orbit, "render")
    p.link(orbit, "trigger", mat, "render")
    p.link(mat, "trigger", spline, "Render")
    p.link(live, "Connection", lines, "Connection")
    p.link(lines, "Segments", spline, "Points")
    p.link(lines, "Colors", spline, "Vertex Colors")
    out["3-linien.cables"] = p.json()

    p = Patch("4 Körper")
    p.note(-240, -380, "4 · Die 3D-Körper der Skizze",
           "Für Skizzen mit box(), sphere(), torus() und Netzen, zum Beispiel 44 oder 172.\n"
           "\"Light\" rechnet eine einfache Beleuchtung in die Farben. Für eigene Lichter ausschalten und ein "
           "Phong- oder PBR-Material nehmen.")
    loop, live = p.op("MainLoop", 0, 0), p.op("PlotartLive", 480, 0, Address=url, Receive_Picture=False)
    clear, orbit = p.op("ClearColor", 0, 100, r=0.08, g=0.08, b=0.09, a=1), p.op("Orbit", 0, 180)
    depth, mat = p.op("DepthTest", 0, 260), p.op("Material", 0, 340, r=1, g=1, b=1, a=1, Vertex_Colors=True)
    mesh, geo = p.op("PlotartMesh", 480, 340), p.op("RenderGeometry", 0, 440)
    p.link(loop, "trigger", clear, "render")
    p.link(clear, "trigger", orbit, "render")
    p.link(orbit, "trigger", depth, "Render")
    p.link(depth, "Next", mat, "render")
    p.link(mat, "trigger", geo, "render")
    p.link(live, "Connection", mesh, "Connection")
    p.link(mesh, "Geometry", geo, "Geometry")
    out["4-koerper.cables"] = p.json()

    p = Patch("5 Bild an plotart")
    p.note(-240, -380, "5 · Ein Bild aus cables an plotart",
           "Alles unter \"RenderToTexture\" geht als Bild an die Skizze, dort holt es live_image(\"cables\").\n"
           "Beispiel 173 macht daraus Linien, die ein Plotter zeichnen kann. Rechts siehst du das Ergebnis.")
    loop, live, seq = p.op("MainLoop", 0, 0), p.op("PlotartLive", 400, 0, Address=url), p.op("Sequence", 0, 80)
    rtt = p.op("RenderToTexture", 0, 180, Size="Manual", texture_width=768, texture_height=768)
    clear = p.op("ClearColor", 0, 260, r=1, g=1, b=1, a=1)
    timer = p.op("Timer", -220, 180)
    lfo = p.op("LFO", -220, 260, Frequency=0.08, Type="ramp up", Range_Min=0, Range_Max=360)
    p.link(timer, "Time", lfo, "Time")
    light, mat = p.op("Light", 0, 340, X=0.5, Y=3, Z=2, R=1, G=1, B=1, Intensity=2, Radius=20), \
        p.op("Lambert", 0, 420, Diffuse_R=0.9, Diffuse_G=0.9, Diffuse_B=0.9, Diffuse_A=1)
    turn, torus = p.op("Transform", 0, 500, rotX=40, scale=0.5), p.op("Torus", 0, 580, sides=48, rings=64,
                                                                      innerRadius=0.4, outerRadius=1)
    send, full = p.op("PlotartSendTexture", 320, 180), p.op("Fullscreen", 560, 180, Scale="Fit")
    p.link(loop, "trigger", seq, "exe")
    p.link(seq, "trigger 0", rtt, "render")
    p.link(rtt, "trigger", clear, "render")
    p.link(clear, "trigger", light, "Trigger In")
    p.link(light, "Trigger Out", mat, "Execute")
    p.link(mat, "next", turn, "render")
    p.link(lfo, "Result", turn, "rotY")
    p.link(turn, "trigger", torus, "render")
    p.link(seq, "trigger 1", send, "Update")
    p.link(live, "Connection", send, "Connection")
    p.link(rtt, "texture", send, "Texture")
    p.link(seq, "trigger 2", full, "render")
    p.link(live, "Texture", full, "Texture")
    out["5-bild-an-plotart.cables"] = p.json()
    return out


def write_kit(program: str, out_dir="output", port: int = 8765) -> dict:
    """→ {"folder", "open": the file to start with, "kept": files that were there already}."""
    if program not in PROGRAMS:
        raise ValueError(f"Unbekanntes Programm „{program}“. Möglich: {', '.join(PROGRAMS)}")
    folder = Path(out_dir).resolve() / f"plotart-{program}"
    folder.mkdir(parents=True, exist_ok=True)
    kept = []
    if program == "touchdesigner":
        from ..touchdesigner import live_script
        target = folder / "plotart_live.py"
        target.write_text(live_script(port), encoding="utf-8")
        return {"folder": str(folder), "open": str(target), "kept": kept,
                "command": f"exec(open(r'{target}', encoding='utf-8').read())"}
    shutil.copytree(CABLES_OPS, folder / "ops", dirs_exist_ok=True)
    files = cables_patches(port)
    for name, text in files.items():
        target = folder / name
        if target.exists() and target.read_text(encoding="utf-8") != text:
            kept.append(name)                        # somebody saved their own work there
            continue
        target.write_text(text, encoding="utf-8")
    return {"folder": str(folder), "open": str(folder / next(iter(files))), "kept": kept}
