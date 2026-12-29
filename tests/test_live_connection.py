"""Live-Verbindung: WebSocket, Vermittlung, Herkunft, cables-Ordner und TouchDesigner-Baustein."""
import io
import json
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
from td_mock import make_td                                                            # noqa: E402

from plotart import web                                                               # noqa: E402
from plotart.live import kit                                                          # noqa: E402
from plotart.live.stream import LIVE_IMAGES, frame_lines, live_image                  # noqa: E402
from plotart.live.websocket import Closed, WebSocket, accept_key, encode              # noqa: E402
from plotart.sketch.runner import list_examples, run_sketch                           # noqa: E402
from plotart.sketchfiles import SketchFolder                                          # noqa: E402

SKETCH = '''"""Probe"""
size(200, 100)
animation(frames=60, fps=30)
n = param("Größe", 20, 1, 50)
art = param("Art", "a", options=[("a", "Eins"), ("b", "Zwei")])
an = param("An", True)
def draw():
    background(255)
    line(0, 0, 200, 100)
    translate(100, 50)
    box(n)
    osc_send("/p/n", n)
    osc_send("/p/x", osc("/td/x", 0))
'''


def png(size=(8, 8), color=(255, 0, 0)):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, "PNG")
    return buf.getvalue()


class Client:
    """A connected program, as small as possible."""

    def __init__(self, port, origin=None):
        self.sock = socket.create_connection(("127.0.0.1", port), 10)
        head = f"Origin: {origin}\r\n" if origin else ""
        self.sock.sendall((f"GET / HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                           f"Sec-WebSocket-Version: 13\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n{head}\r\n").encode())
        self.r, self.w = self.sock.makefile("rb"), self.sock.makefile("wb")
        self.status = int(self.r.readline().split()[1])
        while self.r.readline().strip():
            pass
        self.ws = WebSocket(self.r, self.w, need_mask=False)

    def send(self, m):
        binary = isinstance(m, bytes)
        data = m if binary else (m if isinstance(m, str) else json.dumps(m)).encode()
        self.w.write(encode(2 if binary else 1, data, b"mask"))
        self.w.flush()

    def next(self, kind, test=lambda m: True):
        """Waits for a message of this kind ("binary" for pictures)."""
        end = time.time() + 20
        while time.time() < end:
            m = self.ws.receive()
            m = {"type": "binary", "data": m} if isinstance(m, bytes) else json.loads(m)
            if m["type"] == kind and test(m):
                return m
        raise AssertionError(f"keine Nachricht {kind}")

    def close(self):
        for x in (self.r, self.w, self.sock):
            x.close()


class Protocol(unittest.TestCase):
    def test_accept_key_of_the_rfc(self):
        self.assertEqual(accept_key("dGhlIHNhbXBsZSBub25jZQ=="), "s3pPLMBiTxaQ9kYGzzhZRbK+xOo=")

    def receive(self, data, **kw):
        return WebSocket(io.BytesIO(data), io.BytesIO(), **kw).receive()

    def test_messages(self):
        for n in (0, 5, 125, 126, 70000):
            self.assertEqual(self.receive(encode(2, b"x" * n, b"abcd")), b"x" * n)
        first = bytearray(encode(1, "gr".encode(), b"abcd"))
        first[0] &= 0x7F                                                 # not the last part
        self.assertEqual(self.receive(bytes(first) + encode(9, b"p", b"abcd") + encode(0, "ün".encode(), b"abcd")), "grün")

    def test_rejects(self):
        for bad in (encode(1, b"x"), encode(8, b"", b"abcd"), encode(0, b"x", b"abcd"), b"\x81", encode(1, b"\xff", b"abcd")):
            with self.assertRaises(Closed):
                self.receive(bad)
        with self.assertRaises(Closed):
            self.receive(encode(2, b"x" * 50, b"abcd"), limit=20)


class Served(unittest.TestCase):
    token = None

    def setUp(self):
        self.old = (web.Handler.token, web.Handler.sketches, web.Handler.hub, web.Handler.live_web)
        self.dir = tempfile.TemporaryDirectory()
        web.Handler.token, web.Handler.sketches = self.token, SketchFolder(self.dir.name)
        self.hub = web.Handler.hub = web.make_hub()
        web.Handler.live_web = False
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), web.Handler)
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.clients = []

    def tearDown(self):
        for c in self.clients:
            c.close()
        self.hub.close()
        self.httpd.shutdown()
        self.httpd.server_close()
        web.Handler.token, web.Handler.sketches, web.Handler.hub, web.Handler.live_web = self.old
        self.dir.cleanup()

    def client(self, origin=None, **hello):
        c = Client(self.port, origin)
        self.clients.append(c)
        if c.status == 101 and hello:
            c.send({"type": "hello", **hello})
        return c

    def play(self, source=SKETCH):
        path = Path(self.dir.name) / "probe.py"
        path.write_text(source, encoding="utf-8")
        self.hub.play_file(path)


