"""Andere Programme: Zeichnung bearbeiten und zurückholen, Figma, OSC, LED-Streifen, Ordner für die Programme."""
import io
import json
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import test_live_connection as live                                                   # noqa: E402

from plotart import web                                                               # noqa: E402
from plotart.apps import kits, leds, programs, vector                                 # noqa: E402
from plotart.apps.commands import OscTargets                                          # noqa: E402
from plotart.osc import OSCClient, OSCServer, decode                                  # noqa: E402
from plotart.sketch import data as sketch_data                                        # noqa: E402
from plotart.sketch.core import SketchError                                           # noqa: E402
from plotart.sketch.edits import diff, is_empty, merge, summary                       # noqa: E402
from plotart.sketch.layered import layered_svg                                        # noqa: E402
from plotart.sketch.runner import execute                                             # noqa: E402

DRAWING = '''"""Drei Formen"""
size(400, 300)
background("#faf7f0")
g = param("Größe", 40, 10, 90)
no_stroke()
fill("#e8483f"); rect(20, 20, g, g)
fill("#1b4fff"); circle(200, 100, g)
stroke("#111111"); stroke_weight(2); no_fill(); line(20, 250, 380, 250)
'''


def drawn(source, seed=1, **params):
    out = execute(source, params, seed)
    sk, error = out[0], out[2]
    if error:
        raise AssertionError(error)
    return sk


def wait_for(test, seconds=10):
    end = time.time() + seconds
    while time.time() < end:
        if (r := test()):
            return r
        time.sleep(0.03)
    raise AssertionError("nichts passiert")


class Edits(unittest.TestCase):
    def setUp(self):
        self.svg = layered_svg(drawn(DRAWING))

    def test_layers_and_names(self):
        self.assertEqual(self.svg.count('inkscape:groupmode="layer"'), 4)
        for i in range(4):
            self.assertIn(f'id="form{i}"', self.svg)
        self.assertTrue(is_empty(diff(self.svg, self.svg)))

    def moved(self, n, dx, dy, svg=None):
        return re.sub(rf'(<[a-z]+ id="form{n}")', rf'\1 transform="translate({dx} {dy})"', svg or self.svg)

    def test_round_trip(self):
        after = self.moved(1, 30, 50)
        after = re.sub(r'<[^>]*id="form3"[^>]*/>', "", after)
        after = after.replace("</svg>", '<path d="M10 10L60 10L60 60Z" fill="#00aa55"/></svg>')
        e = diff(self.svg, after)
        self.assertEqual(e["shapes"]["1"]["matrix"][4:], [30, 50])
        self.assertEqual(summary(e), "1 verschoben oder gedreht, 1 gelöscht, 1 neu")
        with tempfile.TemporaryDirectory() as d, mock.patch.object(sketch_data, "ASSET_DIRS", [d]):
            (Path(d) / "daten").mkdir()
            (Path(d) / "daten" / "a.json").write_text(json.dumps(e), encoding="utf-8")
            sk = drawn(DRAWING + 'apply_edits("a.json")\n')
            now = layered_svg(sk)
            self.assertEqual(len(sk.items), 4)                                     # 4 − 1 + 1
            self.assertNotIn('id="form3"', now)
            self.assertIn('id="formn0"', now)
            # the edited drawing and the sketch with the changes are the same picture
            again = diff(after.replace('<path d="M10', '<path id="formn0" d="M10'), now)
            self.assertTrue(is_empty(again), again)
            # the slider still works and the movement stays
            big = diff(now, layered_svg(drawn(DRAWING + 'apply_edits("a.json")\n', Größe=80)))
            self.assertEqual(set(big["shapes"]), {"1", "2"})
            # a second round on top of the first
            both = merge(e, diff(now, self.moved(2, 5, 5, now)))
            self.assertEqual(set(both["shapes"]), {"1", "2", "3"})
            self.assertTrue(both["shapes"]["3"]["delete"])
            self.assertEqual(len(both["added"]), 1)

    def test_second_round_adds_up(self):
        first, second = diff(self.svg, self.moved(2, 10, 0)), diff(self.svg, self.moved(2, 0, 7))
        self.assertEqual(merge(first, second)["shapes"]["2"]["matrix"][4:], [10, 7])

    def test_damaged_file_and_wrong_canvas(self):
        with self.assertRaisesRegex(SketchError, "Seitenverhältnis"):
            diff(self.svg, re.sub(r'width="400" height="300" viewBox="0 0 400 300"',
                                  'width="100" height="300" viewBox="0 0 100 300"', self.svg))
        with tempfile.TemporaryDirectory() as d, mock.patch.object(sketch_data, "ASSET_DIRS", [d]):
            (Path(d) / "a.json").write_text('{"version": 1, "shapes": {"1": {"matrix": ["x"]}}, "added": []}')
            self.assertIn("beschädigt", execute(DRAWING + 'apply_edits("a.json")', {}, 1)[2]["message"])


