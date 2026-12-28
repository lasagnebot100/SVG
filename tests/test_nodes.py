"""Baustein-Editor: Graph → Skizze, Fehlermeldungen, Speichern in der .py-Datei."""
import json
import unittest
from pathlib import Path

from plotart import bridge
from plotart.nodes import NODES, catalog, compile_graph, open_source
from plotart.nodes.catalog import CATEGORIES, TYPES
from plotart.sketch import execute, list_examples

try:
    import numpy  # noqa: F401
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False
try:
    import PIL  # noqa: F401
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


def _gpu():
    try:
        from plotart.sketch.shader import backend
        backend()
        return HAS_PIL
    except Exception:
        return False


HAS_GPU = _gpu()
ROOT = Path(__file__).resolve().parent.parent


def graph(nodes, links=(), title="Test"):
    """nodes: {id: (typ, werte)}, links: ("a.ausgang", "b.eingang")"""
    return {"version": 1, "title": title,
            "nodes": [{"id": k, "type": t, "x": 0, "y": 0, "values": v} for k, (t, v) in nodes.items()],
            "links": [{"from": a.split("."), "to": b.split(".")} for a, b in links]}


def dots(extra=None, links=(), **bild):
    """Raster → Kreise → Bild, erweitert um weitere Bausteine."""
    return graph({"p": ("raster", {"spalten": 4, "zeilen": 3}), "k": ("kreise", {}), "b": ("bild", bild), **(extra or {})},
                 [("p.punkte", "k.punkte"), ("k.ebene", "b.ebene1"), *links])


class NodeCase(unittest.TestCase):
    def build(self, g):
        out = compile_graph(g)
        self.assertNotIn("graph_error", out, out.get("graph_error"))
        return out

    def run_graph(self, g, seed=1, params=None):
        out = self.build(g)
        sk, log, err, _ = execute(out["source"], params, seed)
        self.assertIsNone(err, f"{err}\n{out['source']}")
        return sk, out

    def fails(self, g, text, node=None):
        out = compile_graph(g)
        self.assertIn(text, out.get("graph_error", "(kein Fehler)"))
        if node:
            self.assertEqual(out["node"], node)