class Live(Served):
    def test_everything_a_program_gets(self):
        self.play()
        c = self.client(name="probe", want=["image", "lines", "mesh", "osc"], width=64)
        self.assertEqual(c.next("hello")["program"], "plotart")
        s = c.next("sketch", lambda m: m["params"])
        self.assertEqual([p["name"] for p in s["params"]], ["Größe", "Art", "An"])
        self.assertTrue(c.next("binary")["data"].startswith(b"\x89PNG"))
        lines = c.next("lines", lambda m: m["counts"])
        self.assertEqual(lines["points"][:6], [-1.0, 0.5, 0.0, 1.0, -0.5, 0.0])         # y points up
        mesh = c.next("mesh", lambda m: m["vertices"])
        self.assertEqual(len(mesh["vertices"]), 12 * 9)
        self.assertEqual(len(mesh["colors"]) * 3, len(mesh["vertices"]) * 4)

    def test_control(self):
        self.play()
        a, b = self.client(name="a", want=["osc"]), self.client(name="b", want=[])
        a.next("sketch", lambda m: m["params"])
        a.next("osc", lambda m: m == {"type": "osc", "address": "/p/n", "values": [20]})
        a.send({"type": "param", "name": "Größe", "value": 999})                       # stays in its range
        a.next("osc", lambda m: m["address"] == "/p/n" and m["values"] == [50])
        self.assertEqual(b.next("param")["value"], 50)
        a.send({"type": "params", "values": {"Art": 1, "An": 0, "fehlt": 3}})          # number of a choice
        self.assertEqual({(m := b.next("param"))["name"]: m["value"], (m := b.next("param"))["name"]: m["value"]},
                         {"Art": "b", "An": False})
        a.send({"type": "values", "values": {"td/x": 0.25, "schlecht": {"a": 1}}})
        a.next("osc", lambda m: m["address"] == "/p/x" and m["values"] == [0.25])
        a.send({"type": "seed", "value": 7})
        b.next("sketch", lambda m: m["seed"] == 7)
        a.send({"type": "pause"})
        b.next("sketch", lambda m: not m["playing"])
        for nonsense in ("kein json", "[1]", "{}", {"type": "param", "name": ["x"], "value": 1},
                         {"type": "values", "values": 3}, {"type": "seed", "value": "x"}):
            a.send(nonsense)
        a.send({"type": "play"})
        b.next("sketch", lambda m: m["playing"])

    def test_error_is_reported_and_cleared(self):
        self.play("size(100, 100)\nx = 1 / 0\n")
        c = self.client(name="a", want=["image"])
        self.assertIn("Zeile 2", c.next("error")["message"])
        self.play("size(100, 100)\nbackground(255)\n")
        c.next("error", lambda m: m["message"] == "")
        c.next("binary")

    def test_picture_into_the_sketch(self):
        self.play('size(100, 100)\nb = live_image("cables")\nosc_send("/w", b.width)\nbackground(b.get(1, 1))\n')
        c = self.client(name="cables", want=["image", "osc"], width=20)
        c.next("binary")
        c.send(b"kein Bild")
        self.assertIn("PNG", c.next("error")["message"])
        c.send(png())
        from PIL import Image

        def red(m):
            return Image.open(io.BytesIO(m["data"])).convert("RGB").getpixel((10, 10)) == (255, 0, 0)
        c.next("binary", red)

    def test_foreign_pages_are_refused(self):
        for origin, status in (("https://example.org", 403), ("https://cables.gl", 403), ("null", 403),
                               ("file://", 101), (f"http://localhost:{self.port}", 101), (None, 101)):
            self.assertEqual(self.client(origin).status, status, origin)
        web.Handler.live_web = True
        for origin, status in (("https://cables.gl", 101), ("https://sandbox.cables.gl", 101), ("http://cables.gl", 403),
                               ("https://cables.gl.example.org", 403), ("https://example.org", 403)):
            self.assertEqual(self.client(origin).status, status, origin)

    def test_post_from_foreign_pages(self):
        import urllib.error
        import urllib.request

        def post(origin):
            req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/live_status", b"{}",
                                         {"Origin": origin} if origin else {})
            try:
                with urllib.request.urlopen(req, timeout=10) as r:
                    return r.status
            except urllib.error.HTTPError as e:
                with e:
                    return e.code
        self.assertEqual(post("https://example.org"), 403)
        self.assertEqual(post("null"), 403)
        self.assertEqual(post(f"http://127.0.0.1:{self.port}"), 200)
        self.assertEqual(post(None), 200)

    def test_touchdesigner_block(self):
        self.play()
        td = make_td(None, png())
        threads = []

        def on_active(ws, on):
            if on:
                c = Client(self.port)
                self.clients.append(c)
                ws.socket = c
                cb = ws.parent.op("cb_ws").module
                td.queue.append(lambda: cb.onConnect(ws))

                def read():
                    try:
                        while True:
                            m = c.ws.receive()
                            if isinstance(m, bytes):
                                td.queue.append(lambda m=m: cb.onReceiveBinary(ws, m))
                            else:
                                td.queue.append(lambda m=m: cb.onReceiveText(ws, 0, m))
                    except (Closed, ValueError, OSError):
                        pass
                threads.append(threading.Thread(target=read, daemon=True))
                threads[-1].start()
        td.on_active = on_active

        def run(until, seconds=20):
            """TouchDesigner's frames: callbacks one after the other, then the next frame."""
            end = time.time() + seconds
            while not until():
                self.assertLess(time.time(), end, "Zeit abgelaufen")
                while td.queue:
                    td.queue.pop(0)()
                comp.op("watch_frames").module.onFrameStart(1)
                time.sleep(0.005)
        script = kit.write_kit("touchdesigner", self.dir.name, self.port)
        printed = io.StringIO()
        with mock.patch.dict(sys.modules, td=td), mock.patch("sys.stdout", printed):
            exec(Path(script["open"]).read_text(encoding="utf-8"), {})
        comp = td.root.op("plotart")
        self.assertNotIn("Nicht geklappt", printed.getvalue())
        run(lambda: comp.op("picture").loaded and hasattr(comp.par, "Groesse"))
        self.assertEqual(comp.par.Status.eval(), "verbunden")
        self.assertEqual(comp.par.Groesse.eval(), 20)
        self.assertEqual(comp.par.Art.menuLabels, ["Eins", "Zwei"])

        comp.par.Groesse.val = 33                                                      # a slider moves the sketch
        run(lambda: self.hub.params.get("Größe") == 33)
        comp.par.Art.val = "b"
        run(lambda: self.hub.params.get("Art") == "b")
        self.client(name="x").send({"type": "param", "name": "Größe", "value": 12})     # and the other way round
        run(lambda: comp.par.Groesse.eval() == 12)

        comp.par.Lines.val = comp.par.Bodies.val = True
        run(lambda: comp.op("lines").polys and comp.op("mesh").polys)
        poly, closed = comp.op("lines").polys[0]
        self.assertFalse(closed)
        self.assertEqual(poly[1].point.P, (1.0, -0.5, 0.0))
        self.assertEqual(len(comp.op("mesh").polys), 12)

        chan = comp.op("in_values").appendChan("x")                                    # CHOP → osc() → CHOP
        chan[0] = 0.75
        run(lambda: any(c.name == "p/x" and c[0] == 0.75 for c in comp.op("values").channels))
        comp.op("in_picture").inputs.append("ein TOP")
        comp.par.Sendpicture.val = True
        run(lambda: "touchdesigner" in self.hub.images)

        with mock.patch.dict(sys.modules, td=td), mock.patch("sys.stdout", printed):    # run it a second time
            exec(Path(script["open"]).read_text(encoding="utf-8"), {})
        comp.op("picture").loaded = None
        run(lambda: comp.op("picture").loaded)
        self.assertEqual([p.name for p in comp.customPars].count("Groesse"), 1)
        self.assertFalse([p.name for p in comp.customPars if p.name.startswith("Groesse") and p.name != "Groesse"])
        self.assertNotIn("Nicht geklappt", printed.getvalue())