@unittest.skipUnless(shutil.which("inkscape"), "Inkscape ist nicht installiert")
class RealInkscape(unittest.TestCase):
    def test_move_and_delete(self):
        svg = layered_svg(drawn(DRAWING))
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a.svg", Path(d) / "b.svg"
            a.write_text(svg, encoding="utf-8")
            subprocess.run(["inkscape", str(a), "--actions=select-by-id:form1;transform-translate:25,10;select-clear;"
                            f"select-by-id:form2;delete-selection;export-filename:{b};export-do"],
                           capture_output=True, timeout=120, check=True)
            e = diff(svg, b.read_text(encoding="utf-8"))
        self.assertEqual(e["shapes"]["2"], {"delete": True})
        self.assertEqual([round(v) for v in e["shapes"]["1"]["matrix"]], [1, 0, 0, 1, 25, 10])


class Exchange(unittest.TestCase):
    def test_saving_is_noticed(self):
        with tempfile.TemporaryDirectory() as d:
            seen = []
            ex = vector.Exchange(Path(d), seen.append)
            svg = layered_svg(drawn(DRAWING))
            with mock.patch.object(vector, "POLL", 0.05):
                file = Path(ex.begin("bild", svg)["file"])
                file.write_text(re.sub(r'id="form1"', 'id="form1" transform="translate(9 0)"', svg), encoding="utf-8")
                msg = wait_for(lambda: seen and seen[0])
                self.assertEqual((msg["type"], msg["summary"]), ("vector", "1 verschoben oder gedreht"))
                seen.clear()
                file.write_text("<svg kaputt", encoding="utf-8")
                self.assertIn("error", wait_for(lambda: seen and seen[0]))
            ex.close()
            # work nobody fetched is kept when the drawing is written again
            self.assertEqual(ex.begin("bild", svg + "\n")["backup"], None)
            file.write_text(svg + "<!-- arbeit -->", encoding="utf-8")
            self.assertEqual(ex.begin("bild", svg)["backup"], "bild_vektor_alt.svg")

    def test_programs(self):
        with tempfile.TemporaryDirectory() as d:
            for year in (2025, 2026):
                exe = Path(d) / f"Adobe/Adobe Illustrator {year}/Support Files/Contents/Windows/Illustrator.exe"
                exe.parent.mkdir(parents=True)
                exe.touch()
            with mock.patch.dict("os.environ", {"ProgramFiles": d}):
                self.assertIn("2026", programs.find("illustrator", "win32"))
        self.assertFalse(programs.start("illustrator", Path("x.svg")) and sys.platform == "linux")


class Served(live.Served):
    def setUp(self):
        super().setUp()
        self.osc = (web.Handler.osc_in, web.Handler.osc_out)
        web.Handler.osc_in = web.Handler.osc_out = None
        self.out = tempfile.TemporaryDirectory()
        with mock.patch.object(web, "OUTPUT_DIR", Path(self.out.name)):
            self.apps = web.Handler.apps = web.make_apps()

    def tearDown(self):
        self.apps.close()
        for x in (web.Handler.osc_in, web.Handler.osc_out):
            if x is not None:
                x.close()
        web.Handler.osc_in, web.Handler.osc_out = self.osc
        web.Handler.apps = None
        super().tearDown()
        self.out.cleanup()

    def get(self, path, **headers):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", headers=headers), timeout=30) as r:
                return r.status, r.read(), r.headers
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read(), exc.headers