class TestCatalog(NodeCase):
    def test_catalog_is_consistent(self):
        cat = json.loads(json.dumps(catalog()))
        self.assertEqual(cat["categories"], CATEGORIES)
        for spec in NODES.values():
            self.assertTrue(spec.doc.endswith((".", "…")), spec.key)
            keys = [p.key for p in spec.inputs] + [s.key for s in spec.settings]
            self.assertEqual(len(keys), len(set(keys)), spec.key)
            for p in spec.inputs + spec.outputs:
                self.assertIn(p.type, TYPES)
        rot = next(n for n in cat["nodes"] if n["key"] == "drehkopien")
        self.assertEqual(next(p for p in rot["inputs"] if p["key"] == "drehung")["default"], 0)   # 0 is a default, too

    # one source for each kind of input
    SOURCES = {"punkte": ("raster", {"spalten": 3, "zeilen": 3}, "punkte"), "linien": ("ringe", {"anzahl": 3}, "linien"),
               "bild": ("bild_laden", {}, "bild"), "ton": ("ton_laden", {}, "ton"), "ebene": ("kreise", {}, "ebene"),
               "koerper": ("quader", {"breite": 60}, "koerper")}
    # small and quick instead of beautiful
    QUICK = {"anzahl": 12, "vorlauf": 2, "aufloesung": 40, "schritte": 120, "zellen": 120, "feinheit": 12, "tiefe": 3}

    @classmethod
    def values_for(cls, spec, values):
        quick = {k: v for k, v in cls.QUICK.items() if (spec.port(k) or spec.setting(k)) and spec.category in ("3D", "Simulation", "Bilder")}
        return {**quick, **({"datei": cls.svg} if spec.key == "svg_laden" else {}), **values}

    def embed(self, key, values, linked=None):
        """Graph in which everything the node needs is connected and every output ends up in the picture."""
        spec = NODES[key]
        nodes = {"n": (key, self.values_for(spec, values)), "b": ("bild", {"breite": 420, "hoehe": 340, "bilder": 4}),
                 "p": ("raster", {"spalten": 3, "zeilen": 3})}
        links, layers = [("p.punkte", "q_ebene.punkte")], []
        for kind, (typ, vals, port) in self.SOURCES.items():
            nodes[f"q_{kind}"] = (typ, vals)
        for p in spec.inputs:
            if p.type in self.SOURCES:
                links.append((f"q_{p.type}.{self.SOURCES[p.type][2]}", f"n.{p.key}1" if p.multi else f"n.{p.key}"))
        if linked:
            port = spec.port(linked)
            nodes["v"] = ("zahl", {"wert": self.values_for(spec, {}).get(linked, port.default if port.default is not None else 100)})
            links.append(("v.wert", f"n.{linked}"))
        for k, o in enumerate(spec.outputs):
            z, src = f"z{k}", f"n.{o.key}"
            if o.type == "ebene":
                layers.append(src)
                continue
            if o.type in ("punkte", "linien"):
                nodes[z] = ("linien_zeichnen", {})
                links.append((src, f"{z}.linien"))
            elif o.type == "bild":
                nodes[z] = ("bild_zeichnen", {})
                links.append((src, f"{z}.bild"))
            elif o.type == "koerper":
                nodes[z] = ("szene", {})
                links.append((src, f"{z}.koerper1"))
            elif o.type == "ton":
                nodes[z] = ("wellenform", {})
                nodes[z + "w"] = ("linien_zeichnen", {})
                links += [(src, f"{z}.ton"), (f"{z}.linien", f"{z}w.linien")]
                z += "w"
            else:
                nodes[z] = ("kreise", {})
                points = next((f"n.{q.key}" for q in spec.outputs if q.type == "punkte"), "p.punkte")
                links += [(points, f"{z}.punkte"), (src, f"{z}." + ("farbe" if o.type == "farbe" else "groesse"))]
                if key == "kopie":
                    nodes[f"d{k}"] = ("reihe", {"anzahl": 3})
                    links.append((f"{z}.ebene", f"d{k}.ebene"))
                    z = f"d{k}"
            layers.append(f"{z}.ebene")
        if any(x.startswith("n.") for x in layers) and spec.category in ("Shader", "Bilder"):
            layers.insert(0, "q_ebene.ebene")                    # something underneath for effects
        links += [(x, f"b.ebene{k + 1}") for k, x in enumerate(layers)]
        return graph(nodes, links)

    @classmethod
    def setUpClass(cls):
        import tempfile
        cls.tmp = tempfile.TemporaryDirectory()
        svg = Path(cls.tmp.name) / "form.svg"
        svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 80"><path d="M0 0L100 0L50 80Z"/></svg>')
        cls.svg = str(svg)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def available(self, spec):
        if spec.category == "Shader":
            return HAS_GPU
        return HAS_NUMPY and HAS_PIL or spec.category not in ("Bilder", "3D", "Simulation")

    def test_every_node_and_option_runs(self):
        for key, spec in NODES.items():
            if key == "bild":
                continue
            variants = [{}] + [{s.key: c[0]} for s in spec.settings if s.kind in ("choice", "bild") for c in s.choices[1:]]
            variants += [{s.key: True} for s in spec.settings if s.kind == "bool"]
            for values in variants:
                with self.subTest(baustein=key, werte=values):
                    g = self.embed(key, values)
                    if not self.available(spec):
                        self.build(g)
                        continue
                    sk, _ = self.run_graph(g)
                    self.assertGreater(len(sk.items), 0 if key in ("hoehenlinien", "shader_eigen", "shader_effekt", "nachbearbeiten",
                                                                   "shader_muster", "nachleuchten") else 1)

    def test_every_number_input_can_be_linked(self):
        for key, spec in NODES.items():
            for p in spec.inputs:
                if p.type != "zahl":
                    continue
                with self.subTest(baustein=key, eingang=p.key):
                    g = self.embed(key, {}, linked=p.key)
                    self.run_graph(g) if self.available(spec) else self.build(g)

    def test_values_can_follow_the_time(self):
        """Every input that is not marked as fixed accepts a moving value – and the sketch still runs."""
        for key, spec in NODES.items():
            if key == "bild" or not self.available(spec) or spec.category in ("Werte", "Mathe", "Farbe"):
                continue
            g = self.embed(key, {})
            moving = [p for p in spec.inputs if p.type == "zahl" and not p.fixed]
            if not moving:
                continue
            for i, p in enumerate(moving):
                lo = self.values_for(spec, {}).get(p.key, p.default if p.default is not None else 100)
                g["nodes"].append({"id": f"u{i}", "type": "umrechnen", "values": {"b1": lo, "b2": lo + (p.step or 1)}})
                g["links"] += [{"from": ["t", "t"], "to": [f"u{i}", "wert"]}, {"from": [f"u{i}", "wert"], "to": ["n", p.key]}]
            g["nodes"].append({"id": "t", "type": "zeit", "values": {}})
            with self.subTest(baustein=key):
                src = self.build(g)["source"]
                r = bridge.anim_frames({"source": src, "count": 3, "budget_ms": 60000})
                self.assertIsNone(r["sketch_error"], f"{r['sketch_error']}\n{src}")
                self.assertEqual(len(r["frames"]), 3)

    def test_fixed_inputs_refuse_moving_values(self):
        for key, spec in NODES.items():
            for p in spec.inputs:
                if not p.fixed:
                    continue
                g = self.embed(key, {})
                g["nodes"].append({"id": "t", "type": "zeit", "values": {}})
                g["links"].append({"from": ["t", "t"], "to": ["n", p.key]})
                with self.subTest(baustein=key, eingang=p.key):
                    self.fails(g, "gilt nur beim Start", "n")