class WithToken(Served):
    token = "geheim"

    def test_token(self):
        bad = self.client(name="a", token="falsch")
        self.assertIn("Token", bad.next("error")["message"])
        with self.assertRaises(Closed):
            bad.next("sketch")
        self.client(name="b", token="geheim").next("sketch")


class Context(unittest.TestCase):
    def test_background_player_knows_palettes_camera_and_sensors(self):
        from plotart.live.hub import Hub
        hub = Hub()
        hub.remember({"palettes": {"Meer": ["#001122"]}, "sensors": {"a": 0.5}, "source": "x"})
        self.assertEqual(hub.inputs({"source": "x"}),
                         {"source": "x", "palettes": {"Meer": ["#001122"]}, "sensors": {"a": 0.5}})
        self.assertEqual(hub.inputs({"sensors": {"a": 1}})["sensors"], {"a": 1})      # newer values win


class Kit(unittest.TestCase):
    def test_cables_patches(self):
        ops = {p.name: json.loads((p / f"{p.name}.json").read_text(encoding="utf-8")) for p in kit.CABLES_OPS.iterdir()}
        self.assertEqual(len(ops), 8)
        self.assertEqual(len({o["id"] for o in ops.values()}), 8)
        for name, text in kit.cables_patches(1234).items():
            doc = json.loads(text)
            by_id = {o["id"]: o for o in doc["ops"]}
            self.assertEqual(len(by_id), len(doc["ops"]))
            self.assertIn("ws://127.0.0.1:1234", text, name)
            for o in doc["ops"]:
                if o["objName"] in ops:
                    known = [re.sub(" index$", "", p["name"]) for p in ops[o["objName"]]["layout"]["portsIn"]]
                    for p in o["portsIn"]:
                        self.assertIn(p["name"], known)
                for p in o["portsOut"]:
                    for link in p["links"]:
                        self.assertEqual(link["objOut"], o["id"])
                        target = by_id[link["objIn"]]["objName"]
                        if target in ops:
                            self.assertIn(link["portIn"], [q["name"] for q in ops[target]["layout"]["portsIn"]])

    def test_op_ports_match_their_descriptions(self):
        """cables shows the ports from the .json before it loads the .js."""
        for folder in kit.CABLES_OPS.iterdir():
            js = (folder / f"{folder.name}.js").read_text(encoding="utf-8")
            layout = json.loads((folder / f"{folder.name}.json").read_text(encoding="utf-8"))["layout"]
            for way, key in (("in", "portsIn"), ("out", "portsOut")):
                names = re.findall(rf'op\.{way}[A-Z]\w*\("([^"]+)"', js)
                self.assertEqual(names, [re.sub(" index$", "", p["name"]) for p in layout[key]], folder.name)

    @unittest.skipUnless(shutil.which("node"), "Node fehlt")
    def test_op_syntax(self):
        for js in kit.CABLES_OPS.glob("*/*.js"):
            r = subprocess.run(["node", "--check", str(js)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_own_patches_are_kept(self):
        with tempfile.TemporaryDirectory() as d:
            first = kit.write_kit("cables", d)
            self.assertEqual(first["kept"], [])
            Path(first["open"]).write_text("{}", encoding="utf-8")
            self.assertEqual(kit.write_kit("cables", d)["kept"], ["1-bild.cables"])
            self.assertEqual(Path(first["open"]).read_text(encoding="utf-8"), "{}")
        with self.assertRaises(ValueError):
            kit.write_kit("../x", "output")


class Sketches(unittest.TestCase):
    def test_live_image(self):
        LIVE_IMAGES.clear()
        self.assertIsNone(live_image(fallback=None))
        self.assertGreater(live_image().width, 10)
        LIVE_IMAGES["cables"] = (1, png((6, 4)))
        self.addCleanup(LIVE_IMAGES.clear)
        self.assertEqual((live_image("cables").width, live_image().height), (6, 4))

    def test_lines_of_an_empty_canvas(self):
        self.assertEqual(frame_lines([], 100, 100)["counts"], [])

    def test_examples(self):
        found = [e for e in list_examples() if "170" <= e["name"][:3] <= "175"]
        self.assertEqual(len(found), 6)
        for e in found:
            self.assertIsNone(run_sketch(e["source"])["error"], e["name"])


if __name__ == "__main__":
    unittest.main()
