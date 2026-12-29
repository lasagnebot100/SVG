"""Build the standalone web app (no server needed – Python runs in the browser via Pyodide).

    python3 tools/build_web.py                 # → site/ (Studio, Generatoren, backend.js, vendor/)
    python3 tools/build_web.py --out public --pyodide-url https://…/pyodide/v0.26.4/full/

The result is a static folder that can be hosted anywhere (GitHub Pages, Netlify, …)
and opened on iPad, phone or desktop.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "plotart"
STATIC = PKG / "static"
DEFAULT_PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/"
PAGES = {"studio.html": "index.html", "generators.html": "generatoren.html", "lernen.html": "lernen.html"}

WORKER_JS = r"""
let py = null;
self.onmessage = async (e) => {
  const { id, cmd, arg } = e.data;
  try {
    if (cmd === "init") {
      self.postMessage({ progress: "Python wird geladen …" });
      importScripts(arg.url + "pyodide.js");
      py = await loadPyodide({ indexURL: arg.url });
      self.postMessage({ progress: "plotart wird eingerichtet …" });
      for (const [path, src] of Object.entries(arg.files)) {
        const full = "/home/pyodide/" + path;
        py.FS.mkdirTree(full.substring(0, full.lastIndexOf("/")));
        py.FS.writeFile(full, src);
      }
      py.runPython("import sys; sys.path.insert(0, '/home/pyodide'); from plotart import bridge");
      self.postMessage({ id, result: true });
    } else {
      let gpu = false;
      if (/^(sketch_|learn_run|learn_project)/.test(arg.cmd) || arg.cmd === "anim_frames" || arg.cmd === "anim_live") {
        // load numpy, Pillow, … automatically when a sketch imports them
        const source = JSON.parse(arg.body).source || "";
        await py.loadPackagesFromImports(source, {
          messageCallback: (msg) => self.postMessage({ progress: msg }),
          errorCallback: (msg) => self.postMessage({ progress: msg }),
        });
        // plotart's image functions use Pillow internally (not visible as an import in the sketch)
        if (/load_image|webcam\(|create_image|to_image\(|capture\(|pixel_sort\(|channel_shift\(|slice_shift\(|jpeg_glitch\(|data_glitch\(|Datamosh\(|noise_smear\(|SlitScan\(|stipple\(|snapshot\(|apply_shader|filter\(|load_svg|draw_svg|text_paths|text_shape/.test(source)) {
          await py.loadPackage("pillow", { messageCallback: (msg) => self.postMessage({ progress: msg }) });
        }
        if (/reaction_diffusion\(|mandelbrot\(|julia\(|newton_fractal\(|Physarum\(|ParticleLife\(|PrimordialParticles\(|Lenia\(|SmoothLife\(|Automaton\(|Automaton3D\(|FallingSand\(|sandpile\(|Snowflake\(|voxel_mesh\(|Terrain\(|planet_image\(|Lightning\(|Fluid\(|minimal_surface\(|metaballs\(|isosurface\(|SurfaceGrowth\(|PhaseSeparation\(|Photogram\(|InkPaper\(|surface_points\(|glass_lights\(|pixel_sort\(|channel_shift\(|slice_shift\(|jpeg_glitch\(|data_glitch\(|Datamosh\(|noise_smear\(|SlitScan\(|stipple\(|domain_coloring\(|domain_warp\(|density\(|colorize\(/.test(source)) {
          await py.loadPackage("numpy", { messageCallback: (msg) => self.postMessage({ progress: msg }) });
        }
        if (/shape_union|shape_difference|shape_intersection|offset_shape|draw_geometry|fill_lines\(/.test(source)) {
          await py.loadPackage("shapely", { messageCallback: (msg) => self.postMessage({ progress: msg }) });
        }
        // GPU particles: numpy, and the graphics card must be requested before the (synchronous) sketch runs
        if (/gpu_?(particles|info)|fractal_?(form|cloud)|_galaxy/i.test(source)) {
          gpu = true;
          await py.loadPackage("numpy", { messageCallback: (msg) => self.postMessage({ progress: msg }) });
          await py.runPythonAsync("from plotart.sketch import gpu as _gpu; await _gpu.prepare()");
        }
      }
      py.globals.set("_cmd", arg.cmd);
      py.globals.set("_arg", arg.body);
      const result = py.runPython("bridge.call_json(_cmd, _arg)");
      if (gpu) {                                       // browsers report WGSL errors only afterwards
        const problem = await py.runPythonAsync("await _gpu.check()");
        if (problem) throw new Error(problem);
      }
      self.postMessage({ id, result });
    }
  } catch (err) {
    self.postMessage({ id, error: String((err && err.message) || err) });
  }
};
"""

BACKEND_JS = r"""
window.PLOTART_BACKEND = (() => {
  const be = { standalone: true, onProgress: null };
  const pending = new Map();
  let nextId = 1, worker = null, ready = null;

  function start() {
    worker = new Worker(URL.createObjectURL(new Blob([WORKER_SRC], { type: "text/javascript" })));
    worker.onmessage = (e) => {
      const m = e.data;
      if (m.progress) { if (be.onProgress) be.onProgress(m.progress); return; }
      const p = pending.get(m.id);
      pending.delete(m.id);
      if (p) m.error ? p.reject(new Error(m.error)) : p.resolve(m.result);
    };
    worker.onerror = (e) => {
      const msg = e.message || "Worker-Fehler";
      for (const p of pending.values()) p.reject(new Error(msg));
      pending.clear();
      if (be.onProgress) be.onProgress("Fehler: " + msg);
    };
    // absolute URL: relative paths would resolve against the worker's blob: URL
    ready = send("init", { url: new URL(PYODIDE_URL, location.href).href, files: FILES });
  }
  function send(cmd, arg) {
    return new Promise((resolve, reject) => {
      const id = nextId++;
      pending.set(id, { resolve, reject });
      worker.postMessage({ id, cmd, arg });
    });
  }
  async function raw(cmd, body) {
    await ready;
    const out = JSON.parse(await send("call", { cmd, body: JSON.stringify(body) }));
    if (out.error) throw new Error(out.error);
    return out;
  }
  // while a render is running keep only the newest request (sliders fire many)
  const lanes = {};
  async function coalesced(cmd, body) {
    const lane = lanes[cmd] || (lanes[cmd] = { busy: false, queued: null });
    if (lane.busy) {
      if (lane.queued) lane.queued.reject(new Error("veraltet"));
      return new Promise((resolve, reject) => { lane.queued = { body, resolve, reject }; });
    }
    lane.busy = true;
    try { return await raw(cmd, body); }
    finally {
      lane.busy = false;
      if (lane.queued) { const q = lane.queued; lane.queued = null; coalesced(cmd, q.body).then(q.resolve, q.reject); }
    }
  }
  be.schema = () => raw("schema", {});
  be.call = (cmd, body) => (cmd === "render" || cmd === "sketch_run") ? coalesced(cmd, body) : raw(cmd, body);
  // stop a runaway sketch: kill the Python worker and start a fresh one
  be.cancel = () => {
    worker.terminate();
    for (const p of pending.values()) p.reject(new Error("Abgebrochen"));
    pending.clear();
    for (const lane of Object.values(lanes)) { lane.busy = false; lane.queued = null; }
    start();
  };
  start();
  return be;
})();
"""


def python_files() -> dict[str, str]:
    files = {}
    for path in sorted([*PKG.rglob("*.py"), PKG / "CHANGELOG.md", PKG / "sketch/hershey.json", PKG / "machines/player.html", *(p for e in ("pde", "js", "R", "kt", "scad", "cpp", "ts") for p in PKG.glob(f"languages/examples/*.{e}"))]):
        if "__pycache__" in path.parts:
            continue
        files[path.relative_to(ROOT).as_posix()] = path.read_text(encoding="utf-8")
    for path in sorted((PKG / "embed").rglob("*")):           # templates for embedding (React component, starter project)
        if path.is_file() and path.suffix != ".py" and not {"__pycache__", "node_modules"} & set(path.parts):
            files[path.relative_to(ROOT).as_posix()] = path.read_text(encoding="utf-8")
    return files


def script_json(obj) -> str:
    """JSON that is safe inside JavaScript (also inside a <script> element)."""
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def make_icons(out: Path) -> list[str]:
    """Render app icons from the pixel-grid generator (needs Pillow; skipped otherwise)."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return []
    import sys
    sys.path.insert(0, str(ROOT))
    from plotart import render

    d = render("blocks", {"cols": 12, "profile": "center", "profile_mix": 0.7}, seed=7,
               settings={"paper": "Quadrat 30", "margin": 40, "pen_width": 1.2})
    names = []
    for size, name in ((512, "icon-512.png"), (180, "apple-touch-icon.png")):
        s = size / d.width
        img = Image.new("RGB", (size, size), "#fbfaf7")
        draw = ImageDraw.Draw(img)
        for p in d.all_paths():
            draw.line([(x * s, y * s) for x, y in p], fill="#1f5fbf",
                      width=max(1, round(d.pen_width * s)))
        img.save(out / name)
        names.append(name)
    return names


def build(out: Path, pyodide_url: str) -> Path:
    if not pyodide_url.endswith("/"):
        pyodide_url += "/"
    out.mkdir(parents=True, exist_ok=True)

    icons = make_icons(out)
    head = ['<link rel="manifest" href="manifest.webmanifest">']
    if icons:
        head.append('<link rel="apple-touch-icon" href="apple-touch-icon.png">')
        head.append('<link rel="icon" href="icon-512.png">')
    manifest = {
        "name": "plotart – generative Kunst mit Python",
        "short_name": "plotart",
        "start_url": ".",
        "display": "standalone",
        "background_color": "#f3f4f5",
        "theme_color": "#f3f4f5",
        "icons": [{"src": "icon-512.png", "sizes": "512x512", "type": "image/png"}] if icons else [],
    }
    (out / "manifest.webmanifest").write_text(json.dumps(manifest, ensure_ascii=False, indent=2),
                                              encoding="utf-8")

    backend = (
        f"const PYODIDE_URL = {script_json(pyodide_url)};\n"
        f"const FILES = {script_json(python_files())};\n"
        f"const WORKER_SRC = {script_json(WORKER_JS)};\n"
        f"{BACKEND_JS}"
    )
    (out / "backend.js").write_text(backend, encoding="utf-8")

    for src, dst in PAGES.items():
        html = (STATIC / src).read_text(encoding="utf-8")
        # lernen.html loads backend.js itself, and not at all inside the Studio, which already has it running
        marker = "lernen.js" if src == "lernen.html" else "<script src=\"backend.js\"></script>"
        if marker not in html or "</head>" not in html:
            raise SystemExit(f"{src} hat nicht die erwartete Struktur")
        html = html.replace("</head>", "\n".join(head) + "\n</head>", 1)
        (out / dst).write_text(html, encoding="utf-8")
    shutil.copy2(STATIC / "ausgabe.html", out / "ausgabe.html")    # output window: no Python needed
    for name in ("icons.svg", "LIZENZEN.txt", *(p.name for p in [*STATIC.glob("*.js"), *STATIC.glob("*.css")])):
        shutil.copy2(STATIC / name, out / name)
    sys.path.insert(0, str(ROOT))
    from plotart.learn import pages
    for name, content in pages().items():                          # courses and error numbers
        (out / name).write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
    for folder in ("fonts", "thumbs", "kurse"):                             # typefaces, preview images of the gallery
        shutil.copytree(STATIC / folder, out / folder, dirs_exist_ok=True)

    vendor = out / "vendor"
    vendor.mkdir(exist_ok=True)
    for f in (STATIC / "vendor").iterdir():
        shutil.copy2(f, vendor / f.name)
    return out / "index.html"


def main():
    for stream in (sys.stdout, sys.stderr):        # Windows: cp1252 when redirected – replace ✓ instead of crashing
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "site"), help="Ausgabeordner (Standard: site/)")
    ap.add_argument("--pyodide-url", default=DEFAULT_PYODIDE, help="Basis-URL der Pyodide-Dateien")
    args = ap.parse_args()
    target = build(Path(args.out), args.pyodide_url)
    size = sum(f.stat().st_size for f in target.parent.rglob("*") if f.is_file())
    print(f"✓ {target.parent} ({size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
