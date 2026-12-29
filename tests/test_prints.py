"""Kunstdruck: Bildberechnung, Farben, TIFF, PDF/X, Papier, Prüfung, Begleitblätter."""
import base64
import io
import json
import os
import math
import re
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import zlib
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
try:
    import numpy as np
    from PIL import Image, ImageCms
    HAVE = True
except ImportError:
    HAVE = False
if HAVE:
    from plotart.prints import PrintJobError, color, layout, sheets
    from plotart.prints.compose import Sheet
    from plotart.prints.coverage import coverage, polygon_edges, stroke_edges
    from plotart.prints.job import Settings, make_print, make_zip, preview, run_sketch
    from plotart.prints.pdfx import write_pdf
    from plotart.prints.raster import FloatRenderer, print_items, to_int
    from plotart.prints.tiff import write_tiff

needs = unittest.skipUnless(HAVE, "braucht Pillow und numpy")
SIMPLE = 'size(200, 100, "mm")\nbackground("#f0e0c0")\nno_stroke()\nfill("#c03020")\ncircle(100, 50, 40)\n' \
         'no_fill()\nstroke(0)\nstroke_weight(0.5)\nline(60, 20, 140, 80)\n'


def sheet(source=SIMPLE, edge="auto", **kw):
    sk = run_sketch(source, None, 1)
    return Sheet(sk, layout.plan(sk, **kw), edge)


def objects(data: bytes) -> dict:
    """Very small PDF reader: number → bytes of the object, positions checked against the xref table."""
    start = int(re.search(rb"startxref\n(\d+)", data).group(1))
    out = {}
    for i, m in enumerate(re.finditer(rb"(\d{10}) \d{5} n ", data[start:]), 1):
        pos = int(m.group(1))
        assert data[pos:].startswith(b"%d 0 obj" % i), f"xref {i}"
        out[i] = data[pos:data.index(b"\nendobj", pos)]
    return out


def content(data: bytes) -> bytes:
    objs = objects(data)
    page = next(o for o in objs.values() if b"/Type /Page " in o)
    body = objs[int(re.search(rb"/Contents (\d+)", page).group(1))]
    return zlib.decompress(body[body.index(b"stream\n") + 7:body.rindex(b"\nendstream")])


@needs
class Edges(unittest.TestCase):
    AREA = (0, 0, 200, 200)

    def test_area_is_exact(self):
        tri = [(20.3, 30.7), (170.2, 60.1), (90.6, 180.9)]
        want = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(tri, tri[1:] + tri[:1]))) / 2
        self.assertAlmostEqual(float(coverage(polygon_edges([tri]), self.AREA).sum()), want, places=1)

    def test_lines_keep_their_width_at_any_angle(self):
        for width in (0.2, 1.0, 5.0):
            for angle in (0, 0.3, 1.2, 1.5708):
                end = 100 + 60 * math.cos(angle), 100 + 60 * math.sin(angle)
                c = coverage(stroke_edges([([(100, 100), end], False)], width, "square"), self.AREA)
                self.assertAlmostEqual(float(c.sum()), 60 * width, delta=0.01 * 60 * width)
                self.assertLessEqual(c.max(), 1)

    def test_curves_have_no_bumps(self):
        ring = [(100 + 60 * math.cos(t / 50 * math.tau), 100 + 60 * math.sin(t / 50 * math.tau)) for t in range(50)]
        c = coverage(stroke_edges([(ring, True)], 8), self.AREA)
        self.assertAlmostEqual(float(c.sum()) / (math.tau * 60 * 8), 1, places=2)

    def test_shapes_cut_by_the_border_and_holes(self):
        c = coverage(polygon_edges([[(-50, -50), (300, -50), (300, 300), (-50, 300)]]), self.AREA)
        self.assertTrue((c == 1).all())
        outer, inner = [(10, 10), (110, 10), (110, 110), (10, 110)], [(40, 40), (80, 40), (80, 80), (40, 80)]
        self.assertAlmostEqual(float(coverage(polygon_edges([outer, inner[::-1]]), self.AREA).sum()), 8400, places=1)
        self.assertAlmostEqual(float(coverage(polygon_edges([outer, inner]), self.AREA).sum()), 10000, places=1)
        self.assertAlmostEqual(float(coverage(polygon_edges([outer, inner]), self.AREA, evenodd=True).sum()), 8400, places=1)


