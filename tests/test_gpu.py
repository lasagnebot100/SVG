"""GPU particles and fractal clouds: WebGPU (wgpu-py) and the numpy fallback must draw the same picture."""
import contextlib
import io
import os
import re
import unittest
from pathlib import Path
from unittest import mock

from plotart.sketch import gpu, run_sketch
from plotart.sketch.animation import Animation

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "plotart" / "sketch" / "examples"
try:
    import numpy as np
except ImportError:
    np = None
HAS_GPU = np is not None and gpu.backend() is not None
CPU = mock.patch.dict(os.environ, {"PLOTART_GPU": "cpu"})


def pixels(raw, w, h):
    return np.frombuffer(raw, np.uint8).reshape(h, w, 4).astype(float)


def soft(img, k=8):
    """Block averages: single points may land one pixel further, the picture must not change."""
    h, w = img.shape[0] // k * k, img.shape[1] // k * k
    return img[:h, :w].reshape(h // k, k, w // k, k, 4).mean((1, 3))


@unittest.skipIf(np is None, "numpy fehlt")
class CpuTests(unittest.TestCase):
    def setUp(self):
        CPU.start()
        self.addCleanup(CPU.stop)

    def particles(self, n=4000, **kw):
        return gpu.GPUParticles(n, 200, 100, **kw)

    def test_forces(self):
        p = self.particles(1, start=[(50, 50)], drag=1.0, bounds="offen").gravity(0, 1)
        p.step(3)
        self.assertEqual(p._state[0].tolist(), [50, 56, 0, 3])
        p = self.particles(1, start=[(50, 50)], bounds="offen").attract(150, 50, 1, radius=100).step()
        self.assertGreater(p._state[0][0], 50)
        self.assertAlmostEqual(p._state[0][1], 50)
        p = self.particles(1, start=[(50, 50)], bounds="offen").swirl(150, 50, 1, radius=100).step()
        self.assertAlmostEqual(p._state[0][0], 50)
        self.assertNotAlmostEqual(p._state[0][1], 50)
        p = self.particles(500, bounds="offen").curl(1, scale=50).step(20)
        far = np.abs(p._state[:, :2] - p.home).mean()
        p.clear_forces().go_home(0.05).step(200)
        self.assertLess(np.abs(p._state[:, :2] - p.home).mean(), far / 20)

    def test_bounds_and_life(self):
        for bounds in ("rand", "abprallen"):
            p = self.particles(bounds=bounds).gravity(3, 2).step(60)
            self.assertTrue(((p._state[:, :2] >= 0) & (p._state[:, :2] <= (200, 100))).all(), bounds)
        p = self.particles(bounds="offen", life=1).gravity(5, 0).step(3)
        self.assertTrue((p._state[:, :2] == p.home).all())

    def test_curl_noise_has_no_sources(self):
        p = self.particles(1)
        y, x = np.mgrid[0:3:60j, 0:3:60j].astype(np.float32)
        d = 3 / 59
        gx, gy = p._noise_gradient(x, y, 0.3, 5)
        vx, vy = gy, -gx
        div = np.gradient(vx, d, axis=1) + np.gradient(vy, d, axis=0)
        self.assertLess(np.abs(div[2:-2, 2:-2]).mean(), 0.1 * np.abs(np.gradient(vx, d, axis=1)).mean())

    def test_picture(self):
        p = self.particles(1, start=[(50.5, 20.5)], colors=["#ff0000"])
        img = pixels(p.render(200, 100, background="#0000ff", brightness=50), 200, 100)
        self.assertEqual(img[20, 50].tolist(), [255, 0, 0, 255])
        self.assertEqual(img[60, 50].tolist(), [0, 0, 255, 255])
        clear = pixels(p.render(200, 100), 200, 100)
        self.assertEqual(clear[60, 50, 3], 0)                           # without a background: transparent
        p._state[0, 0] = 100.5
        img = pixels(p.render(200, 100, trail=0.9, brightness=50), 200, 100)
        self.assertGreater(img[20, 50, 3], 0)                           # trail
        self.assertGreater(img[20, 100, 3], 0)

    def test_seed_and_limit(self):
        import random
        a, b, c = (self.particles(rng=random.Random(s)).curl().step(5).render(50, 25) for s in (1, 1, 2))
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(gpu.limit_count(1_000_000, "x"), gpu.CPU_LIMIT)
        self.assertIn("Keine Grafikkarte", out.getvalue())
        w, h = gpu.picture_size(20000, 10000, 2)
        self.assertLessEqual(w * h, gpu.MAX_PIXELS)
        self.assertAlmostEqual(w / h, 2, places=2)

    def test_messages(self):
        for code, text in (
                ('create_gpu_particles(10, start="nix")', "zufall"), ("create_gpu_particles(0)", "mindestens 1"),
                ("create_gpu_particles(9_000_000)", "höchstens 8 Millionen"), ('create_gpu_particles(9, bounds="x")', "abprallen"),
                ('create_gpu_particles(9, wgsl="fn x() {}")', "fn force"),
                ('create_gpu_particles(9, wgsl="fn force() {}")', "nur auf der Grafikkarte"),
                ('create_fractal_form("nix")', "schwamm"), ("create_fractal_form([(2, (0, 0, 0), (0, 0, 0))])", "Verkleinerung"),
                ("create_fractal_form([1])", "Jede Abbildung"), ('draw_fractal_cloud("schwamm")', "create_fractal_form")):
            r = run_sketch("size(50, 50)\n" + code)
            self.assertIsNotNone(r["error"], code)
            self.assertEqual(r["error"]["line"], 2)
            self.assertIn(text, r["error"]["message"])

    def test_menger_sponge(self):
        mats = gpu._matrices(gpu.FractalForm.make("schwamm"), None, 0)
        p, c = gpu._chaos(np, mats, 5000, 3)
        self.assertLessEqual(np.abs(p).max(), 1.0001)
        self.assertFalse(((np.abs(p) < 0.33).sum(1) >= 2).any())        # the three tunnels are empty
        self.assertTrue((c >= 0).all() and (c <= 1).all())

    def test_morph_ends(self):
        import random
        a, b = gpu.FractalForm.make("tetraeder"), gpu.FractalForm.make("zufall", 6, random.Random(4))
        np.testing.assert_allclose(gpu._matrices(a, b, 0), gpu._matrices(a, None, 0))
        np.testing.assert_allclose(gpu._matrices(a, b, 1), gpu._matrices(b, None, 0), atol=1e-6)

    def test_examples(self):
        paths = [p for p in sorted(EXAMPLES.glob("12?_gpu_*.py"))]
        self.assertEqual(len(paths), 5)
        for path in paths:
            with self.subTest(path.name):
                if "bild" in path.name:
                    try:
                        import PIL  # noqa: F401
                    except ImportError:
                        continue
                a = Animation(path.read_text(encoding="utf-8"),
                              params={"Teilchen": 50_000, "Punkte": 50_000})
                a.next_frame()
                self.assertTrue(a.next_frame().items)


class MessageTests(unittest.TestCase):
    def test_wgsl_errors(self):
        self.assertEqual(str(gpu._wgsl_error("Shader '' parsing error: no definition in scope for identifier: `x`\n"
                                             "  ┌─ wgsl:3:5\n")),
                         "WGSL-Fehler in Zeile 3: no definition in scope for identifier: `x`")
        self.assertEqual(str(gpu._wgsl_error("7:2 error: unresolved value 'x'")),
                         "WGSL-Fehler in Zeile 7: unresolved value 'x'")

    def test_browser_requests_gpu_first(self):
        for f in ("tools/build_web.py", "plotart/viewer.py"):
            rx = re.search(r"/(gpu_\?\(.+?)/i\.test", (ROOT / f).read_text(encoding="utf-8")).group(1)
            for call in ("create_gpu_particles(", "createGpuParticles(", "draw_fractal_cloud(", "createFractalForm("):
                self.assertRegex(call, "(?i)" + rx)


@unittest.skipUnless(HAS_GPU, "kein WebGPU (wgpu und Grafiktreiber)")
class GpuTests(unittest.TestCase):
    def both(self, make):
        a = make()
        with CPU:
            b = make()
        return a, b

    def assertSame(self, make, w, h, limit):
        a, b = (soft(pixels(x, w, h)) for x in self.both(make))
        self.assertGreater(b.std(), 5)                                  # there is something to compare
        self.assertLess(np.abs(a - b).mean(), limit)

    def test_particles_match_numpy(self):
        for kw in ({}, {"bounds": "abprallen", "life": 20}, {"bounds": "offen", "start": "kreis", "colors": ["red", "blue"]}):
            def make():
                p = gpu.GPUParticles(20000, 160, 120, **kw)
                p.curl(0.2, 60).attract(40, 40, 0.3, 30).swirl(110, 70, 0.4, 40).gravity(0.02, 0.01).go_home(0.002)
                p.render(160, 120)
                p.step(12)
                return p.render(160, 120, background="#102030", trail=0.5, brightness=0.6, glow=0.2)
            with self.subTest(kw):
                self.assertSame(make, 160, 120, 1.5)

    def test_cloud_matches_numpy(self):
        import random
        a, b = gpu.FractalForm.make("schwamm"), gpu.FractalForm.make("zufall", 5, random.Random(2))
        for morph in (0, 0.4):
            with self.subTest(morph):
                self.assertSame(lambda: gpu.render_cloud(a, b, morph, 160, 120, 60000, 1, rotate=(0.4, 0.7, 0.1),
                                                         background="#100818"), 160, 120, 1.5)

    def test_own_wgsl_and_error_line(self):
        src = ('size(100, 100)\np = create_gpu_particles(100, start=[(20, 50)], bounds="offen", wgsl="""\n'
               'fn force(pos: vec2f, vel: vec2f, time: f32, id: u32) -> vec2f {\n  return vec2f(%s, 0.0);\n}""")\n'
               'p.step(5)\ndraw_gpu_particles(p)')
        r = run_sketch(src % "1.0")
        self.assertIsNone(r["error"], r["error"])
        bad = run_sketch(src % "nope")
        self.assertIsNotNone(bad["error"])
        self.assertEqual(bad["error"]["line"], 6)
        self.assertIn("in Zeile 3", bad["error"]["message"])
        self.assertIn("nope", bad["error"]["message"])

    def test_large_run(self):
        p = gpu.GPUParticles(2_000_000, 400, 400).curl().step()
        self.assertGreater(pixels(p.render(400, 400), 400, 400)[..., 3].mean(), 50)


if __name__ == "__main__":
    unittest.main()