class TestCompile(NodeCase):
    def test_constant_work_stays_outside_the_loop(self):
        out = self.build(dots({"r": ("rauschen", {}), "f": ("palette", {})}, [("r.wert", "k.groesse"), ("f.farbe", "k.farbe")]))
        self.assertLess(out["source"].index("fill("), out["source"].index("\nfor x, y"))
        self.assertGreater(out["source"].index("noise("), out["source"].index("\nfor x, y"))
        self.assertFalse(out["animated"])

    def test_time_makes_it_an_animation(self):
        out = self.build(dots({"z": ("zeit", {})}, [("z.pendel", "k.groesse")], bilder=20, fps=12))
        self.assertTrue(out["animated"])
        self.assertIn("animation(frames=20, fps=12)", out["source"])
        before, draw = out["source"].split("def draw():")
        self.assertIn("raster = ", before)                       # points are computed once
        self.assertIn("wave(t)", draw)
        r = bridge.anim_frames({"source": out["source"], "count": 3, "budget_ms": 9999})
        self.assertIsNone(r["sketch_error"])
        self.assertNotEqual(r["frames"][0]["svg"], r["frames"][2]["svg"])

    def test_motion_of_noise(self):
        still = self.build(dots({"r": ("rauschen", {})}, [("r.wert", "k.groesse")]))
        moving = self.build(dots({"r": ("rauschen", {"bewegung": 1})}, [("r.wert", "k.groesse")]))
        self.assertEqual((still["animated"], moving["animated"]), (False, True))

    def test_slider(self):
        g = dots({"r": ("regler", {"name": "Größe", "wert": 12, "min": 1, "max": 50, "ganz": True})}, [("r.wert", "k.groesse")])
        sk, out = self.run_graph(g)
        self.assertEqual([(p.name, p.default) for p in sk.param_specs], [("Größe", 12)])
        self.assertNotEqual(bridge.sketch_run({"source": out["source"], "params": {"Größe": 40}})["svg"],
                            bridge.sketch_run({"source": out["source"], "params": {}})["svg"])

    def test_seed_and_random_numbers(self):
        g = dots({"n7": ("zufall", {"bis": 40})}, [("n7.wert", "k.groesse")])
        src = self.build(g)["source"]
        svg = [bridge.sketch_run({"source": src, "seed": s})["svg"] for s in (1, 1, 2)]
        self.assertEqual(svg[0], svg[1])
        self.assertNotEqual(svg[0], svg[2])
        g["nodes"].insert(0, {"id": "n3", "type": "zahl", "values": {}})     # other blocks do not change the picture
        self.assertEqual(bridge.sketch_run({"source": self.build(g)["source"], "seed": 1})["svg"], svg[0])

    def test_layers_are_drawn_in_order(self):
        g = dots({"k2": ("kreise", {"farbe": "#ff0000"})}, [("p.punkte", "k2.punkte"), ("k2.ebene", "b.ebene10")])
        g["links"].append({"from": ["k", "ebene"], "to": ["b", "ebene2"]})
        colors = [ln.strip() for ln in self.build(g)["source"].split("\n") if ln.startswith("fill(")]
        self.assertEqual(colors, ['fill("#1f5fbf")', 'fill("#1f5fbf")', 'fill("#ff0000")'])

    def test_nested_copies(self):
        g = graph({"p": ("kreispunkte", {"anzahl": 2}), "n": ("kopie", {}), "k": ("kreise", {}), "a": ("drehkopien", {"anzahl": 3}),
                   "c": ("reihe", {"anzahl": 4}), "b": ("bild", {})},
                  [("p.punkte", "k.punkte"), ("n.anteil", "k.groesse"), ("k.ebene", "a.ebene"), ("a.ebene", "c.ebene"),
                   ("c.ebene", "b.ebene1")])
        sk, _ = self.run_graph(g)
        self.assertEqual(sum(1 for it in sk.items if it.kind != "background"), 2 * 3 * 4)

    def test_lines_point_back_to_nodes(self):
        out = self.build(dots())
        lines = out["source"].split("\n")
        hit = next(k for k, ln in enumerate(lines, 1) if "circle(" in ln)
        self.assertEqual(out["lines"][str(hit)], "k")

    def test_empty_picture_warns(self):
        out = self.build(graph({"b": ("bild", {})}))
        self.assertIn("noch keine Ebene", out["warnings"][0])


