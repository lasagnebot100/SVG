"""Share a sketch as ONE self-contained web page (seed navigation, sliders, PNG/SVG download).

The page follows the layout of the "algorithmic-art" skill viewer (Apache-2.0):
sidebar with Seed → Parameter → Farben → Aktionen, the artwork on the right.
Python runs in the visitor's browser via Pyodide (loaded from a CDN, so the page
needs internet once); plotart and the sketch are embedded in the file.

    python -m plotart sketch meine.py --html      → meine_1.html
    Studio: Export › „Als Web-Seite“

The same file also works inside an <iframe> on other websites (see plotart/embed):

    seite.html?embed=1                 only the artwork, no sidebar, transparent background
      &controls=1                      small buttons for pause and a new variation
      &start=click                     Python is loaded only after a click
      &seed=7&params={"Anzahl":12}     other start values (params: URL-encoded JSON)

The surrounding page talks to it with postMessage – see "embedding" in the script below.
"""
from __future__ import annotations

import ast
import html
import json
from pathlib import Path

PKG = Path(__file__).resolve().parent
PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/"
_SKIP_DIRS = {"blender", "embed", "touchdesigner", "examples", "static", "machines", "__pycache__"}
_SKIP_FILES = {"web.py", "cli.py", "__main__.py", "viewer.py", "worker.py", "sketchfiles.py"}


def package_files() -> dict[str, str]:
    """plotart's Python sources needed to run sketches in the browser."""
    out = {}
    for p in sorted(PKG.rglob("*.py")):
        rel = p.relative_to(PKG)
        if _SKIP_DIRS & set(rel.parts[:-1]) or p.name in _SKIP_FILES:
            continue
        out["plotart/" + rel.as_posix()] = p.read_text(encoding="utf-8")
    out["plotart/sketch/hershey.json"] = (PKG / "sketch/hershey.json").read_text(encoding="utf-8")
    return out


def sketch_doc(source: str) -> tuple[str, str]:
    """(title, text) from the sketch's docstring: first line = title, rest = description/philosophy."""
    try:
        doc = ast.get_docstring(ast.parse(source)) or ""
    except SyntaxError:
        doc = ""
    lines = doc.strip().splitlines()
    if not lines:
        return "Generative Skizze", ""
    return lines[0].strip(), "\n".join(lines[1:]).strip()


def _js(obj) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def build_viewer(source: str, seed: int = 1, params: dict | None = None, title: str | None = None,
                 description: str | None = None, pyodide_url: str = PYODIDE_URL, poster: str | None = None) -> str:
    """→ HTML text of the stand-alone viewer. `poster`: data URL shown while Python is loading (embed view)."""
    from .sketch.color import USER_PALETTES
    from .sketch.palettes import used_in
    t, d = sketch_doc(source)
    title = title or t
    description = d if description is None else description
    params = {k: v for k, v in (params or {}).items() if not k.startswith("__") or k == "__layers__"}
    paras = "".join(f"<p>{html.escape(p)}</p>" for p in description.split("\n\n") if p.strip())
    page = TEMPLATE
    for key, val in {
        "%%TITLE%%": html.escape(title),
        "%%DESCRIPTION%%": paras or '<p>Jeder Seed ergibt ein anderes Bild – derselbe Seed immer dasselbe.</p>',
        "%%SOURCE%%": _js(source),
        "%%SEED%%": _js(int(seed)),
        "%%PARAMS%%": _js(params),
        "%%PALETTES%%": _js(used_in(source, params, USER_PALETTES)),
        "%%FILES%%": _js(package_files()),
        "%%PYODIDE%%": _js(pyodide_url),
        "%%POSTER%%": _js(poster),
    }.items():
        page = page.replace(key, val)
    return page


