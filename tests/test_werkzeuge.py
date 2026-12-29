"""Sicherungen, Projektdatei, Formen im Code bearbeiten, Skizzen-Prozesse, Export-Warteschlange, Einstellungen."""
import base64
import io
import json
import tempfile
import threading
import time
import unittest
import zipfile
from pathlib import Path

from plotart import backups, bridge, project, settings, web
from plotart.sketch import run_sketch
from plotart.sketch.codeedit import EditError, apply, edit
from plotart.sketch.worker import CANCELLED, SketchWorker, WorkerPool

CODE = 'size(60, 40)\ncircle(30, 20, 10)\n'


class BackupTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def put(self, source, now, **kw):
        return backups.put(self.dir, {"source": source, "seed": 3, "params": {"n": 2}, **kw}, "abc", now=now)

    def test_same_slot_then_new_file(self):
        t = time.time()
        a = self.put("a = 1", t)
        self.assertEqual(self.put("a = 2", t + 50)["id"], a["id"])
        self.assertTrue(self.put("a = 2", t + 51).get("same"))
        b = self.put("a = 3", t + 400)
        self.assertNotEqual(a["id"], b["id"])
        items = backups.entries(self.dir)
        self.assertEqual([i["id"] for i in items], [b["id"], a["id"]])
        self.assertEqual(backups.load(self.dir, a["id"])["source"], "a = 2")
        self.assertEqual(backups.load(self.dir, b["id"])["params"], {"n": 2})

    def test_another_sketch_keeps_the_old_state(self):
        t = time.time()
        a = self.put("a = 1", t, file="eins.py")
        b = self.put("b = 1", t + 5, file="zwei.py")
        self.assertNotEqual(a["id"], b["id"])

    def test_error_never_replaces_the_last_working_state(self):
        t = time.time()
        good = self.put("a = 1", t)
        bad = self.put("a = ", t + 3, ok=False)
        self.assertNotEqual(good["id"], bad["id"])
        self.assertEqual(self.put("a = (", t + 5, ok=False)["id"], bad["id"])
        self.assertEqual([i["ok"] for i in backups.entries(self.dir)], [False, True])

    def test_named_versions_stay_and_old_ones_are_thinned(self):
        t = time.time() - 5 * 3600
        ids = [self.put(f"a = {i}", t + i * 120, work="w1")["id"] for i in range(30)]
        kept = backups.name(self.dir, ids[3], "  Fassung   für den Druck ")
        self.assertTrue(kept["id"].endswith(".v.json"))
        self.put("a = 99", t + 5 * 3600, work="w1")
        items = backups.entries(self.dir, work="w1")
        self.assertIn("a = 3", [i["source"] for i in items])
        self.assertLess(len(items), 12)
        self.assertEqual(items[0]["source"], "a = 99")
        self.assertEqual(backups.entries(self.dir, work="w2"), [])
        free = backups.name(self.dir, kept["id"], "")
        self.assertEqual(free["id"], ids[3])
        self.assertEqual(backups.load(self.dir, free["id"])["name"], "")

    def test_saved_and_picture(self):
        t = time.time()
        a = self.put("a = 1", t, file="x.py", thumb="data:image/jpeg;base64,AA")
        self.assertTrue(self.put("a = 1", t + 1, file="x.py", saved=True)["same"])
        b = self.put("a = 2", t + 2, file="x.py", thumb="kein Bild")
        items = backups.entries(self.dir, file="x.py")
        self.assertEqual([(i["id"], i.get("saved"), i.get("thumb")) for i in items],
                         [(b["id"], None, None), (a["id"], True, "data:image/jpeg;base64,AA")])

    def test_limits_and_bad_names(self):
        old, backups.KEEP_FILES = backups.KEEP_FILES, 3
        self.addCleanup(setattr, backups, "KEEP_FILES", old)
        t = time.time()
        for i in range(6):
            self.put(f"a = {i}", t + i * 400)
        self.assertEqual(len(backups.entries(self.dir)), 3)
        for bad in ("../x.json", "", "20260101-000000_a.json"):
            with self.assertRaises(backups.BackupError):
                backups.load(self.dir, bad)
        with self.assertRaises(backups.BackupError):
            self.put("  ", t)

    def test_damaged_file_is_skipped(self):
        a = self.put("a = 1", time.time())
        (backups.folder_of(self.dir) / a["id"]).write_text("{kaputt", encoding="utf-8")
        self.assertEqual(backups.entries(self.dir), [])