@needs
class Raster(unittest.TestCase):
    def render(self, source, w=400):
        sk = run_sketch(source, None, 1)
        h = round(w * sk.height / sk.width)
        r = FloatRenderer(print_items(sk), (sk.width, sk.height), (0, 0, sk.width, sk.height), (w, h))
        return r, np.concatenate([a for _, a in r.bands(37)])

    def test_bands_join_without_a_seam(self):
        r, a = self.render(SIMPLE)
        np.testing.assert_allclose(a, r.band(0, r.H), atol=1e-5)

    def test_gradients_have_far_more_than_256_steps(self):
        _, a = self.render('size(3000, 20)\nbackground(linear_gradient(0, 0, 3000, 0, ["#808080", "#909090"]))\n', 3000)
        self.assertGreater(len(np.unique(to_int(a, 16)[5, :, 0])), 2500)
        self.assertLess(len(np.unique(to_int(a, 8)[5, :, 0])), 20)

    def test_dithering_keeps_flat_colours(self):
        flat = np.full((50, 50, 3), 200 / 255, np.float32)
        self.assertEqual(set(np.unique(to_int(flat, 8, np.random.default_rng(1)))), {200})
        between = to_int(flat + 0.5 / 255, 8, np.random.default_rng(1))
        self.assertEqual(set(np.unique(between)), {200, 201})
        self.assertAlmostEqual(float(between.mean()), 200.5, delta=0.05)

    def test_blend_modes_and_transparency(self):
        _, a = self.render('size(10, 10)\nbackground(255)\nno_stroke()\nfill(255, 0, 0)\nrect(0, 0, 10, 10)\nblend_mode(MULTIPLY)\n'
                           'fill(0, 255, 255)\nrect(0, 0, 10, 10)\n', 10)
        self.assertLess(a.max(), 0.01)
        _, a = self.render('size(10, 10)\nbackground(255)\nno_stroke()\nfill(color("#000000").alpha(0.25))\nrect(0, 0, 10, 10)\n', 10)
        self.assertAlmostEqual(float(a.mean()), 0.75, places=3)

    def test_bold_text_becomes_outlines(self):
        def dark(style):
            return float((1 - self.render(f'size(300, 100)\nbackground(255)\nfill(0)\ntext_size(60)\n{style}\ntext("HHH", 20, 70)\n', 300)[1]).sum())
        thin, bold = dark(""), dark("text_style(BOLD)")
        self.assertGreater(thin, 100)
        self.assertGreater(bold, thin * 1.15)


