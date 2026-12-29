"""plotart für den Unreal Editor: Bild und 3D-Körper der offenen Skizze als Assets.

    import plotart_unreal as plotart
    plotart.picture()             # Textur /Game/plotart/T_<Titel>
    plotart.bodies()              # Static Mesh in /Game/plotart/<Titel>, die Leinwand wird 2 m groß
    plotart.sliders(Ringe=12)     # Regler der Skizze setzen

Dieselben Befehle stehen im Menü „Tools“ unter „plotart“. Nochmals ausführen ersetzt die Assets,
alle Objekte in der Szene zeigen dann die neue Fassung.
"""
import os
import re
import socket
import struct
import tempfile
import urllib.error
import urllib.parse
import urllib.request

import unreal

URL = "http://127.0.0.1:__PORT__"
OSC = ("127.0.0.1", __OSC_IN__)
FOLDER = "/Game/plotart"


def fetch(what, width=2048):
    """→ (Dateiinhalt, Titel der Skizze). what: png, glb oder svg"""
    try:
        with urllib.request.urlopen("%s/live/file?what=%s&width=%d" % (URL, what, width), timeout=120) as r:
            return r.read(), urllib.parse.unquote(r.headers.get("X-Plotart-Title") or "Skizze")
    except urllib.error.HTTPError as exc:
        raise RuntimeError(exc.read().decode("utf-8", "replace"))
    except urllib.error.URLError:
        raise RuntimeError("plotart antwortet nicht. Läuft es auf diesem Computer?")


def asset_name(title):
    """Unreal erlaubt in Asset-Namen weder Umlaute noch Leerzeichen."""
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("Ä", "Ae"), ("Ö", "Oe"), ("Ü", "Ue"), ("ß", "ss")):
        title = title.replace(a, b)
    return re.sub(r"[^A-Za-z0-9]+", "_", title).strip("_")[:40] or "Skizze"


def _import(data, filename, folder):
    path = os.path.join(tempfile.mkdtemp(prefix="plotart_"), filename)
    with open(path, "wb") as f:
        f.write(data)
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", path)
    task.set_editor_property("destination_path", folder)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("automated", True)          # ohne Rückfragen
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    paths = [str(p) for p in task.get_editor_property("imported_object_paths")]
    if not paths:
        raise RuntimeError("Unreal hat %s nicht importiert, der Grund steht im Output Log." % filename)
    unreal.log("plotart: " + ", ".join(paths))
    return paths


def picture(width=2048):
    data, title = fetch("png", width)
    return _import(data, "T_%s.png" % asset_name(title), FOLDER)


def bodies():
    data, title = fetch("glb")
    name = asset_name(title)
    return _import(data, "SM_%s.glb" % name, "%s/%s" % (FOLDER, name))


def _osc(address, value):
    def text(s):
        b = s.encode("utf-8")
        return b + b"\0" * (4 - len(b) % 4)
    if isinstance(value, str):
        return text(address) + text(",s") + text(value)
    return text(address) + text(",f") + struct.pack(">f", float(value))


def sliders(**values):
    """Dafür muss in plotart unter „Einstellungen > Verbindungen“ der OSC-Empfang eingeschaltet sein."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        for name, value in values.items():
            s.sendto(_osc("/param/" + urllib.parse.quote(name), value), OSC)


def _run(what):
    """Für das Menü: Fehler als Fenster statt nur im Protokoll."""
    try:
        paths = {"picture": picture, "bodies": bodies}[what]()
        unreal.EditorAssetLibrary.sync_browser_to_objects(paths)
    except RuntimeError as exc:
        unreal.EditorDialog.show_message("plotart", str(exc), unreal.AppMsgType.OK)


def add_menu():
    menus = unreal.ToolMenus.get()
    tools = menus.find_menu("LevelEditor.MainMenu.Tools")
    if not tools:                                        # ohne Oberfläche gestartet
        return
    tools.add_section("plotart", "plotart")
    for what, label in (("picture", "Bild der Skizze holen"), ("bodies", "3D-Körper der Skizze holen")):
        entry = unreal.ToolMenuEntry(name="plotart_" + what, type=unreal.MultiBlockType.MENU_ENTRY)
        entry.set_label(label)
        entry.set_string_command(unreal.ToolMenuStringCommandType.PYTHON, "",
                                 "import plotart_unreal; plotart_unreal._run('%s')" % what)
        tools.add_menu_entry("plotart", entry)
    menus.refresh_all_widgets()