class SettingsTest(unittest.TestCase):
    def test_areas_are_saved_separately(self):
        with tempfile.TemporaryDirectory() as tmp:
            settings.save(tmp, {"shortcuts": {"run": "F5"}, "fremd": 1})
            settings.save(tmp, {"snippets": [{"name": "a"}], "workspaces": "falsch"})
            self.assertEqual(settings.load(tmp), {"shortcuts": {"run": "F5"}, "snippets": [{"name": "a"}]})


class ProjectTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.a, self.b = Path(tmp.name) / "a", Path(tmp.name) / "b"
        (self.a / "daten" / "fotos").mkdir(parents=True)
        self.b.mkdir()
        (self.a / "daten" / "foto.png").write_bytes(b"bild")
        (self.a / "daten" / "fotos" / "zwei.jpg").write_bytes(b"zwei")
        for i in range(3):
            (self.a / "daten" / f"serie{i}.csv").write_text(str(i))
        self.fern = Path(tmp.name) / "fern.ttf"
        self.fern.write_bytes(b"schrift")

    def test_roundtrip_with_conflict(self):
        code = (f'a = "ä"; img = load_image("foto.png")\nb = load_image("daten/fotos/zwei.jpg")\n'
                f'for i in range(3):\n    load_csv(f"serie{{i}}.csv")\ntext_font({str(self.fern)!r})\nload_text("fehlt.txt")\n')
        data, info = project.pack(code, 7, {"n": 3, "bild": "foto.png", "__keys__": {"n": [[0, 1]]}}, dirs=[self.a],
                                  title="Probe", palettes={"Meer": ["#001122"]}, favorites=[{"seed": 1}])
        self.assertEqual(info["files"], ["fern.ttf", "foto.png", "fotos/zwei.jpg", "serie0.csv", "serie1.csv", "serie2.csv"])
        self.assertEqual(info["missing"], ["fehlt.txt"])
        (self.b / "daten").mkdir()
        (self.b / "daten" / "foto.png").write_bytes(b"ein anderes")
        out = project.install(data, self.b)
        r = out["recipe"]
        self.assertEqual((r["seed"], r["keys"], r["palettes"]), (7, {"n": [[0, 1]]}, {"Meer": ["#001122"]}))
        self.assertEqual(r["params"]["bild"], "foto_2.png")
        self.assertIn('load_image("foto_2.png")', r["source"])
        self.assertIn('text_font("fern.ttf")', r["source"])
        self.assertNotIn(str(self.fern.parent), r["source"])
        self.assertEqual((self.b / "daten" / "foto.png").read_bytes(), b"ein anderes")
        self.assertEqual((self.b / "daten" / "foto_2.png").read_bytes(), b"bild")
        self.assertEqual(out["favorites"], [{"seed": 1}])
        again = project.install(data, self.b)          # opening it twice creates nothing new
        self.assertEqual(again["written"], [])
        self.assertIn('"foto_2.png"', again["recipe"]["source"])

    def zip(self, files):
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as z:
            for n, c in files.items():
                z.writestr(n, c)
        return out.getvalue()

    def test_nothing_escapes_the_folder(self):
        book = json.dumps({"projekt": 1, "seed": 1})
        data = self.zip({"projekt.json": book, "skizze.py": "a = 1", "daten/../../boese.png": "x", "daten/con.png": "x",
                         "daten/a.exe": "x", "daten/.x.png": "x", "/daten/b.png": "x", "daten/gut.png": "x"})
        out = project.install(data, self.b)
        self.assertEqual(out["written"], ["gut.png"])
        self.assertEqual([p.name for p in self.b.rglob("*") if p.is_file()], ["gut.png"])
        self.assertFalse((self.b.parent / "boese.png").exists())

    def test_bad_files_are_refused(self):
        for data in (b"", b"kein zip", self.zip({"a.txt": "x"}), self.zip({"projekt.json": "[]", "skizze.py": "a"}),
                     self.zip({"projekt.json": '{"projekt": 99}', "skizze.py": "a"}),
                     self.zip({"projekt.json": '{"projekt": 1}', "skizze.py": " "})):
            with self.assertRaises(project.ProjectError):
                project.read(data)

    def test_commands(self):
        out = bridge.dispatch("project_pack", {"source": CODE, "seed": 4, "lang": "python", "asset_dirs": [str(self.a)]})
        back = bridge.dispatch("project_read", {"data": out["zip_base64"]})
        self.assertEqual(back["recipe"]["source"], CODE)
        self.assertIn("error", bridge.dispatch("project_read", {"data": "###"}))
        p5 = project.pack("let s = 'foto.png';", lang="p5", dirs=[self.a])[1]
        self.assertEqual(p5["files"], ["foto.png"])