class Door(Served):
    """Figma plugins have the origin "null", like every page in a sandbox: only the key opens the door."""

    def test_null_needs_the_key(self):
        self.play()
        for key in (None, "", "falsch", 5, self.apps.key()[:-1]):
            c = self.client("null", name="figma", want=["image", "osc"], key=key)
            self.assertEqual(c.status, 101)
            with self.assertRaises(live.Closed):                                   # nothing was sent before the end
                c.ws.receive()
        self.assertEqual(self.hub.status()["clients"], [])
        c = self.client("null", name="figma", want=[], key=self.apps.key())
        c.next("sketch", lambda m: m["params"])

    def test_key_does_not_help_foreign_pages(self):
        self.assertEqual(self.client("https://example.org", name="x", key=self.apps.key()).status, 403)
        with self.assertRaises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{self.port}/api/app_status", b"{}",
                                                          {"Origin": "null", "X-Plotart-Key": self.apps.key()}))
        self.assertEqual(err.exception.code, 403)
        err.exception.close()

    def test_key_is_not_public(self):
        self.assertNotIn(self.apps.key(), json.dumps(self.apps.status()))
        self.assertEqual(self.apps.key(), self.apps.key())

    def test_files(self):
        self.assertEqual(self.get("/live/file?what=svg")[0], 409)                   # nothing is open yet
        self.play()
        status, svg, headers = self.get("/live/file?what=svg")
        self.assertEqual((status, headers["X-Plotart-Title"]), (200, "Probe"))
        self.assertIn(b'id="form', svg)
        self.assertTrue(self.get("/live/file?what=png&width=100")[1].startswith(b"\x89PNG"))
        self.assertTrue(self.get("/live/file?what=glb")[1].startswith(b"glTF"))
        self.assertEqual(self.get("/live/file?what=exe")[0], 409)
        self.assertEqual(self.get("/live/file?what=svg", Origin="https://example.org")[0], 403)
        self.assertEqual(self.get("/live/file?what=svg", Host="example.org")[0], 403)          # DNS rebinding


class DoorWithToken(Served):
    token = "geheim123"

    def test_file_needs_the_token(self):
        self.play()
        self.assertEqual(self.get("/live/file?what=svg")[0], 403)
        self.assertEqual(self.get("/live/file?what=svg&token=geheim123")[0], 200)
        c = self.client("null", name="x", key=self.apps.key())                      # the key does not replace the token
        self.assertIn("Token", c.next("error")["message"])
        with self.assertRaises(live.Closed):
            c.ws.receive()