class TestErrors(NodeCase):
    def test_structure(self):
        self.fails({}, "kein Baustein-Graph")
        self.fails(graph({}), "genau einen Baustein „Bild“")
        self.fails(graph({"a": ("bild", {}), "b": ("bild", {})}), "nur einen Baustein „Bild“", "b")
        self.fails(graph({"a": ("gibtsnicht", {})}), "Unbekannter Baustein", "a")
        self.fails({**dots(), "version": 99}, "neueren plotart-Version")
        self.fails(dots(links=[("p.punkte", "weg.punkte")]), "führt ins Leere")
        self.fails(dots(links=[("p.punkte", "k.farbe")]), "passt nicht", "k")
        self.fails(graph({"k": ("kreise", {}), "b": ("bild", {})}, [("k.ebene", "b.ebene1")]), "fehlt eine Verbindung", "k")
        self.fails({"nodes": [{"id": "a", "type": "bild"}], "links": [{}]}, "beschädigt")

    def test_cycle(self):
        self.fails(dots({"u": ("rechnen", {}), "v": ("rechnen", {})},
                        [("u.wert", "v.a"), ("v.wert", "u.a"), ("u.wert", "k.groesse")]), "im Kreis")

    def test_value_per_point_where_one_number_is_needed(self):
        self.fails(dots({"n": ("nummer", {})}, [("n.nr", "p.spalten")]), "ändert sich je Punkt", "p")
        self.fails(dots({"n": ("nummer", {})}, [("n.nr", "b.hintergrund")]), "braucht einen Punkt", "n")
        self.fails(dots({"n": ("kopie", {})}, [("n.nr", "k.groesse")]), "braucht eine Kopie", "n")

    def test_values(self):
        self.fails(dots(breite=5), "zwischen 16 und 10000", "b")
        self.fails(dots(breite="abc"), "braucht eine Zahl", "b")
        self.fails(dots(hintergrund='red")\nimport os\n("'), "braucht eine Farbe", "b")
        two = {"r": ("regler", {"name": "A"}), "s": ("regler", {"name": "A"})}
        self.fails(dots(two, [("r.wert", "k.groesse")]),
                   "Zwei Regler heißen")

    def test_too_many_copies_of_a_layer(self):
        nodes, links, last = {}, [], "k"
        for i in range(16):                                      # doubles 16 times
            nodes[f"g{i}"] = ("gruppe", {})
            links += [(f"{last}.ebene", f"g{i}.ebene1"), (f"{last}.ebene", f"g{i}.ebene2")]
            last = f"g{i}"
        self.fails(dots(nodes, [*links, (f"{last}.ebene", "b.ebene2")]), "zu lang")

    def test_formula(self):
        def g(text):
            return dots({"r": ("rauschen", {}), "f": ("formel", {"text": text, "b": 3})}, [("r.wert", "f.a"), ("f.wert", "k.groesse")])
        self.assertIn("sin(rauschen) ** 2 + 3", self.build(g("sin(a)^2 + b"))["source"])
        for bad in ("__import__('os')", "a.real", "open", "a +", "[1]", "'x'", "sin", "lambda: 1", "a if b else x", "f(a)"):
            with self.subTest(formel=bad):
                self.assertIn("graph_error", compile_graph(g(bad)))

    def test_text_cannot_leave_its_string(self):
        evil = '"); raise SystemExit #\\'
        g = graph({"t": ("textform", {"text": evil}), "r": ("regler", {"name": evil}), "f": ("flaechen", {}), "b": ("bild", {})},
                  [("t.linien", "f.linien"), ("r.wert", "t.groesse"), ("f.ebene", "b.ebene1")], title='""" + 1/0 + """\\')
        sk, _ = self.run_graph(g)
        self.assertEqual(sk.param_specs[0].name, evil)