class ProjectLanguages(unittest.TestCase):
    def test_every_language_survives_the_project_file(self):
        from plotart import project
        for lang in project.SUFFIXES:
            packed = project.pack("x = 1\n", 1, {}, {}, lang=lang, dirs=[])
            data = packed[0] if isinstance(packed, tuple) else packed
            self.assertEqual(project.read(data)["recipe"]["lang"], lang)


class CodeEditTest(unittest.TestCase):
    def one(self, line, op, before="cx = 100\n"):
        src = f"size(400, 300)\n{before}{line}\n"
        r = run_sketch(src, {}, 1, inspect_calls=True)
        self.assertIsNone(r["error"])
        c = r["calls"][-1]
        self.assertIn(f'data-c="{c["id"]}"', r["svg"])
        new = apply(src, edit(src, {"at": c["at"], "fn": c["fn"], **op})["edits"])
        compile(new, "x", "exec")
        return new[len("size(400, 300)\n") + len(before):].rstrip("\n")

    def test_move(self):
        op = {"do": "move", "dx": 8, "dy": -3}
        for line, want in {
            "circle(200, 90, 20)": "circle(208, 87, 20)",
            "circle(cx, 0.5, 40)": "circle(cx + 8, -2.5, 40)",
            "circle(cx - 8, 40 * 2 + 3, 40)": "circle(cx, 40 * 2, 40)",
            'ä = "😀"; circle(cx if cx else 1, y=5, d=9)': 'ä = "😀"; circle((cx if cx else 1) + 8, y=2, d=9)',
            "line(1, 2, 3, 4)": "line(9, -1, 11, 1)",
            "polygon([(10, 10), (50, 10), (30, 40)])": "polygon([(18, 7), (58, 7), (38, 37)])",
            "curve([(i * 20, 9) for i in range(5)])": "curve([(i * 20 + 8, 6) for i in range(5)])",
            "for i in range(3): rect(i * 30, 9, 5, 5)": "for i in range(3): rect(i * 30 + 8, 6, 5, 5)",
        }.items():
            with self.subTest(line):
                self.assertEqual(self.one(line, op), want)

    def test_point_size_copy_delete(self):
        self.assertEqual(self.one("line(1, 2, 3, 4)", {"do": "point", "index": 1, "dx": 1, "dy": 1}), "line(1, 2, 4, 5)")
        self.assertEqual(self.one("rect(1, 2, 30, cx)", {"do": "size", "size": {"w": 30, "h": 100}, "to": {"w": 35, "h": 90}}),
                         "rect(1, 2, 35, cx - 10)")
        self.assertEqual(self.one("point(5, 5)", {"do": "copy", "dx": 9, "dy": 9}), "point(5, 5)\npoint(14, 14)")
        self.assertEqual(self.one("point(5, 5)", {"do": "delete"}), "")
        self.assertEqual(self.one("if cx:\n    point(5, 5)", {"do": "delete"}), "if cx:\n    pass")

    def test_a_list_with_a_name(self):
        new = self.one("polyline(p)", {"do": "point", "index": 0, "dx": 1, "dy": 1}, "p = [(1, 2), (3, 4)]\n")
        self.assertEqual(new, "polyline(p)")

    def test_errors_are_explained(self):
        with self.assertRaises(EditError):
            self.one("circle(*(1, 2), 5)", {"do": "move", "dx": 1, "dy": 1})
        with self.assertRaises(EditError):
            edit("circle(1, 2, 3)", {"do": "move", "at": [4, 0, 4, 9], "fn": "circle"})
        self.assertIn("edit_error", bridge.dispatch("code_edit", {"source": "circle(", "op": {"do": "move"}}))

    def test_bake_handles(self):
        src = 'p = handle("Sonne", 1, 2)\nq = handles("Weg", [(1, 2), (3, 4)])\n'
        out = apply(src, edit(src, {"do": "handle", "name": "Sonne", "points": [[10.4, 20]]})["edits"])
        out = apply(out, edit(out, {"do": "handle", "name": "Weg", "points": [[1, 2], [3, 4], [50, 60]]})["edits"])
        self.assertEqual(out, 'p = handle("Sonne", 10.4, 20)\nq = handles("Weg", [(1, 2), (3, 4), (50, 60)])\n')

    def test_picture_is_the_same_without_marks(self):
        a, b = run_sketch(CODE), run_sketch(CODE, inspect_calls=True)
        self.assertEqual(a["svg"], b["svg"].replace(' data-c="0"', ""))
        self.assertNotIn("calls", a)