@needs
class Colour(unittest.TestCase):
    def test_own_profiles_agree_with_littlecms(self):
        rgb = np.random.default_rng(3).integers(0, 256, (20, 20, 3), np.uint8)
        im = Image.fromarray(rgb)
        same = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(color.rgb_profile("srgb"))), ImageCms.createProfile("sRGB"))
        self.assertLessEqual(int(np.abs(np.asarray(same).astype(int) - rgb).max()), 1)
        adobe = ImageCms.profileToProfile(im, ImageCms.createProfile("sRGB"), ImageCms.ImageCmsProfile(io.BytesIO(color.rgb_profile("adobe"))))
        mine = to_int(color.srgb_to("adobe", rgb.astype(np.float32) / 255))
        self.assertLessEqual(int(np.abs(np.asarray(adobe).astype(int) - mine).max()), 2)

    def test_delta_e_reference_values(self):
        # Sharma, Wu, Dalal: The CIEDE2000 Color-Difference Formula, table 1
        for a, b, want in (((50, 2.6772, -79.7751), (50, 0, -82.7485), 2.0425), ((50, 2.5, 0), (73, 25, -18), 27.1492),
                           ((60.2574, -34.0099, 36.2677), (60.4626, -34.1751, 39.4387), 1.2644), ((2.0776, 0.0795, -1.135), (0.9033, -0.0636, -0.5514), 0.9082)):
            self.assertAlmostEqual(float(color.delta_e(a, b)), want, places=3)

    def test_warning_marks_what_the_paper_cannot_show(self):
        p = color.load_profile("fogra39")
        im = Image.fromarray(np.array([[[0, 255, 0], [200, 180, 160], [0, 0, 0], [255, 255, 255]]], np.uint8))
        self.assertEqual(color.lost_colours(im, p)[0].tolist(), [[True, False, False, False]])

    def test_ink_limit(self):
        p = color.load_profile("fogra47")
        rgb = np.random.default_rng(1).integers(0, 90, (40, 40, 3), np.uint8)
        out = color.ToCmyk(p, limit=240)(rgb)
        self.assertLessEqual(int(out.astype(int).sum(-1).max()), 240 * 2.55)
        full = np.array([[[255, 255, 255, 255]]], np.uint8)
        self.assertEqual(int(color.limit_ink(full, 300)[0, 0, 3]), 255)

    def test_user_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = (color.BUNDLED / "FOGRA47L_uncoated.icc").read_bytes()
            new = color.add_profile(data, "../../böse/Mein Papier.icc", tmp)
            self.assertEqual(Path(new["id"][6:]).parent, Path(tmp))
            self.assertIn(new["id"], [p["id"] for p in color.list_profiles(tmp)])
            self.assertEqual(color.load_profile(new["id"], tmp).space, "CMYK")
            for bad in (b"kein Profil" * 30, color.rgb_profile("srgb")):
                with self.assertRaises(PrintJobError):
                    color.add_profile(bad, "x.icc", tmp)
            with self.assertRaises(PrintJobError):
                color.load_profile("datei:/etc/passwd", tmp)

    def test_missing_press_profile_is_explained(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(color, "profile_folders", lambda own: [Path(tmp)]):
            with self.assertRaisesRegex(PrintJobError, "Profil holen"):
                color.load_profile("fogra51", tmp)

    def test_fetching_checks_the_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch("urllib.request.urlopen", return_value=io.BytesIO(b"<html>")), self.assertRaises(PrintJobError):
                color.fetch_profile("fogra51", tmp)
            self.assertEqual(list(Path(tmp).iterdir()), [])
            data = (color.BUNDLED / "FOGRA39L_coated.icc").read_bytes()
            with mock.patch("urllib.request.urlopen", return_value=io.BytesIO(data)) as call:
                color.fetch_profile("fogra51", tmp)
            self.assertTrue(call.call_args[0][0].startswith("https://registry.color.org/"))
            self.assertEqual(color.load_profile("fogra51", tmp).condition, "FOGRA51")
            with self.assertRaises(PrintJobError):
                color.fetch_profile("../x", tmp)


@needs
class Tiff(unittest.TestCase):
    def test_pixels_profile_and_size(self):
        a = np.random.default_rng(2).integers(0, 256, (70, 31, 3), np.uint8)
        with tempfile.TemporaryDirectory() as tmp:
            for bits, pack in ((8, False), (8, True), (16, False), (16, True)):
                path = Path(tmp) / "x.tif"
                data = a.astype(np.uint16) * 257 if bits == 16 else a
                n = write_tiff(path, 31, 70, (data[y:y + 32] for y in range(0, 70, 32)), 300, color.rgb_profile("adobe"), bits, pack, "Titel ä")
                self.assertEqual(n, path.stat().st_size)
                if bits == 8:
                    im = Image.open(path)
                    np.testing.assert_array_equal(np.asarray(im), a)
                    self.assertEqual(round(im.info["dpi"][0]), 300)
                    self.assertEqual(im.info["icc_profile"], color.rgb_profile("adobe"))
                elif not pack:                                        # Pillow cannot read 16-bit RGB
                    raw = path.read_bytes()
                    self.assertEqual(raw[:4], b"II*\0")
                    np.testing.assert_array_equal(np.frombuffer(raw[8:8 + data.nbytes], "<u2").reshape(data.shape), data)
                    self.assertLess(struct.unpack("<I", raw[4:8])[0], n)


@needs
class Paper(unittest.TestCase):
    def setUp(self):
        self.sk = run_sketch(SIMPLE, None, 1)

    def test_plan(self):
        lay = layout.plan(self.sk, border=20)
        self.assertEqual((lay.page_w, lay.page_h, lay.x, lay.y), (240, 140, 20, 20))
        lay = layout.plan(self.sk, paper="A3", border=30)
        self.assertEqual((lay.page_w, lay.page_h, lay.w), (420, 297, 360))         # turned for a wide picture
        self.assertGreater(lay.below, lay.y)                                         # a little above the middle
        self.assertGreaterEqual(lay.y, 30)
        self.assertTrue(layout.plan(self.sk, bleed=3).full)
        self.assertEqual(layout.paper_format("35x50"), (350, 500))
        self.assertEqual(layout.paper_format("29,7 × 42 cm"), (297, 420))

    def test_nonsense_is_explained(self):
        px = run_sketch("size(100, 100)\nbackground(0)\n", None, 1)
        for sk, kw in ((px, {}), (self.sk, {"paper": "A99"}), (self.sk, {"paper": "A4", "border": 200}), (self.sk, {"paper": "A5", "width": 400}),
                       (self.sk, {"bleed": 99}), (self.sk, {"width": 9000}), (self.sk, {"mat": "luftig"}), (self.sk, {"mat": "rund"})):
            with self.assertRaises(PrintJobError):
                layout.plan(sk, **kw)

    def test_passepartout(self):
        lay = layout.plan(self.sk, paper="40 × 50 cm", border=60, mat="luftig")
        m = lay.mat
        self.assertGreater(m["opening"][2], lay.w)
        self.assertGreaterEqual(m["frame"][0], lay.page_w)
        self.assertAlmostEqual(m["top"] + m["bottom"] + m["opening"][3], m["frame"][1], places=0)
        self.assertGreater(m["bottom"], m["top"])
        self.assertLess(layout.plan(self.sk, paper="A3", mat="knapp").mat["opening"][2], 420)

    def test_bleed(self):
        self.assertEqual(sheet(bleed=3).edge, "weiter")                              # nothing ends at the edge
        framed = SIMPLE + "no_fill()\nrect(0, 0, 200, 100)\n"
        self.assertEqual(sheet(framed, bleed=3).edge, "zoom")
        s = sheet(bleed=3)
        self.assertEqual(s.pixels(254), (2060, 1060))
        a = sheet(SIMPLE + "no_stroke()\nfill(0)\nrect(0, 0, 20, 100)\n", edge="mirror", bleed=10).image(25.4)
        self.assertLess(a[60, 0].max(), 0.05)
        self.assertEqual(a.shape, (120, 220, 3))

    def test_white_border_and_part_of_the_sheet(self):
        s = sheet(border=20)
        a = s.image(50.8)
        self.assertTrue((a[:38] == 1).all())
        self.assertLess(a[140, 240, 1], 0.4)
        np.testing.assert_allclose(s.image(50.8, (100, 60, 300, 200)), a[60:200, 100:300], atol=0.02)


@needs
class Pdf(unittest.TestCase):
    def write(self, sh, **kw):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.pdf"
            std = kw.pop("standard", "x4")
            info = write_pdf(path, sh, std, None if std == "rgb" else color.load_profile("fogra39"), **kw)
            data = path.read_bytes()
            self.assertEqual(info["bytes"], len(data))
            return data, info

    def boxes(self, data):
        return {k: [float(v) / 72 * 25.4 for v in re.search(rb"/%s \[([^\]]+)\]" % k.encode(), data).group(1).split()]
                for k in ("MediaBox", "BleedBox", "TrimBox")}

    def test_x4(self):
        data, info = self.write(sheet(bleed=3), title="Ä (Titel)", artist="Mara & Co", marks=True)
        self.assertTrue(info["vector"])
        self.assertTrue(data.startswith(b"%PDF-1.6"))
        for part in (b"/S /GTS_PDFX", b"/OutputConditionIdentifier (FOGRA39)", b"/DestOutputProfile", b"<pdfxid:GTS_PDFXVersion>PDF/X-4<",
                     b"/Trapped /False", b"/ID [<", b"/CreationDate", b"/ModDate", b"Mara &amp; Co", b"/Separation /All"):
            self.assertIn(part, data)
        b = self.boxes(data)
        np.testing.assert_allclose(b["TrimBox"], [13, 13, 213, 113], atol=0.01)
        np.testing.assert_allclose(b["BleedBox"], [10, 10, 216, 116], atol=0.01)
        c = content(data)
        self.assertNotIn(b" rg", c)                                    # nothing in RGB
        self.assertIn(b"0 0 0 1 K", c)                                 # thin black line: black ink only
        for text in (b"/Font", b"/Encrypt", b"/JavaScript"):
            self.assertNotIn(text, data)

    def test_x1a_has_no_transparency(self):
        glass = SIMPLE + 'fill(color("#0000ff").alpha(0.5))\ncircle(80, 40, 30)\n'
        data, info = self.write(sheet(glass), standard="x1a", dpi=100)
        self.assertEqual((info["vector"], info["reason"]), (False, "Transparenz"))
        self.assertIn(b"/GTS_PDFXVersion (PDF/X-1a:2003)", data)
        for part in (b"/SMask", b"/ca ", b"/Group"):
            self.assertNotIn(part, data)
        self.assertTrue(self.write(sheet(glass))[1]["vector"])         # X-4 allows it

    def test_own_printer_gets_rgb(self):
        data, _ = self.write(sheet(border=10), standard="rgb")
        self.assertNotIn(b"CMYK", data)
        self.assertNotIn(b"PDF/X", data)
        self.assertIn(b"/ICCBased", data)

    def test_needs_a_press_profile(self):
        with self.assertRaises(PrintJobError):
            write_pdf("/dev/null", sheet(), "x4", None)

    def test_looks_the_same_as_the_picture(self):
        try:
            import pypdfium2
        except ImportError:
            self.skipTest("braucht pypdfium2")
        src = 'size(200, 100, "mm")\nbackground(linear_gradient(0, 0, 200, 0, ["#203050", "#f0c090"]))\nno_stroke()\n' \
              'fill(radial_gradient(100, 50, 30, ["#ffffff", "#c02020"]))\ncircle(100, 50, 60)\nfill(color("#00a050").alpha(0.5))\nrect(20, 20, 60, 30)\n' \
              'fill(0)\ntext_size(14)\ntext("Druck", 120, 88)\nno_fill()\nstroke("#104080")\nstroke_weight(3)\nwith push():\n    rotate(0.1)\n    rect(30, 10, 120, 60)\n'
        sh = sheet(src, border=10)
        want = sh.image(72)
        for kw in ({}, {"vector": False, "dpi": 200}):
            data, info = self.write(sh, standard="rgb", **kw)
            self.assertEqual(info["vector"], not kw)
            got = np.asarray(pypdfium2.PdfDocument(data)[0].render(scale=1).to_pil().convert("RGB"), np.float32) / 255
            h, w = min(got.shape[0], want.shape[0]), min(got.shape[1], want.shape[1])
            self.assertLess(float(np.abs(got[:h, :w] - want[:h, :w]).mean()), 0.02)


@needs
class Job(unittest.TestCase):
    def test_lab(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = make_print({"source": SIMPLE, "settings": {"target": "labor", "dpi": 100, "artist": "Mara", "number": "2/3", "caption": "gedruckt",
                                                               "proof": True, "certificate": "alle", "register": True, "ap": 1}}, Path(tmp) / "werk_druck", "werk")
            names = {f.relative_to(tmp).as_posix() for f in Path(tmp).rglob("*") if f.is_file()}
            self.assertEqual(names, {f"werk_druck/{n}" for n in ("werk_24x14cm.tif", "werk_probedruck.tif", "werk_auflage.csv", "werk_druckauftrag.txt",
                                                                    *(f"zertifikate/werk_zertifikat_{i}.pdf" for i in (1, 2, 3)))})
            self.assertEqual((res["width"], res["height"]), (945, 551))
            text = (Path(tmp) / "werk_druck/werk_druckauftrag.txt").read_text("utf-8-sig")
            self.assertIn("24 × 14 cm", text)
            self.assertIn("Originalgröße", text)
            path = Path(tmp) / "werk_druck/werk_auflage.csv"
            rows = path.read_text("utf-8-sig").splitlines()
            self.assertEqual(len(rows), 5)
            path.write_text("verkauft an Mara", "utf-8")                   # a filled-in list must survive the next export
            self.assertFalse(sheets.write_register(path, "x", 3, 0, ""))
            self.assertEqual(path.read_text("utf-8"), "verkauft an Mara")
            self.assertEqual(make_zip(Path(tmp) / "werk_druck").name, "werk_druck.zip")

    def test_print_shop_and_jpeg(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = make_print({"source": SIMPLE, "settings": {"target": "druckerei", "profile": "fogra39", "proof": True}}, tmp, "w")
            self.assertTrue(res["vector"])
            self.assertEqual([f.name for f in sorted(Path(tmp).glob("*.pdf"))], ["w_20x10cm.pdf", "w_probedruck.pdf"])
            make_print({"source": SIMPLE, "settings": {"target": "labor", "format": "jpeg", "space": "srgb", "dpi": 100, "border": 0}}, tmp, "j")
            with Image.open(Path(tmp) / "j_20x10cm.jpg") as im:
                self.assertEqual(im.size, (787, 394))
                self.assertEqual(im.info["icc_profile"], color.rgb_profile("srgb"))

    def test_animation_frame(self):
        src = 'size(100, 100, "mm")\ndef draw():\n    background(255)\n    fill(0)\n    rect(0, 0, frame_count, 100)\n'
        self.assertEqual(run_sketch(src, None, 1, 9).items[-1].data["w"], 10)
        trail = 'size(100, 100, "mm")\nbackground(255)\ndef draw():\n    circle(frame_count, 5, 2)\n'
        self.assertEqual(sum(i.kind == "ellipse" or i.kind == "circle" for i in run_sketch(trail, None, 1, 4).items), 5)

    def test_shaders_are_computed_in_print_size(self):
        from plotart.prints.job import print_resolution
        from plotart.sketch.export import shader_scale
        sk = run_sketch(SIMPLE, None, 1)
        normal = shader_scale(sk)
        with print_resolution(4000):
            self.assertEqual(shader_scale(sk), 20)
        self.assertEqual(shader_scale(sk), normal)

    def test_errors_are_readable(self):
        with tempfile.TemporaryDirectory() as tmp:
            for source, settings, words in (("kreis(", {}, "Fehler"), ("size(9, 9)\n", {}, "zeichnet nichts"), (SIMPLE, {"target": "mond"}, "Ziel"),
                                            (SIMPLE, {"dpi": 5000}, "Auflösung"), (SIMPLE, {"certificate": "eins"}, "Exemplar"),
                                            (SIMPLE, {"number": "9/3"}, "Auflage"), (SIMPLE, {"border": "viel"}, "Ungültig"),
                                            (SIMPLE, {"border": float("nan")}, "Ungültig"), (SIMPLE, {"caption": "gedruckt", "border": 2}, "Rand")):
                with self.assertRaisesRegex(PrintJobError, words):
                    make_print({"source": source, "settings": settings}, tmp)
        self.assertEqual(Settings.read({"target": "druckerei", "profile": ""}).profile, "fogra51")

    def test_checks(self):
        def find(source, **settings):
            return {c["title"]: c["level"] for c in preview({"source": source, "settings": settings, "size": 300})["checks"]}
        self.assertEqual(find(SIMPLE)["Auflösung"], "ok")
        self.assertEqual(find(SIMPLE.replace("0.5", "0.02"))["Sehr dünne Linien"], "warnung")
        self.assertEqual(find(SIMPLE, target="druckerei", profile="fogra39", bleed=0)["Beschnitt fehlt"], "fehler")
        self.assertIn("Nicht druckbare Farben", find('size(90, 90, "mm")\nbackground(0, 255, 0)\n', profile="fogra39"))
        photo = 'size(300, 300, "mm")\nimage(create_image(100, 100, "#808080"), 0, 0, 300, 300)\n'
        self.assertEqual(find(photo)["Bilder zu grob"], "fehler")
        self.assertIn("Sehr kleine Schrift", find(SIMPLE + 'fill(0)\ntext_size(1)\ntext("a", 20, 20)\n'))

    def test_preview_views(self):
        base = {"source": SIMPLE, "settings": {"profile": "fogra47", "border": 10}, "size": 220}
        pics = {}
        for view in ("normal", "druck", "papier", "warnung"):
            r = preview({**base, "view": view})
            pics[view] = np.asarray(Image.open(io.BytesIO(base64.b64decode(r["png_base64"]))).convert("RGB")).astype(int)
        self.assertEqual(pics["normal"].shape, (120, 220, 3))
        self.assertEqual(pics["normal"][2, 2].tolist(), [255, 255, 255])
        self.assertLess(pics["papier"][2, 2].min(), 252)                # paper is never pure white
        self.assertGreater(np.abs(pics["druck"] - pics["normal"]).max(), 10)


@needs
class Program(unittest.TestCase):
    def test_command_line(self):
        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}               # Windows would use the console code page
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run([sys.executable, "-m", "plotart", "druck", "243", "-o", tmp, "--ziel", "druckerei", "--profil", "fogra39",
                                "--ordner", tmp], capture_output=True, text=True, cwd=ROOT, encoding="utf-8", env=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(len(list(Path(tmp).rglob("*.pdf"))), 1)
            r = subprocess.run([sys.executable, "-m", "plotart", "druck", "243", "--papier", "A77"], capture_output=True, text=True, cwd=ROOT, encoding="utf-8", env=env)
            self.assertEqual(r.returncode, 1)
            self.assertIn("A77", r.stderr)

    def test_studio_server(self):
        from http.server import ThreadingHTTPServer

        from plotart import web
        with tempfile.TemporaryDirectory() as tmp:
            class H(web.Handler):
                worker, sketches, jobs = web.SketchWorker(30), web.SketchFolder(Path(tmp)), {}

                def log_message(self, *a):
                    pass
            srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
            threading.Thread(target=srv.serve_forever, daemon=True).start()

            def call(cmd, **body):
                req = urllib.request.Request(f"http://127.0.0.1:{srv.server_port}/api/{cmd}", json.dumps(body).encode(), {"Content-Type": "application/json"})
                try:
                    return json.load(urllib.request.urlopen(req, timeout=60))
                except urllib.error.HTTPError as exc:
                    return json.load(exc)
            try:
                self.assertEqual(set(call("print_options")["targets"]), {"labor", "druckerei", "drucker"})
                self.assertIn("png_base64", call("print_preview", source=SIMPLE, settings={}, size=300))
                self.assertIn("Papierformat", call("print_preview", source=SIMPLE, settings={"paper": "A77"})["error"])
                self.assertIn("error", call("print_profile_fetch", id="fogra39"))
                self.assertIn("error", call("print_profile_add", name="a.icc", data="####"))
            finally:
                srv.shutdown()
                srv.server_close()
                H.worker.close()


if __name__ == "__main__":
    unittest.main()