class Programs(Served):
    def test_figma_round(self):
        self.play(DRAWING)
        said = []
        with mock.patch.object(web.Handler, "broadcast", lambda m: said.append(m)):
            self.apps.server = types.SimpleNamespace(broadcast=said.append, hub=self.hub, worker=self.hub.worker)
            c = self.client("null", name="figma", want=[], key=self.apps.key())
            c.next("sketch", lambda m: m["params"])
            c.send({"type": "get", "what": "svg", "id": 3})
            m = c.next("file")
            self.assertEqual((m["id"], m["title"]), (3, "Drei Formen"))
            c.send({"type": "svg", "title": "Logo", "data": '<svg xmlns="http://www.w3.org/2000/svg"/>'})
            self.assertEqual(c.next("taken")["file"], "Logo.svg")
            c.send({"type": "svg", "title": "../../böse", "data": '<svg xmlns="http://www.w3.org/2000/svg"/>'})
            self.assertEqual(c.next("taken")["file"], "böse.svg")
            c.send({"type": "svg", "title": "x", "data": "<html>"})
            self.assertIn("error", c.next("taken"))
        self.assertEqual({p.name for p in (Path(self.dir.name) / "daten").iterdir()}, {"Logo.svg", "böse.svg"})
        self.assertEqual([m["type"] for m in said if m["type"] == "svg_file"], ["svg_file"] * 2)

    def test_figma_changes_go_back_into_the_sketch(self):
        self.play(DRAWING)
        c = self.client("null", name="figma", want=[], key=self.apps.key())
        c.next("sketch", lambda m: m["params"])
        c.send({"type": "get", "what": "svg"})
        svg = c.next("file")["data"]
        said = []
        with mock.patch.object(web.Handler, "broadcast", said.append):
            c.send({"type": "svg", "title": "Drei Formen", "data": svg.replace('id="form1"', 'id="form1" transform="translate(9 0)"')})
            self.assertEqual(c.next("taken")["summary"], "1 verschoben oder gedreht")
        msg = next(m for m in said if m["type"] == "vector")
        self.assertTrue((Path(self.dir.name) / "daten" / msg["edits"]).exists())

    def test_osc_moves_sliders(self):
        self.play()
        c = self.client(name="a", want=["osc"])
        c.next("sketch", lambda m: m["params"])
        port = self.apps.run("app_osc", {"in": free_udp(), "out": ""})["osc_in"]
        out = OSCClient("127.0.0.1", port)
        out.send("/regler/Gr%C3%B6%C3%9Fe", 0.5)
        self.assertEqual(c.next("param")["value"], 26)                              # rounded: 1 … 50
        out.send("/regler/1", 1.0)
        self.assertEqual(c.next("param")["value"], 50)
        out.send("/regler/Art", 0.9)
        self.assertEqual(c.next("param")["value"], "b")
        out.send("/td/x", 0.75)
        c.next("osc", lambda m: m["address"] == "/p/x" and m["values"] == [0.75])
        out.close()
        self.assertIn("error", self.apps.run("app_osc", {"in": 80}))
        self.assertIn("error", self.apps.run("app_osc", {"out": "quatsch"}))
        self.assertIsNone(self.apps.run("app_osc", {"in": 0})["osc_in"])

    def test_osc_send_reaches_several_programs(self):
        a, b = OSCServer(0, "127.0.0.1"), OSCServer(0, "127.0.0.1")
        t = OscTargets(f"127.0.0.1:{a.port}, {'127.0.0.1'}:{b.port}")
        t.send("/x", 1)
        for s in (a, b):
            wait_for(lambda: s.snapshot().get("/x") == [1])
            s.close()
        t.close()

    def test_leds_without_studio(self):
        """The strip runs even if no other program is connected."""
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind(("127.0.0.1", 0))
        s.settimeout(20)
        self.assertIsNone(self.apps.run("app_leds", {"target": f"wled:127.0.0.1:{s.getsockname()[1]}"}).get("error"))
        self.play('size(100, 100)\nanimation(fps=30)\ndef draw():\n    background(0)\n    leds(["#ff0000", "#0000ff"], brightness=0.5)\n')
        data = s.recv(2000)
        s.close()
        self.assertEqual(data[:4], bytes((4, 2, 0, 0)))
        self.assertEqual(data[4:], bytes((128, 0, 0, 0, 0, 128)))

    def test_still_picture_stays_on_the_strip(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind(("127.0.0.1", 0))
        s.settimeout(10)
        self.apps.run("app_leds", {"target": f"wled:127.0.0.1:{s.getsockname()[1]}"})
        self.play('size(100, 100)\nleds(["#ff0000"])\n')
        self.assertEqual(s.recv(2000), s.recv(2000))
        s.close()

    def test_wlan_sensor(self):
        self.play('size(100, 100)\nanimation(fps=30)\ndef draw():\n    background(255)\n    osc_send("/w", sensor("licht", default=0.1))\n')
        port = self.apps.run("app_osc", {"in": free_udp()})["osc_in"]
        c = self.client(name="a", want=["osc"])
        c.next("osc", lambda m: m["values"] == [0.1])
        out = OSCClient("127.0.0.1", port)
        out.send("/sensor/licht", 0.5)
        out.close()
        c.next("osc", lambda m: m["values"] == [0.5])


def free_udp() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Leds(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(leds.adalight(b"\1\2\3" * 300)[:6], b"Ada" + bytes((1, 43, 1 ^ 43 ^ 0x55)))
        packets = leds.wled_packets(b"\1\2\3" * 1000)
        self.assertEqual([(p[2] << 8 | p[3], (len(p) - 4) // 3) for p in packets], [(0, 489), (489, 489), (978, 22)])
        self.assertLess(max(map(len, packets)), 1473)                               # one network packet each

    def test_lines_of_a_board(self):
        self.assertEqual(leds.parse_line("licht:512, drehung:0.4, taste:1\r"), {"licht": 512, "drehung": 0.4, "taste": 1})
        self.assertEqual(leds.parse_line('{"a": 2, "b": "x"}'), {"a": 2})
        self.assertEqual(leds.parse_line("3 4,5"), {"0": 3, "1": 4, "2": 5})
        self.assertEqual(leds.parse_line("{kaputt"), {})

    def test_usb_in_both_directions(self):
        class Port:
            sent, lines = b"", [b"licht:0.5\nta", b"ste:1\n"]

            def write(self, d):
                self.sent += d

            def read(self, n):
                time.sleep(0.01)
                return self.lines.pop(0) if self.lines else b""

            def close(self):
                pass
        port, got = Port(), {}
        out = leds.LedOutput("usb:COM5", got.update, lambda name, baud: port)
        out.show("ff000000ff00")
        wait_for(lambda: port.sent and len(got) == 2)
        self.assertEqual(port.sent, b"Ada\x00\x01\x54\xff\0\0\0\xff\0")
        self.assertEqual(got, {"licht": 0.5, "taste": 1})
        out.close()

    def test_wrong_target(self):
        for bad in ("", "wled:", "usb:", "com5", "wled:a b"):
            with self.assertRaises(leds.LedError):
                leds.LedOutput(bad)


class Kits(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def write(self, program):
        return Path(kits.write(program, self.dir.name, 8123, "SCHLUESSEL")["folder"])

    def test_all(self):
        for k in kits.catalog():
            folder = self.write(k["key"])
            for f in folder.rglob("*"):
                if f.is_file() and f.suffix != ".vsix":
                    text = f.read_text(encoding="utf-8")
                    self.assertNotRegex(text, r"__(PORT|KEY|VERSION|PYTHON|OSC_IN|OSC_OUT)__", f)
                if f.suffix == ".py":
                    compile(f.read_text(encoding="utf-8"), str(f), "exec")
        with self.assertRaises(kits.KitError):
            self.write("../x")

    def test_own_changes_are_kept(self):
        ino = self.write("arduino") / "plotart_wlan" / "plotart_wlan.ino"
        ino.write_text(ino.read_text(encoding="utf-8").replace("HIER DEIN WLAN", "zuhause"), encoding="utf-8")
        self.assertEqual(kits.write("arduino", self.dir.name, 8123, "k")["kept"], ["plotart_wlan/plotart_wlan.ino"])
        self.assertIn("zuhause", ino.read_text(encoding="utf-8"))
        figma = self.write("figma")                                                 # another port: renewed, nobody changed it
        self.assertEqual(kits.write("figma", self.dir.name, 9999, "k")["kept"], [])
        self.assertIn("9999", (figma / "ui.html").read_text(encoding="utf-8"))

    def test_figma(self):
        folder = self.write("figma")
        m = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(m["networkAccess"]["devAllowedDomains"], ["ws://localhost:8123"])
        self.assertIn("SCHLUESSEL", (folder / "ui.html").read_text(encoding="utf-8"))

    def test_max_patch_is_connected(self):
        p = json.loads((self.write("max") / "plotart.maxpat").read_text(encoding="utf-8"))["patcher"]
        boxes = {b["box"]["id"]: b["box"] for b in p["boxes"]}
        for line in p["lines"]:
            (a, out), (b, into) = line["patchline"]["source"], line["patchline"]["destination"]
            self.assertLess(out, boxes[a]["numoutlets"])
            self.assertLess(into, boxes[b]["numinlets"])

    def test_vsix(self):
        with zipfile.ZipFile(self.write("vscode") / "plotart.vsix") as z:
            self.assertIn("extension.vsixmanifest", z.namelist())
            info = json.loads(z.read("extension/package.json"))
            for f in (info["main"][2:], "media/preview.js", "media/preview.css"):
                z.getinfo("extension/" + f)

    @unittest.skipUnless(shutil.which("node"), "Node fehlt")
    def test_javascript(self):
        self.write("figma"), self.write("vscode")
        with zipfile.ZipFile(Path(self.dir.name) / "plotart-vscode" / "plotart.vsix") as z:
            z.extractall(Path(self.dir.name) / "x")
        ui = (Path(self.dir.name) / "plotart-figma" / "ui.html").read_text(encoding="utf-8")
        (Path(self.dir.name) / "ui.js").write_text(re.search(r"<script>(.*)</script>", ui, re.S)[1], encoding="utf-8")
        for f in Path(self.dir.name).rglob("*.js"):
            r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)


class Ableton(unittest.TestCase):
    """The script against stand-ins for the objects of Live."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        with mock.patch.object(kits, "OSC_IN", free_udp()), mock.patch.object(kits, "OSC_LIVE", free_udp()):
            self.ports = kits.OSC_IN, kits.OSC_LIVE
            folder = kits.write("ableton", self.dir.name, 8765, "k")["folder"]
        self.got = {}
        self.server = OSCServer(self.ports[0], "127.0.0.1", on_message=lambda a, v: self.got.__setitem__(a, v))
        self.addCleanup(self.server.close)
        self.client = OSCClient("127.0.0.1", self.ports[1])
        self.addCleanup(self.client.close)
        sys.path.insert(0, folder)
        saved = {k: sys.modules.pop(k) for k in list(sys.modules) if k == "plotart" or k.startswith("plotart.")}
        try:
            import plotart as script                                                 # the folder in Live has the same name
            NS = types.SimpleNamespace

            def param(name, value=0.0, lo=0.0, hi=1.0):
                return NS(name=name, value=value, min=lo, max=hi, is_enabled=True)
            self.macro = param("plotart Größe", 32.0, 0.0, 127.0)
            device = NS(parameters=[param("Device On", 1.0), self.macro], can_have_chains=False)
            self.fired = []

            def track(name, *devices):
                return NS(name=name, output_meter_left=0.3, output_meter_right=0.6, has_audio_output=True, devices=list(devices),
                          mute=False, mixer_device=NS(volume=param("Volume", 0.85)),
                          clip_slots=[NS(fire=lambda i=i: self.fired.append((name, i))) for i in range(3)],
                          view=NS(selected_device=device))
            tracks = [track("Bass", device), track("Drums")]
            self.song = NS(tempo=124.0, is_playing=True, current_song_time=5.25, master_track=track("Master"), tracks=tracks,
                           return_tracks=[], scenes=[NS(fire=lambda: self.fired.append("szene"))],
                           view=NS(selected_track=tracks[0]), stop_playing=lambda: self.fired.append("stop"))
            self.said = []
            self.surface = script.create_instance(NS(song=lambda: self.song, show_message=self.said.append))
        finally:
            sys.path.remove(folder)
            for k in [k for k in sys.modules if k == "plotart" or k.startswith("plotart.")]:
                del sys.modules[k]
            sys.modules.update(saved)
        self.addCleanup(self.surface.disconnect)

    def test_live_to_plotart(self):
        self.surface.update_display()
        wait_for(lambda: "/regler/Gr%C3%B6%C3%9Fe" in self.got)
        self.assertEqual(self.got["/ableton/tempo"], [124.0])
        self.assertAlmostEqual(self.got["/ableton/spur/1/pegel"][0], 0.6, 4)
        self.assertEqual(self.got["/ableton/spur/2/name"], ["Drums"])
        self.assertEqual(self.got["/ableton/schlag"], [5])
        self.assertAlmostEqual(self.got["/ableton/makro/1"][0], 32 / 127, 3)
        self.got.clear()
        self.surface.update_display()                                                # only changes are sent
        time.sleep(0.1)
        self.assertEqual(self.got, {})

    def test_plotart_to_live(self):
        for address, *values in (("/ableton/tempo", 90.0), ("/ableton/clip", 2, 3), ("/ableton/clip", 1, 1), ("/ableton/szene", 1),
                                 ("/ableton/spur/2/lautstaerke", 0.4), ("/ableton/spur/1/stumm", 1), ("/ableton/makro/1", 1.0),
                                 ("/ableton/clip", 99, 1), ("/ableton/spur/x/stumm", 1), ("/ableton/szene", 0), ("/fremd", 1)):
            self.client.send(address, *values)
        time.sleep(0.1)
        self.surface.update_display()
        self.assertEqual(self.song.tempo, 90.0)
        self.assertEqual(sorted(map(str, self.fired)), ["('Bass', 0)", "('Drums', 2)", "szene"])
        self.assertAlmostEqual(self.song.tracks[1].mixer_device.volume.value, 0.4, 5)
        self.assertTrue(self.song.tracks[0].mute)
        self.assertEqual(self.macro.value, 127.0)


ARDUINO = r"""
#ifdef _WIN32                     // otherwise Windows turns every \n byte of the output into \r\n
#include <fcntl.h>
#include <io.h>
#include <stdio.h>
static int binary_output = _setmode(_fileno(stdout), _O_BINARY);
#endif
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <string>
#include <deque>
#include <vector>
typedef uint8_t byte;
const int INPUT_PULLUP = 2, LOW = 0, A0 = 14, NEO_GRB = 0, NEO_KHZ800 = 0;
#define A1 15
unsigned long now = 0;
unsigned long millis() { return now; }
void delay(int) {}
void pinMode(int, int) {}
int digitalRead(int) { return LOW; }
int analogRead(int pin) { return pin == A0 || pin == 34 ? 512 : 1023; }
struct Print {
  std::string text; std::deque<int> in;
  void begin(long) {}
  int available() { return in.size(); }
  int read() { int b = in.front(); in.pop_front(); return b; }
  void print(const char* s) { text += s; }
  void print(double v, int n) { char b[40]; snprintf(b, 40, "%.*f", n, v); text += b; }
  void println(int v) { text += std::to_string(v) + "\n"; }
  void println(const char* s) { text += s; text += "\n"; }
} Serial;
struct Adafruit_NeoPixel {
  std::vector<int> c; int shows = 0;
  Adafruit_NeoPixel(int n, int, int) : c(n) {}
  void begin() {}
  void show() { shows++; }
  void clear() { for (auto& x : c) x = 0; }
  void setPixelColor(int i, int r, int g, int b) { c.at(i) = r << 16 | g << 8 | b; }
};
const int WIFI_STA = 1, WL_CONNECTED = 3;
struct { void mode(int) {} void begin(const char*, const char*) {} int status() { return WL_CONNECTED; }
         const char* localIP() { return "192.168.1.50"; } } WiFi;
std::vector<std::string> sent; std::deque<std::string> arriving;
struct WiFiUDP {
  std::string out, now_;
  void begin(int) {}
  void beginPacket(const char*, int) { out = ""; }
  void write(const byte* p, int n) { out.append((const char*)p, n); }
  void endPacket() { sent.push_back(out); }
  int parsePacket() { if (arriving.empty()) return 0; now_ = arriving.front(); arriving.pop_front(); return now_.size(); }
  int read(byte* p, int n) { memcpy(p, now_.data(), now_.size()); return now_.size(); }
};
"""


@unittest.skipUnless(shutil.which("g++"), "g++ fehlt")
class Arduino(unittest.TestCase):
    """The programs for the boards, compiled for this computer with stand-ins for the libraries."""

    def run_board(self, name, main):
        with tempfile.TemporaryDirectory() as d:
            code = (Path(kits.write("arduino", d, 8765, "k")["folder"]) / name / f"{name}.ino").read_text(encoding="utf-8")
            code = re.sub(r"#include <(Adafruit|WiFi)[^\n]*", "", code)
            (Path(d) / "a.cpp").write_text(ARDUINO + code + main, encoding="utf-8")
            subprocess.run(["g++", "-Wall", "-Werror", "-Wno-unused-variable", "-o", f"{d}/a", f"{d}/a.cpp"], check=True)
            return subprocess.run([f"{d}/a"], capture_output=True, timeout=10, check=True).stdout

    def test_usb(self):
        data = b"xxA" + leds.adalight(b"\xff\0\0\0\xff\0") + b"Adb" + leds.adalight(b"\1\2\3" * 100)[:-1]
        out = self.run_board("plotart_usb", "int main() { setup(); int d[] = {" + ",".join(map(str, data)) + """};
            now = 100; loop(); printf("%s", Serial.text.c_str()); Serial.text = "";
            for (int b : d) { Serial.in.push_back(b); if (Serial.in.size() > 7) loop(); }
            loop(); printf("%06x %06x %d %d\\n", streifen.c[0], streifen.c[1], streifen.shows, (int)schritt);
            now += 300; loop(); printf("%d %s", (int)schritt, Serial.text.c_str()); }""").decode()
        # sensors, then two pictures: the second one was cut off and is given up after a while
        lines = out.splitlines()
        self.assertEqual(leds.parse_line(lines[0]), {"licht": 0.5, "drehung": 1.0, "taste": 1.0})
        self.assertEqual(lines[1], "010203 010203 2 6")
        self.assertTrue(lines[2].startswith("0 licht:"))

    def test_wlan(self):
        packet = leds.wled_packets(b"\xff\0\0" * 3)[0]
        out = self.run_board("plotart_wlan", "int main() { setup(); byte d[] = {" + ",".join(map(str, packet)) + """};
            arriving.push_back(std::string((char*)d, sizeof d)); arriving.push_back("kurz");
            now = 100; loop(); fprintf(stdout, "%06x %06x\\n", streifen.c[2], streifen.c[3]);
            now += 2500; loop(); fprintf(stdout, "%06x\\n", streifen.c[2]); fwrite(sent[1].data(), 1, sent[1].size(), stdout); }""")
        first, second, osc = out.split(b"\n", 2)
        self.assertEqual((first, second), (b"ff0000 000000", b"000000"))
        self.assertEqual(decode(osc)[0][0], "/sensor/drehung")
        self.assertAlmostEqual(decode(osc)[0][1][0], 1023 / 4095, 5)


class Unreal(Served):
    """The script against a stand-in for the module "unreal"; plotart itself is real."""

    def test_import(self):
        self.play()
        tasks = []

        class Task(dict):
            set_editor_property = dict.__setitem__
            get_editor_property = dict.__getitem__

        class Tools:
            def import_asset_tasks(self, ts):
                for t in ts:
                    t["data"] = Path(t["filename"]).read_bytes()
                    t["imported_object_paths"] = [t["destination_path"] + "/" + Path(t["filename"]).stem]
                    tasks.append(t)
        fake = types.ModuleType("unreal")
        fake.AssetImportTask = Task
        fake.AssetToolsHelpers = types.SimpleNamespace(get_asset_tools=Tools)
        fake.log = lambda s: None
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(sys.modules, {"unreal": fake}):
            folder = kits.write("unreal", d, self.port, "k")["folder"]
            code = (Path(folder) / "plotart_unreal.py").read_text(encoding="utf-8")
            m = types.ModuleType("plotart_unreal")
            exec(compile(code, "plotart_unreal.py", "exec"), m.__dict__)
            self.assertEqual(m.picture(64), ["/Game/plotart/T_Probe"])
            self.assertEqual(m.bodies(), ["/Game/plotart/Probe/SM_Probe"])
            self.assertEqual(m.asset_name("Größe 3 – süß!"), "Groesse_3_suess")
            self.assertEqual(decode(m._osc("/param/A", 2)), [("/param/A", [2.0])])
        self.assertTrue(tasks[0]["data"].startswith(b"\x89PNG") and tasks[1]["data"].startswith(b"glTF"))
        self.assertTrue(all(t["automated"] and t["replace_existing"] for t in tasks))


class Examples(unittest.TestCase):
    def test_they_run(self):
        from plotart.sketch.animation import Animation
        from plotart.sketch.runner import list_examples
        found = [e for e in list_examples() if e["name"][:3].isdigit() and 220 <= int(e["name"][:3]) < 240]
        self.assertEqual(len(found), 4)
        for e in found:
            anim = Animation(e["source"], seed=2)
            self.assertIsNone(anim.error, e["name"])
            self.assertIsNone(anim.next_frame().error, e["name"])
            self.assertTrue((Path(web.__file__).parent / "static" / "thumbs" / f"{e['name']}.webp").exists(), e["name"])


if __name__ == "__main__":
    unittest.main()