class WorkerTest(unittest.TestCase):
    def test_cancel_and_go_on(self):
        w = SketchWorker(timeout=30, spare=True)
        self.addCleanup(w.close)
        self.assertFalse(w.cancel())
        self.assertIsNone(w.call("sketch_run", {"source": CODE})["sketch_error"])
        for _ in range(100):                            # the spare process gets ready in the background
            if w._next:
                break
            time.sleep(0.1)
        self.assertIsNotNone(w._next)
        out = {}
        t = threading.Thread(target=lambda: out.update(w.call("sketch_run", {"source": "while True: pass"})))
        t.start()
        time.sleep(0.5)
        self.assertTrue(w.cancel())
        t.join(5)
        self.assertEqual(out, {"error": CANCELLED})
        self.assertIsNone(w.call("sketch_run", {"source": CODE})["sketch_error"])

    def test_pool_runs_side_by_side(self):
        p = WorkerPool(size=2)
        self.addCleanup(p.close)
        out = []
        ts = [threading.Thread(target=lambda i=i: out.append(p.call("sketch_run", {"source": CODE, "seed": i + 1})["seed"]))
              for i in range(5)]
        [t.start() for t in ts]
        [t.join(40) for t in ts]
        self.assertEqual(sorted(out), [1, 2, 3, 4, 5])
        self.assertLessEqual(len(p.workers), 2)


class QueueTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        old, web.OUTPUT_DIR = web.OUTPUT_DIR, self.dir
        self.addCleanup(setattr, web, "OUTPUT_DIR", old)
        self.q = web.ExportQueue(parallel=1)
        self.addCleanup(self.q.close)

    def req(self, source=CODE, **kw):
        return {"source": source, "format": "series", "seeds": [1], "formats": ["svg"], "seed": 1,
                "out_path": str(self.dir / "a.zip"), "stem": "a", **kw}

    def wait(self, job, states, seconds=60):
        end = time.time() + seconds
        while job.state not in states and time.time() < end:
            time.sleep(0.05)
        return job.state

    def test_order_names_cancel(self):
        endless = self.q.add(self.req("while True: pass"))
        second, third = self.q.add(self.req()), self.q.add(self.req())
        self.assertEqual([j.state for j in (endless, second, third)], ["running", "waiting", "waiting"])
        self.assertEqual([j.file for j in (endless, second, third)], ["a.zip", "a_2.zip", "a_3.zip"])
        third.cancel()
        self.assertEqual(third.status()["state"], "cancelled")
        endless.cancel()
        self.assertEqual(self.wait(second, ("done", "error")), "done", second.error)
        self.assertTrue((self.dir / "a_2.zip").is_file())
        self.assertGreater(second.status()["bytes"], 0)
        self.q.forget()
        self.assertEqual(self.q.jobs, {})

    def test_large_picture(self):
        try:
            import PIL  # noqa: F401
        except ImportError:
            self.skipTest("Pillow fehlt")
        job = self.q.add(self.req(format="bild", scale=3, out_path=str(self.dir / "b.png"),
                                  recipe={"plotart": 1, "source": CODE}))
        self.assertEqual(self.wait(job, ("done", "error")), "done", job.error)
        st = job.status()
        self.assertEqual((st["width"], st["height"]), (180, 120))
        from plotart.sketch.recipe import from_png
        self.assertEqual(from_png((self.dir / "b.png").read_bytes())["source"], CODE)


if __name__ == "__main__":
    unittest.main()