class TestFile(NodeCase):
    def test_round_trip(self):
        g = dots({"t": ("textform", {"text": "Grüße  # aus \\ Wien\n\u2028" * 9})}, title="Zwei  Wörter")
        out = self.build(g)
        for src in (out["source"], out["source"].replace("\n", "\r\n"),
                    "\n".join(ln.rstrip() for ln in out["source"].split("\n"))):
            back = open_source(src)
            self.assertFalse(back["modified"])
            self.assertEqual(back["graph"]["nodes"], g["nodes"])
            self.assertEqual(back["graph"]["links"], g["links"])

    def test_hand_edits_are_noticed(self):
        src = self.build(dots())["source"]
        self.assertTrue(open_source(src.replace("circle(", "square("))["modified"])
        self.assertEqual(open_source("size(100, 100)\n"), {"graph": None, "modified": False})
        self.assertIn("beschädigt", open_source(src.replace('#: {"version"', "#: {"))["graph_error"])

    def test_bridge(self):
        src = json.loads(bridge.call_json("node_compile", json.dumps({"graph": dots()})))["source"]
        self.assertEqual(len(json.loads(bridge.call_json("node_open", json.dumps({"source": src})))["graph"]["nodes"]), 3)
        self.assertEqual(len(bridge.dispatch("node_catalog", {})["nodes"]), len(NODES))

    def test_examples_130_to_139(self):
        found = [e for e in list_examples() if e["name"].startswith("13") and "bausteine" in e["name"]]
        self.assertEqual(len(found), 10)
        for e in found:
            with self.subTest(beispiel=e["name"]):
                back = open_source(e["source"])
                self.assertFalse(back["modified"])
                self.assertEqual(compile_graph(back["graph"])["source"], e["source"])

    def test_static_files_are_served_and_packaged(self):
        from plotart.web import FILES, STATIC
        page = (STATIC / "studio.html").read_text(encoding="utf-8")
        for name in ("nodes.js", "nodes.css"):
            self.assertIn(f'"{name}"', page)
            self.assertTrue((STATIC / FILES["/" + name][0]).is_file())
            self.assertIn(name, (ROOT / "tools" / "build_web.py").read_text(encoding="utf-8"))