TEMPLATE = r"""<!DOCTYPE html>
<!-- Erzeugt mit plotart. Layout nach der Viewer-Vorlage des „algorithmic-art“-Skills (Apache-2.0). -->
<html lang="de">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>%%TITLE%%</title>
<script>
const QUERY = new URLSearchParams(location.search), EMBED = QUERY.has("embed");
if (EMBED) document.documentElement.classList.add("embed");      // no Google Fonts on other people's websites
else {
  const link = document.createElement("link"); link.rel = "stylesheet";
  link.href = "https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600&family=Lora:wght@400;500&display=swap";
  document.head.appendChild(link);
}
</script>
<style>
  :root { --dark: #141413; --light: #faf9f5; --mid-gray: #b0aea5; --light-gray: #e8e6dc;
          --orange: #d97757; --blue: #6a9bcc; --green: #788c5d; }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { font-family: 'Poppins', sans-serif; background: linear-gradient(135deg, var(--light) 0%, #f5f3ee 100%);
         min-height: 100vh; color: var(--dark); }
  .container { display: flex; min-height: 100vh; padding: 20px; gap: 20px; }
  .sidebar { width: 320px; flex-shrink: 0; background: rgba(255,255,255,.95); backdrop-filter: blur(10px);
             padding: 24px; border-radius: 12px; box-shadow: 0 10px 30px rgba(20,20,19,.1);
             overflow-y: auto; overflow-x: hidden; max-height: calc(100vh - 40px); position: sticky; top: 20px; }
  .sidebar h1 { font-family: 'Lora', serif; font-size: 24px; font-weight: 500; margin-bottom: 8px; }
  .subtitle { color: #77756c; font-size: 13px; margin-bottom: 28px; line-height: 1.5; font-family: 'Lora', serif; }
  .subtitle p + p { margin-top: 8px; }
  .control-section { margin-bottom: 28px; }
  .control-section h3 { font-size: 16px; font-weight: 600; margin-bottom: 14px; display: flex; align-items: center; gap: 8px; }
  .control-section h3::before { content: '•'; color: var(--orange); font-weight: bold; }
  .seed-input { width: 100%; background: var(--light); padding: 12px; border-radius: 8px; font-family: 'Courier New', monospace;
                font-size: 14px; margin-bottom: 12px; border: 1px solid var(--light-gray); text-align: center; }
  .seed-input:focus { outline: none; border-color: var(--orange); box-shadow: 0 0 0 2px rgba(217,119,87,.1); background: #fff; }
  .seed-controls { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 8px; }
  .control-group { margin-bottom: 18px; }
  .control-group label { display: block; font-size: 14px; font-weight: 500; margin-bottom: 8px; }
  .slider-container { display: flex; align-items: center; gap: 12px; }
  .slider-container input[type="range"] { flex: 1; height: 4px; background: var(--light-gray); border-radius: 2px;
                                           outline: none; -webkit-appearance: none; }
  .slider-container input[type="range"]::-webkit-slider-thumb { -webkit-appearance: none; width: 16px; height: 16px;
      background: var(--orange); border-radius: 50%; cursor: pointer; }
  .slider-container input[type="range"]::-moz-range-thumb { width: 16px; height: 16px; background: var(--orange);
      border-radius: 50%; border: none; cursor: pointer; }
  .value-display { font-family: 'Courier New', monospace; font-size: 12px; color: var(--mid-gray); min-width: 60px; text-align: right; }
  .control-group select, .control-group input[type="text"] { width: 100%; padding: 8px; border-radius: 6px;
      border: 1px solid var(--light-gray); background: var(--light); font: inherit; font-size: 14px; }
  .color-group { margin-bottom: 14px; }
  .color-group label { display: block; font-size: 12px; color: var(--mid-gray); margin-bottom: 4px; }
  .color-picker-container { display: flex; align-items: center; gap: 8px; }
  .color-picker-container input[type="color"] { width: 32px; height: 32px; border: none; border-radius: 6px; cursor: pointer; background: none; padding: 0; }
  .color-value { font-family: 'Courier New', monospace; font-size: 12px; color: var(--mid-gray); }
  .button { background: var(--orange); color: #fff; border: none; padding: 10px 16px; border-radius: 6px; font-size: 14px;
            font-weight: 500; cursor: pointer; transition: all .2s ease; width: 100%; font-family: inherit; }
  .button:hover { background: #c86641; transform: translateY(-1px); }
  .button.secondary { background: var(--blue); } .button.secondary:hover { background: #5a8bb8; }
  .button.tertiary { background: var(--green); } .button.tertiary:hover { background: #6b7b52; }
  .button-row { display: flex; gap: 8px; margin-bottom: 8px; } .button-row .button { flex: 1; }
  .canvas-area { flex: 1; display: flex; align-items: center; justify-content: center; min-width: 0; flex-direction: column; gap: 12px; }
  #canvas-container { width: 100%; max-width: 1000px; border-radius: 12px; overflow: hidden;
                      box-shadow: 0 20px 40px rgba(20,20,19,.1); background: #fff; position: relative; }
  #canvas-container svg, #canvas-container canvas { display: block; width: 100% !important; height: auto !important; }
  .loading { display: flex; align-items: center; justify-content: center; font-size: 16px; color: var(--mid-gray);
             min-height: 420px; padding: 24px; text-align: center; }
  .busy { position: absolute; right: 12px; top: 12px; background: rgba(255,255,255,.9); border-radius: 6px; padding: 4px 10px;
          font-size: 12px; color: var(--mid-gray); display: none; } .busy.on { display: block; }
  .note { font-size: 12px; color: var(--mid-gray); }
  .err { color: #b3261e; font-size: 13px; white-space: pre-wrap; font-family: 'Courier New', monospace; }
  canvas.live { cursor: crosshair; outline: none; }
  .poster, .embed-bar, .embed-start { display: none; }
  /* ---- inside an <iframe>: only the artwork, fitted into the frame */
  .embed body { background: transparent; min-height: 0; overflow: hidden; font-family: system-ui, sans-serif; }
  .embed .sidebar { display: none; }
  .embed .container { padding: 0; min-height: 0; }
  .embed .canvas-area { gap: 0; }
  .embed #canvas-container { width: 100vw; height: 100vh; max-width: none; border-radius: 0; box-shadow: none; background: transparent; }
  .embed #art { width: 100%; height: 100%; }
  .embed #canvas-container svg, .embed #canvas-container canvas { height: 100% !important; object-fit: contain; }
  .embed #canvas-container canvas.live { touch-action: pan-y; } .embed #canvas-container canvas.live:focus { touch-action: none; }
  .embed .loading { position: absolute; inset: 0; min-height: 0; }
  .embed .poster:not([hidden]) { display: block; position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; }
  .embed .poster.other { filter: blur(28px) saturate(.8); }        /* start values differ from the picture: only a hint of colour */
  .embed .busy { left: 12px; right: auto; }
  .embed .err:not(:empty) { position: absolute; left: 0; right: 0; bottom: 0; padding: 8px 12px; background: rgba(255,255,255,.94); }
  .embed-bar button, .embed-start { font: 500 14px system-ui, sans-serif; color: #fff; background: rgba(20,20,19,.72); border: 0;
      border-radius: 999px; cursor: pointer; min-height: 40px; padding: 0 16px; }
  .embed-bar button:hover, .embed-start:hover { background: rgba(20,20,19,.92); }
  .embed-bar button:focus-visible, .embed-start:focus-visible { outline: 3px solid #fff; box-shadow: 0 0 0 5px #141413; }
  .embed .embed-bar.on { display: flex; gap: 8px; position: absolute; right: 12px; bottom: 12px; opacity: 0; transition: opacity .2s; }
  .embed body:hover .embed-bar, .embed-bar:focus-within { opacity: 1 !important; }
  @media (hover: none) { .embed .embed-bar.on { opacity: .85; } }
  .embed .embed-start.on { display: block; position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); min-height: 48px; padding: 0 22px; }
  @media (max-width: 700px) { .container { flex-direction: column; } .sidebar { width: 100%; position: static; max-height: none; } }
</style>
</head>
<body>
<div class="container">
  <div class="sidebar">
    <h1>%%TITLE%%</h1>
    <div class="subtitle">%%DESCRIPTION%%</div>

    <div class="control-section">
      <h3>Seed</h3>
      <input type="number" id="seed-input" class="seed-input" min="1" onchange="updateSeed()">
      <div class="seed-controls">
        <button class="button secondary" onclick="previousSeed()">← Zurück</button>
        <button class="button secondary" onclick="nextSeed()">Weiter →</button>
      </div>
      <button class="button tertiary" onclick="randomSeedAndUpdate()">↻ Zufällig</button>
    </div>

    <div class="control-section" id="param-section" hidden>
      <h3>Parameter</h3>
      <div id="params"></div>
    </div>

    <div class="control-section" id="color-section" hidden>
      <h3>Farben</h3>
      <div id="colors"></div>
    </div>

    <div class="control-section">
      <h3>Aktionen</h3>
      <div class="button-row">
        <button class="button" onclick="regenerate()">Neu erzeugen</button>
        <button class="button" onclick="resetParameters()">Zurücksetzen</button>
      </div>
      <div class="button-row">
        <button class="button secondary" onclick="downloadPNG()">PNG laden</button>
        <button class="button secondary" onclick="downloadSVG()">SVG laden</button>
      </div>
    </div>
    <p class="note">Gerechnet mit Python im Browser (Pyodide) · erstellt mit plotart</p>
  </div>

  <div class="canvas-area">
    <div id="canvas-container">
      <div class="loading" id="loading">Python wird geladen …</div>
      <img class="poster" id="poster" alt="" hidden>
      <div class="busy" id="busy">rechnet …</div>
      <div class="embed-bar" id="embed-bar">
        <button type="button" id="embed-play" onclick="setPaused(!state.paused)" hidden>Pause</button>
        <button type="button" onclick="randomSeedAndUpdate()">Neue Variante</button>
      </div>
      <button type="button" class="embed-start" id="embed-start">Werk starten</button>
    </div>
    <div class="err" id="error"></div>
  </div>
</div>

<script>
const SOURCE = %%SOURCE%%;
const FILES = %%FILES%%;
const PYODIDE_URL = %%PYODIDE%%;
const START = { seed: %%SEED%%, params: %%PARAMS%% };
const PALETTES = %%PALETTES%%;
const POSTER = %%POSTER%%;
const publicParams = (o) => Object.fromEntries(Object.entries(o && typeof o === "object" ? o : {}).filter(([k]) => !k.startsWith("__")));
const validSeed = (v) => Number.isInteger(Number(v)) && Number(v) > 0 ? Number(v) : null;
let ownStart = true;                                     // false: the address asks for other start values than the poster shows
if (validSeed(QUERY.get("seed"))) { ownStart = validSeed(QUERY.get("seed")) === START.seed; START.seed = validSeed(QUERY.get("seed")); }
if (QUERY.has("params")) try {
  const p = publicParams(JSON.parse(QUERY.get("params")));
  if (Object.entries(p).some(([k, v]) => START.params[k] !== v)) ownStart = false;
  Object.assign(START.params, p);
} catch (e) { console.warn("plotart: params in der Adresse ist kein gültiges JSON"); }
let state = { seed: START.seed, params: { ...START.params }, specs: [], svg: null, animated: false, paused: false };

// ---------------------------------------------------------------- Python in a worker (UI stays responsive)
const WORKER = `
let py = null, gpu = false;
self.onmessage = async (e) => {
  const { id, cmd, arg } = e.data;
  try {
    if (cmd === "init") {
      importScripts(arg.url + "pyodide.js");
      py = await loadPyodide({ indexURL: arg.url });
      for (const [path, src] of Object.entries(arg.files)) {
        const full = "/home/pyodide/" + path;
        py.FS.mkdirTree(full.substring(0, full.lastIndexOf("/")));
        py.FS.writeFile(full, src);
      }
      await py.loadPackagesFromImports(arg.source);
      if (/load_image|webcam\\(|create_image|to_image\\(|capture\\(|pixel_sort\\(|channel_shift\\(|slice_shift\\(|jpeg_glitch\\(|data_glitch\\(|Datamosh\\(|noise_smear\\(|SlitScan\\(|stipple\\(|snapshot\\(|apply_shader|filter\\(|load_svg|draw_svg|text_shape/.test(arg.source)) await py.loadPackage("pillow");
      if (/shape_union|shape_difference|shape_intersection|offset_shape|draw_geometry|fill_lines\\(/.test(arg.source)) await py.loadPackage("shapely");
      if (/reaction_diffusion\\(|mandelbrot\\(|julia\\(|newton_fractal\\(|Physarum\\(|ParticleLife\\(|PrimordialParticles\\(|Lenia\\(|SmoothLife\\(|Automaton\\(|Automaton3D\\(|FallingSand\\(|sandpile\\(|Snowflake\\(|voxel_mesh\\(|Terrain\\(|planet_image\\(|Lightning\\(|Fluid\\(|minimal_surface\\(|metaballs\\(|isosurface\\(|SurfaceGrowth\\(|PhaseSeparation\\(|Photogram\\(|InkPaper\\(|surface_points\\(|glass_lights\\(|pixel_sort\\(|channel_shift\\(|slice_shift\\(|jpeg_glitch\\(|data_glitch\\(|Datamosh\\(|noise_smear\\(|SlitScan\\(|stipple\\(|domain_coloring\\(|domain_warp\\(|density\\(|colorize\\(/.test(arg.source)) await py.loadPackage("numpy");
      gpu = /gpu_?(particles|info)|fractal_?(form|cloud)|_galaxy/i.test(arg.source);
      if (gpu) await py.loadPackage("numpy");
      py.runPython("import sys; sys.path.insert(0, '/home/pyodide'); from plotart import bridge");
      if (gpu) await py.runPythonAsync("from plotart.sketch import gpu as _gpu; await _gpu.prepare()");
      self.postMessage({ id, result: true });
    } else {
      py.globals.set("_cmd", cmd); py.globals.set("_arg", arg);
      const result = py.runPython("bridge.call_json(_cmd, _arg)");
      const problem = gpu ? await py.runPythonAsync("await _gpu.check()") : "";
      if (problem) throw new Error(problem);
      self.postMessage({ id, result });
    }
  } catch (err) { self.postMessage({ id, error: String((err && err.message) || err) }); }
};`;
const worker = new Worker(URL.createObjectURL(new Blob([WORKER], { type: "text/javascript" })));
const pending = new Map(); let nextId = 1;
worker.onmessage = (e) => { const p = pending.get(e.data.id); pending.delete(e.data.id);
  if (p) e.data.error ? p.reject(new Error(e.data.error)) : p.resolve(e.data.result); };
function send(cmd, arg) { return new Promise((resolve, reject) => { const id = nextId++; pending.set(id, { resolve, reject }); worker.postMessage({ id, cmd, arg }); }); }
let ready = null;                                        // Python is loaded with the first call
function boot() { return ready ||= send("init", { url: PYODIDE_URL, files: FILES, source: SOURCE }); }
async function call(cmd, body) { await boot(); const out = JSON.parse(await send(cmd, JSON.stringify(body))); if (out.error) throw new Error(out.error); return out; }

// ---------------------------------------------------------------- rendering
const box = document.getElementById("canvas-container");
let gen = 0, renderBusy = false, renderAgain = false;
function payload() { return { source: SOURCE, params: state.params, seed: state.seed, palettes: PALETTES }; }
function setBusy(on) { document.getElementById("busy").classList.toggle("on", on); }
function showError(e) {
  const text = e ? (e.line ? "Zeile " + e.line + ": " : "") + (e.message || e) : "";
  document.getElementById("error").textContent = text;
  if (text) { document.getElementById("loading")?.remove(); tell("error", { message: text }); }
}
function hidePoster() { document.getElementById("poster").hidden = true; }

async function initializeSystem() {
  if (renderBusy) { renderAgain = true; return; }
  renderBusy = true; setBusy(true);
  const my = ++gen;
  try {
    const r = await call("sketch_run", payload());
    document.getElementById("loading")?.remove();
    if (my !== gen) return;
    showError(r.sketch_error);
    if (r.sketch_error) return;
    if (!state.specs.length) buildControls(r.params);
    state.animated = r.animated;
    document.getElementById("embed-play").hidden = !r.animated;
    if (r.interactive) startLive(my, r);
    else if (r.animated) startAnimation(my, r);
    else { stopCanvas(); setSvg(r.svg); }
    tellState(r);
  } catch (e) { showError(e); }
  finally { renderBusy = false; setBusy(false); if (renderAgain) { renderAgain = false; initializeSystem(); } }
}
function setSvg(svg) {
  state.svg = svg; hidePoster();
  let holder = document.getElementById("art");
  if (!holder) { holder = document.createElement("div"); holder.id = "art"; box.prepend(holder); }
  holder.innerHTML = svg.replace(/^<\?xml[^>]*>\s*/, "");
}

// animation: frames arrive as SVG and are composited (translucent backgrounds → trails, as in p5)
let canvas = null, ctx = null, frames = [], cur = -1, total = 1, fps = 30, lastT = 0;
function stopCanvas() { live = null; frames = []; cur = -1; if (canvas) { canvas.remove(); canvas = null; } }
function decode(svg) { return new Promise((res, rej) => { const u = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml" }));
  const i = new Image(); i.onload = () => { URL.revokeObjectURL(u); res(i); }; i.onerror = rej; i.src = u; }); }
function openCanvas(r) {
  document.getElementById("art")?.remove();
  stopCanvas();
  canvas = document.createElement("canvas"); box.prepend(canvas); ctx = canvas.getContext("2d");
  const dpr = window.devicePixelRatio || 1, w = Math.min(1000, box.clientWidth || 800);
  canvas.width = Math.round(w * dpr); canvas.height = Math.round(w * r.height / r.width * dpr);
}
async function startAnimation(my, r) {
  openCanvas(r);
  total = r.frames; fps = r.fps; frames = [];
  let next = 0;
  while (my === gen && next < total) {
    const f = await call("anim_frames", { ...payload(), start: next, count: 8, budget_ms: 250 });
    if (my !== gen) return;
    if (f.sketch_error) { showError(f.sketch_error); return; }
    for (const fr of f.frames) frames.push(await decode(fr.svg).then(img => ({ img, clears: fr.clears })));
    next = f.next;
    if (f.done) break;
  }
}
async function tick(t) {
  requestAnimationFrame(tick);
  if (!canvas || !frames.length || (state.paused && cur >= 0) || t - lastT < 1000 / fps) return;
  lastT = t;
  let n = cur + 1;
  if (n >= total) n = 0;
  if (n >= frames.length) return;
  if (n === 0 || frames[n].clears) ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(frames[n].img, 0, 0, canvas.width, canvas.height);
  if (cur < 0) hidePoster();
  cur = n;
}
requestAnimationFrame(tick);

// interactive sketches (mouse, touch, keyboard): one frame per call with the current input, as in the Studio's live mode
let live = null;
function startLive(my, r) {
  openCanvas(r);
  live = { my, events: [], input: { mouse_x: 0, mouse_y: 0, mouse_is_pressed: false, mouse_button: null,
                                    key: "", key_code: 0, key_is_pressed: false, wheel: 0 } };
  canvas.classList.add("live"); canvas.tabIndex = 0;
  canvas.setAttribute("aria-label", document.title + " – reagiert auf Maus, Finger oder Tastatur");
  listen(canvas, live, r);
  liveLoop(live, r);
}
function listen(cv, l, r) {
  const add = (ev) => { const last = l.events[l.events.length - 1];               // only the newest move per frame
    if (last && last.type === ev.type && /moved|dragged/.test(ev.type)) l.events.pop(); l.events.push(ev); };
  const at = (e) => { const b = cv.getBoundingClientRect(), k = Math.min(b.width / r.width, b.height / r.height);   // object-fit: contain
    return { x: (e.clientX - b.left - (b.width - r.width * k) / 2) / k, y: (e.clientY - b.top - (b.height - r.height * k) / 2) / k }; };
  const release = (e, click) => { if (!l.input.mouse_is_pressed) return;
    const p = at(e), button = l.input.mouse_button;
    Object.assign(l.input, { mouse_x: p.x, mouse_y: p.y, mouse_is_pressed: false });
    add({ type: "mouse_released", ...p, button }); if (click) add({ type: "mouse_clicked", ...p, button }); };
  cv.addEventListener("pointerdown", (e) => {
    const p = at(e), button = ["left", "center", "right"][e.button] || "left";
    cv.focus({ preventScroll: true }); cv.setPointerCapture(e.pointerId);
    Object.assign(l.input, { mouse_x: p.x, mouse_y: p.y, mouse_is_pressed: true, mouse_button: button });
    add({ type: "mouse_pressed", ...p, button }); });
  cv.addEventListener("pointermove", (e) => { const p = at(e); Object.assign(l.input, { mouse_x: p.x, mouse_y: p.y });
    add({ type: l.input.mouse_is_pressed ? "mouse_dragged" : "mouse_moved", ...p }); });
  cv.addEventListener("pointerup", (e) => release(e, true));
  cv.addEventListener("pointercancel", (e) => release(e, false));                 // the browser took over to scroll
  cv.addEventListener("contextmenu", (e) => e.preventDefault());
  cv.addEventListener("wheel", (e) => {                                           // only after a click: do not trap the page's scrolling
    if (document.activeElement !== cv) return;
    e.preventDefault(); l.input.wheel += e.deltaY; add({ type: "mouse_wheel", delta: e.deltaY }); }, { passive: false });
  cv.addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey || e.key === "Tab") return;
    if (e.key === "Escape") { cv.blur(); return; }
    e.preventDefault();
    Object.assign(l.input, { key: e.key, key_code: e.keyCode, key_is_pressed: true });
    if (!e.repeat) add({ type: "key_pressed", key: e.key, key_code: e.keyCode });
    if (e.key.length === 1) add({ type: "key_typed", key: e.key, key_code: e.keyCode }); });
  cv.addEventListener("keyup", (e) => { Object.assign(l.input, { key_is_pressed: false });
    add({ type: "key_released", key: e.key, key_code: e.keyCode }); });
}
const nextPaint = () => new Promise(requestAnimationFrame);                       // also rests while the page is not visible
async function liveLoop(l, r) {
  let restart = true;
  try {
    while (l === live && l.my === gen) {
      await nextPaint();
      if (state.paused && !restart) continue;
      const t0 = performance.now(), events = l.events, input = { ...l.input };
      l.events = []; l.input.wheel = 0;
      const f = await call("anim_live", { ...payload(), hot: true, restart, input, events });
      if (l !== live || l.my !== gen) return;
      const problem = f.sketch_error || f.hot_error;
      if (problem) { showError(problem); return; }
      const img = await decode(f.frame.svg);
      if (l !== live || l.my !== gen) return;
      if (f.frame.clears || f.frame.index === 0) ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      if (restart) { hidePoster(); restart = false; }
      const wait = 1000 / (r.fps || 30) - (performance.now() - t0) - 8;
      if (wait > 0) await new Promise(res => setTimeout(res, wait));
    }
  } catch (e) { if (l === live) showError(e); }
}
function setPaused(on) {
  state.paused = on;
  document.getElementById("embed-play").textContent = on ? "Abspielen" : "Pause";
}

// ---------------------------------------------------------------- controls (built from the sketch's param() calls)
function fmt(p, v) { return p.kind === "float" ? Number(v).toFixed(Math.max(0, Math.min(4, Math.ceil(-Math.log10(p.step || 0.01))))) : v; }
function buildControls(specs) {
  state.specs = specs;
  const pBox = document.getElementById("params"), cBox = document.getElementById("colors");
  pBox.innerHTML = ""; cBox.innerHTML = "";
  for (const p of specs) {
    const value = p.name in state.params ? state.params[p.name] : p.default;
    const id = "p_" + specs.indexOf(p);
    if (p.kind === "color") {
      const g = document.createElement("div"); g.className = "color-group";
      g.innerHTML = `<label></label><div class="color-picker-container"><input type="color" id="${id}"><span class="color-value"></span></div>`;
      g.querySelector("label").textContent = p.label;
      const inp = g.querySelector("input"), val = g.querySelector(".color-value");
      inp.value = value; val.textContent = value;
      inp.onchange = () => { val.textContent = inp.value; updateParam(p.name, inp.value); };
      cBox.appendChild(g); continue;
    }
    const g = document.createElement("div"); g.className = "control-group";
    const label = document.createElement("label"); label.textContent = p.label; g.appendChild(label);
    if (p.kind === "int" || p.kind === "float") {
      const c = document.createElement("div"); c.className = "slider-container";
      c.innerHTML = `<input type="range" id="${id}"><span class="value-display"></span>`;
      const inp = c.querySelector("input"), val = c.querySelector(".value-display");
      Object.assign(inp, { min: p.min, max: p.max, step: p.step || (p.kind === "int" ? 1 : 0.01), value });
      val.textContent = fmt(p, value);
      inp.oninput = () => { const x = p.kind === "int" ? parseInt(inp.value) : parseFloat(inp.value); val.textContent = fmt(p, x); updateParam(p.name, x); };
      g.appendChild(c);
    } else if (p.kind === "choice") {
      const sel = document.createElement("select"); sel.id = id;
      for (const [v, l] of p.choices) sel.add(new Option(l, v));
      sel.value = value; sel.onchange = () => updateParam(p.name, sel.value); g.appendChild(sel);
    } else if (p.kind === "bool") {
      const cb = document.createElement("input"); cb.type = "checkbox"; cb.id = id; cb.checked = !!value;
      cb.style.marginRight = "8px"; label.prepend(cb); cb.onchange = () => updateParam(p.name, cb.checked);
    } else {
      const t = document.createElement("input"); t.type = "text"; t.id = id; t.value = value;
      t.onchange = () => updateParam(p.name, t.value); g.appendChild(t);
    }
    pBox.appendChild(g);
  }
  document.getElementById("param-section").hidden = !pBox.children.length;
  document.getElementById("color-section").hidden = !cBox.children.length;
}
let paramTimer = null;
function updateParam(name, value) { state.params[name] = value; clearTimeout(paramTimer);
  if (live) { tell("change", { seed: state.seed, params: allParams() }); return; }        // a running sketch takes the value over
  paramTimer = setTimeout(initializeSystem, 120); }

// ---------------------------------------------------------------- seed (as in the skill's viewer)
function updateSeedDisplay() { document.getElementById("seed-input").value = state.seed; }
function updateSeed() { const v = parseInt(document.getElementById("seed-input").value);
  if (v && v > 0) { state.seed = v; initializeSystem(); } else updateSeedDisplay(); }
function previousSeed() { state.seed = Math.max(1, state.seed - 1); updateSeedDisplay(); initializeSystem(); }
function nextSeed() { state.seed = state.seed + 1; updateSeedDisplay(); initializeSystem(); }
function randomSeedAndUpdate() { state.seed = Math.floor(Math.random() * 999999) + 1; updateSeedDisplay(); initializeSystem(); }
function regenerate() { initializeSystem(); }
function resetParameters() { state.params = { ...START.params }; state.seed = START.seed; state.specs = []; updateSeedDisplay(); initializeSystem(); }

// ---------------------------------------------------------------- downloads
function stem() { return (document.title || "skizze").toLowerCase()
  .replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").replace(/ß/g, "ss").replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "").slice(0, 40) + "_" + state.seed; }
function save(blob, name) { const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name;
  document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); }
async function bitmap() {                                // the current picture as a canvas (still images: 2400 px)
  if (canvas) return canvas;
  if (!state.svg) return null;
  const img = await decode(state.svg);
  const c = document.createElement("canvas"), k = 2400 / Math.max(img.width, img.height);
  c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
  c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
  return c;
}
async function downloadPNG() { const c = await bitmap(); if (c) c.toBlob(b => save(b, stem() + ".png")); }
function downloadSVG() { if (state.svg) save(new Blob([state.svg], { type: "image/svg+xml" }), stem() + ".svg"); }

// ---------------------------------------------------------------- embedding: messages to and from the surrounding page
// out: { plotart: "hello" | "ready" | "change" | "error" | "image", … }
// in:  { plotart: "set", seed, params } · "random" · "reset" · "pause" · "play" · { plotart: "image", id }
let started = false, announced = false;
function tell(type, data) { if (EMBED && window.parent !== window) window.parent.postMessage({ plotart: type, ...data }, "*"); }
function allParams() { return { ...Object.fromEntries(state.specs.map(p => [p.name, p.default])), ...state.params }; }
function tellState(r) {
  const now = { seed: state.seed, params: allParams() };
  if (announced) { tell("change", now); return; }
  announced = true;
  tell("ready", { ...now, title: document.title, width: r.width, height: r.height, animated: r.animated, interactive: r.interactive,
                  controls: r.params });
}
const sorted = (o) => JSON.stringify(Object.entries(o).sort());
const IN = {
  set({ seed, params }) {
    const next = { seed: validSeed(seed) || state.seed, params: params ? { ...START.params, ...publicParams(params) } : state.params };
    if (next.seed === state.seed && sorted(next.params) === sorted(state.params)) return;
    const sameSeed = next.seed === state.seed;
    Object.assign(state, next);
    if (!started) document.getElementById("poster").classList.add("other");       // it shows other start values
    else if (live && sameSeed) tell("change", { seed: state.seed, params: allParams() });
    else initializeSystem();
  },
  random() { if (started) randomSeedAndUpdate(); },
  reset() { if (started) resetParameters(); },
  pause() { setPaused(true); },
  play() { if (!started) start(); setPaused(false); },
  async image({ id }) { const c = await bitmap(); tell("image", { id, url: c ? c.toDataURL("image/png") : null }); },
};
window.addEventListener("message", (e) => {
  if (!EMBED || window.parent === window || e.source !== window.parent) return;
  const kind = e.data && e.data.plotart;
  if (typeof kind === "string" && Object.hasOwn(IN, kind)) IN[kind](e.data);
});
function start() {
  if (started) return;
  started = true;
  document.getElementById("embed-start").classList.remove("on");
  if (EMBED && QUERY.has("controls")) document.getElementById("embed-bar").classList.add("on");
  updateSeedDisplay(); initializeSystem();
}
window.addEventListener("load", () => {
  if (EMBED) {
    const poster = document.getElementById("poster");
    if (POSTER) { poster.src = POSTER; poster.alt = document.title; poster.hidden = false; poster.classList.toggle("other", !ownStart); }
    if (POSTER || QUERY.get("start") === "click") document.getElementById("loading").remove();
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) setPaused(true);
    tell("hello");
    if (QUERY.get("start") === "click") {
      const b = document.getElementById("embed-start"); b.classList.add("on"); b.onclick = start; return;
    }
  }
  start();
});
</script>
</body>
</html>
"""