class TestNewKinds(NodeCase):
    """Zusammenspiel der Bausteine für Bilder, 3D und Shader."""
    def test_body_differs_per_point(self):
        g = graph({"p": ("raster", {"spalten": 3, "zeilen": 1}), "n": ("nummer", {}), "r": ("umrechnen", {"b1": 10, "b2": 90}),
                   "q": ("quader", {}), "k": ("koerper_an_punkten", {}), "s": ("szene", {}), "b": ("bild", {})},
                  [("n.anteil", "r.wert"), ("r.wert", "q.hoehe"), ("q.koerper", "k.koerper"), ("p.punkte", "k.punkte"),
                   ("k.koerper", "s.koerper1"), ("s.ebene", "b.ebene1")])
        sk, out = self.run_graph(g)
        self.assertTrue(sk.items)
        self.assertRegex(out["source"], r"box\(\d+, umgerechnet, \d+\)")

    def test_nested_copies_use_their_own_names(self):
        g = graph({"p": ("raster", {"spalten": 2, "zeilen": 2}), "p2": ("kreispunkte", {"anzahl": 3, "radius": 40}),
                   "q": ("quader", {"breite": 9}), "innen": ("koerper_an_punkten", {}), "aussen": ("koerper_an_punkten", {}),
                   "s": ("szene", {}), "b": ("bild", {})},
                  [("q.koerper", "innen.koerper"), ("p2.punkte", "innen.punkte"), ("innen.koerper", "aussen.koerper"),
                   ("p.punkte", "aussen.punkte"), ("aussen.koerper", "s.koerper1"), ("s.ebene", "b.ebene1")])
        _, out = self.run_graph(g)
        self.assertIn("x_2, y_2", out["source"])

    def test_shader_text_stays_text(self):
        nasty = 'void mainImage(out vec4 c, in vec2 p) { c = vec4(1.0); } // \\ """\nimport os; os.abort()\n"""'
        out = self.build(graph({"s": ("shader_eigen", {"code": nasty}), "b": ("bild", {})}, [("s.ebene", "b.ebene1")]))
        import ast
        tree = ast.parse(out["source"])
        self.assertFalse([n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))])
        self.assertIn(nasty.strip(), [n.value.strip() for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)])

    def test_file_name_stays_text(self):
        out = compile_graph(graph({"i": ("bild_laden", {"datei": '"); print("x'}), "z": ("bild_zeichnen", {}), "b": ("bild", {})},
                                  [("i.bild", "z.bild"), ("z.ebene", "b.ebene1")]))
        if "source" in out:
            self.assertNotIn('print("x', out["source"].split("# plotart")[0])

    def test_audio_can_be_uploaded(self):
        from plotart.web import ASSET_TYPES
        self.assertTrue({".wav", ".mp3", ".ogg", ".flac", ".m4a"} <= set(ASSET_TYPES))


class TestNewApi(unittest.TestCase):
    def run_sketch(self, src):
        sk, log, err, _ = execute(src, None, 1)
        self.assertIsNone(err, err)
        return sk, log

    @unittest.skipUnless(HAS_PIL, "Pillow fehlt")
    def test_capture_keeps_canvas_and_style(self):
        sk, log = self.run_sketch("""size(100, 100)
fill("#ff0000"); circle(20, 20, 10)
with capture("#0000ff") as b:
    fill("#00ff00"); rect(0, 0, 50, 100)
circle(50, 50, 10)
g, u = b.get(10, 50), b.get(90, 50)
print(b.width, round(g.rgba[1]), round(u.rgba[2]))""")
        self.assertEqual(len(sk.items), 2)                     # nur die zwei Kreise
        self.assertEqual(log.split(), ["100", "255", "255"])

    @unittest.skipUnless(HAS_PIL, "Pillow fehlt")
    def test_cover_contain_recolor(self):
        _, log = self.run_sketch("""img = create_image(40, 20)
for b in (img.cover(30, 30), img.contain(50, 10), img.recolor(["#000000", "#ffffff"])):
    print(b.width, b.height)""")
        self.assertEqual(log.split(), ["30", "30", "50", "10", "40", "20"])

    @unittest.skipUnless(HAS_PIL and HAS_NUMPY, "Pillow oder numpy fehlt")
    def test_to_image(self):
        _, log = self.run_sketch("""import numpy as np
b = to_image(np.array([[0.0, 1.0], [0.5, 0.25]]))
print(b.width, b.height)""")
        self.assertEqual(log.split(), ["2", "2"])

    def test_scene3d_has_its_own_camera(self):
        sk, _ = self.run_sketch("""size(200, 200)
with scene3d():
    camera(0, 0, 900); box(50)
with scene3d():
    box(50)
circle(10, 10, 5)""")
        self.assertGreaterEqual(len(sk.items), 3)

    def test_poisson_disc_on_empty_area(self):
        self.run_sketch("print(len(poisson_disc(10, 10, 10, 0, 0)))")


class TestRandomAt(unittest.TestCase):
    def test_random_at(self):
        src = "print(random_at(3), random_at(3), random_at(4), random_at(3, 1), random_at(3, 0, 5, 6))"
        a = [float(v) for v in execute(src, None, 1)[1].split()]
        b = [float(v) for v in execute(src, None, 2)[1].split()]
        self.assertEqual(a[0], a[1])
        self.assertEqual(len({a[0], a[2], a[3], b[0]}), 4)
        self.assertTrue(5 <= a[4] < 6)


if __name__ == "__main__":
    unittest.main()
