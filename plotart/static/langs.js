/* plotart Studio – weitere Sprachen und Bibliotheken.
   Sprachen: Hydra (im iframe), OpenSCAD (3D-Ansicht im iframe, viewer3d.js), openFrameworks (gerechnet am Computer).
   TypeScript und Three.js melden sich aus tslang.js an (register).
   Bibliotheken: Processing-Bibliotheken suchen und einbauen, Erweiterungen für p5.js.
   Wird vor dem Haupt-Skript geladen und benutzt dessen Namen (state, backend, buildParams …) erst beim Aufruf. */
const Langs = (() => {
  const $ = (id) => document.getElementById(id), { esc, icon, toast, ask } = UI;
  const CDN = "https://cdn.jsdelivr.net/npm/", CLOSE = "</" + "script>";

  // ================================================================== Dateien von außen: einmal laden, prüfen, aufheben
  const loaded = new Map();
  /** Text einer Datei. Mit Prüfsumme (SHA-256) wird nur genau diese Fassung angenommen und im Browser aufgehoben. */
  async function fetchText(url, sha = null, what = "Die Bibliothek") {
    if (loaded.has(url)) return loaded.get(url);
    const store = sha && window.caches ? await caches.open("plotart-bibliotheken").catch(() => null) : null;
    let res = store && await store.match(url).catch(() => null), fromNet = false;
    if (!res) {
      try { res = await fetch(url); } catch (e) { throw new Error(`${what} konnte nicht geladen werden. Beim ersten Mal braucht es eine Internetverbindung (${url}).`); }
      if (!res.ok) throw new Error(`${what} konnte nicht geladen werden: ${url} antwortet mit ${res.status}.`);
      fromNet = true;
    }
    const data = await res.arrayBuffer();
    if (sha && window.crypto?.subtle) {
      const sum = [...new Uint8Array(await crypto.subtle.digest("SHA-256", data))].map(b => b.toString(16).padStart(2, "0")).join("");
      if (sum !== sha) { if (store) store.delete(url); throw new Error(`${what} wurde nicht verwendet: Die geladene Datei stimmt nicht mit der geprüften Fassung überein (${url}).`); }
    }
    if (store && fromNet) store.put(url, new Response(data)).catch(() => {});
    const text = new TextDecoder().decode(data);
    loaded.set(url, text);
    return text;
  }
  const HYDRA = [CDN + "hydra-synth@1.4.0/dist/hydra-synth.js", "b4881aa9dfbd990a9e37fe6766581816fc273cdd42471e13bf6e79b705a5a7a1", "Hydra"];
  const SCAD = [CDN + "openscad-wasm@0.0.4/openscad.js", "129a861c3acc1070ea88d8806fa3c1f286fc5a6cb96d9252fd6e4f27a88079ab", "OpenSCAD für den Browser (14 MB)"];

  /** Dateien aus daten/, deren Name im Code steht, als data:-Adressen; der iframe darf den Server nicht fragen. */
  const MIME = { png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg", gif: "image/gif", webp: "image/webp", svg: "image/svg+xml", wav: "audio/wav", mp3: "audio/mpeg",
    ogg: "audio/ogg", flac: "audio/flac", m4a: "audio/mp4", mp4: "video/mp4", webm: "video/webm", json: "application/json", csv: "text/csv", txt: "text/plain", ttf: "font/ttf", otf: "font/otf", glb: "model/gltf-binary" };
  async function assets(code) {
    if (!DESKTOP) return {};
    const out = {}, list = await backend.call("asset_list", {}).catch(() => ({ files: [] }));
    for (const f of list.files) if (code.includes(f.name)) {
      const r = await backend.call("asset_get", { name: f.name });
      out[f.name] = `data:${MIME[f.name.split(".").pop().toLowerCase()] || "application/octet-stream"};base64,${r.data}`;
    }
    return out;
  }

  // ================================================================== Dokument im iframe
  const FILES_JS = `
const __url = {};
function __file(name) {               // "daten/bild.png" → Adresse der mitgegebenen Datei
  if (typeof name !== "string") return name;
  const key = name.replace(/^.*[\\\\/]/, "");
  if (!(key in PLOTART_FILES)) return name;
  if (!__url[key]) {
    const [head, body] = PLOTART_FILES[key].split(","), bytes = Uint8Array.from(atob(body), (c) => c.charCodeAt(0));
    __url[key] = URL.createObjectURL(new Blob([bytes], { type: head.slice(5).replace(";base64", "") })) + "#" + key;
  }
  return __url[key];
}`;
  const P5_FILES_JS = `
for (const name of ["loadImage", "loadSound", "loadFont", "loadJSON", "loadTable", "loadStrings", "loadXML", "loadBytes", "loadModel", "loadShader", "createAudio", "createVideo", "createImg"]) {
  const orig = p5.prototype[name];
  if (orig) p5.prototype[name] = function (...a) { return orig.apply(this, a.map((x) => Array.isArray(x) ? x.map(__file) : __file(x))); };
}`;
  const inline = (js) => js.replace(/<\/script/gi, "<\\/script");
  const filesScript = (files) => `<script>const PLOTART_FILES = ${inline(JSON.stringify(files))};${FILES_JS}${CLOSE}`;
  function allow(code) {
    const need = /getUserMedia|AudioIn|createCapture|initCam|initScreen|\ba\.(?:fft|set|show)/.test(code);
    $("p5View").allow = "autoplay *" + (need ? "; microphone *; camera *; display-capture *" : "");
  }

  // ================================================================== Erweiterungen für p5.js
  const P5_EXT = [
    { id: "ton", name: "Ton und Musik", info: "p5.sound: Klänge erzeugen, Dateien abspielen, Lautstärke und Frequenzen auswerten", site: "https://p5js.org/reference/p5.sound/",
      test: /\b(?:p5\s*\.\s*(?:Oscillator|SinOsc|TriOsc|SawOsc|SqrOsc|Noise|Pulse|Envelope|Env|FFT|Amplitude|AudioIn|SoundFile|SoundRecorder|SoundLoop|Part|Phrase|Score|Reverb|Delay|Filter|LowPass|HighPass|BandPass|EQ|Panner3D|Compressor|Distortion|Gain|MonoSynth|PolySynth|Convolver|PeakDetect)|loadSound|soundFormats|userStartAudio|getAudioContext|outputVolume|midiToFreq|freqToMidi|createConvolver)\b/,
      files: ["vendor/p5.sound.min.js"],
      snippet: `let ton, huelle;\n\nfunction setup() {\n  createCanvas(600, 600);\n  ton = new p5.Oscillator("triangle");\n  huelle = new p5.Envelope(0.01, 0.4, 0.3, 0);\n}\n\nfunction mousePressed() {          // Browser geben Ton erst nach einem Klick frei\n  userStartAudio();\n  ton.start(); ton.amp(huelle);\n  ton.freq(midiToFreq(round(map(mouseY, height, 0, 48, 84))));\n  huelle.play();\n}\n` },
    { id: "figuren", name: "Spielfiguren", info: "Figuren mit Bild und Physik, Gruppen, Tastatur, Ebenen aus Zeichen, Punktgrafik, Kamera", site: null,
      test: /\b(?:createFigure|createGroup|createLevel|pixelArt|drawFigures)\s*\(|new\s+Figure\b/, files: ["vendor/matter.min.js", "figuren.js"],
      snippet: `let figur, boden;\n\nfunction setup() {\n  createCanvas(600, 600);\n  boden = createFigure(300, 580, 600, 40, { physics: "static", color: "#444" });\n  figur = createFigure(300, 200, 50, 50, { color: "tomato", turns: false });\n}\n\nfunction draw() {\n  background(240);\n  figur.vx = keys.down("right") ? 5 : keys.down("left") ? -5 : 0;\n  if (keys.pressed("up") && figur.onGround) figur.vy = -14;\n}\n` },
    { id: "physik", name: "Physik (Matter.js)", info: "Körper, Federn und Zusammenstöße direkt mit Matter.js rechnen", site: "https://brm.io/matter-js/",
      test: /\bMatter\s*\.|=\s*Matter\b/, files: ["vendor/matter.min.js"],
      snippet: `const { Engine, Bodies, Composite } = Matter;\nlet motor, kugeln = [];\n\nfunction setup() {\n  createCanvas(600, 600);\n  motor = Engine.create();\n  Composite.add(motor.world, Bodies.rectangle(300, 590, 600, 40, { isStatic: true }));\n  for (let i = 0; i < 40; i++) kugeln.push(Bodies.circle(random(100, 500), random(-600, 0), random(10, 30), { restitution: 0.7 }));\n  Composite.add(motor.world, kugeln);\n}\n\nfunction draw() {\n  background(245);\n  Engine.update(motor, 1000 / 60);\n  for (const k of kugeln) circle(k.position.x, k.position.y, k.circleRadius * 2);\n}\n` },
    { id: "pinsel", name: "Pinsel und Schraffur", info: "p5.brush: Bleistift, Kohle, Marker, Aquarell-Flächen, Schraffuren (braucht WEBGL)", site: "https://github.com/acamposuribe/p5.brush",
      test: /\bbrush\s*\.\s*\w+\s*\(/, files: ["vendor/p5.brush.js"],
      snippet: `function setup() {\n  createCanvas(600, 600, WEBGL);\n  brush.load();\n  background(250);\n  translate(-width / 2, -height / 2);\n  brush.set("2B", "#1f2226", 1.5);\n  brush.hatch(8, 45);\n  brush.circle(300, 300, 180);\n  noLoop();\n}\n` },
    { id: "korn", name: "Filmkorn", info: "p5.grain: Körnung und Struktur über das fertige Bild legen", site: "https://github.com/meezwhite/p5.grain",
      test: /\b(?:applyMonochromaticGrain|applyChromaticGrain|textureOverlay|textureAnimate|loopPixels|tinkerPixels)\s*\(/, files: ["vendor/p5.grain.min.js"],
      snippet: `function setup() {\n  createCanvas(600, 600);\n  background("#c8553d");\n  p5grain.setup();\n  applyMonochromaticGrain(42);\n  noLoop();\n}\n` },
    { id: "hydra", name: "Hydra in p5.js", info: "Hydra-Bilder als Textur verwenden (lädt Hydra beim ersten Mal aus dem Netz)", site: "https://hydra.ojack.xyz",
      test: /new\s+Hydra\s*\(/, files: [HYDRA],
      snippet: `let bild, h;\n\nfunction setup() {\n  createCanvas(600, 600);\n  const flaeche = document.createElement("canvas");\n  flaeche.width = flaeche.height = 600;\n  h = new Hydra({ canvas: flaeche, detectAudio: false, makeGlobal: false, autoLoop: false }).synth;\n  h.osc(12, 0.1, 1.2).kaleid(5).out();\n  bild = flaeche;\n}\n\nfunction draw() {\n  h.tick(deltaTime);\n  drawingContext.drawImage(bild, 0, 0, width, height);\n}\n` },
  ];
  const noComments = (code) => code.replace(/\/\*[\s\S]*?\*\/|(^|[^:])\/\/[^\n]*/g, "$1");
  const p5Used = (code) => { const c = noComments(code); return P5_EXT.filter(x => x.test.test(c)); };
  /** Was ein p5.js-Sketch zusätzlich braucht: { libs, hooks } als fertige script-Elemente. */
  async function p5Extras(code) {
    const want = new Map();
    for (const x of p5Used(code)) for (const f of x.files) want.set(Array.isArray(f) ? f[0] : f, Array.isArray(f) ? f : [f, null, x.name]);
    for (const m of code.matchAll(/^[ \t]*\/\/[ \t]*@lib[ \t]+(https:\/\/\S+)/gm)) want.set(m[1], [m[1], null, "Die Bibliothek aus @lib"]);
    const libs = [];
    for (const f of want.values()) libs.push(`<script>${inline(await fetchText(...f))}${CLOSE}`);
    allow(code);
    return { libs: libs.join("\n"), hooks: filesScript(await assets(code)) + `<script>${P5_FILES_JS}${CLOSE}` };
  }

  // ================================================================== Hydra
  const HYDRA_JS = `
let __s = PLOTART.seed >>> 0;                         // mulberry32: gleicher Seed, gleicher Zufall
Math.random = () => { __s = (__s + 0x6D2B79F5) | 0; let t = Math.imul(__s ^ (__s >>> 15), 1 | __s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const __c = document.createElement("canvas"); __c.width = 1280; __c.height = 720; document.body.appendChild(__c);
const __h = new Hydra({ canvas: __c, detectAudio: PLOTART.audio, autoLoop: false, enableStreamCapture: false, makeGlobal: true });
for (const s of [s0, s1, s2, s3]) for (const f of ["initImage", "initVideo"]) { const orig = s[f].bind(s); s[f] = (url, ...r) => orig(__file(url), ...r); }
{ const size = window.setResolution, log = console.log; window.setResolution = (w, h) => { console.log = () => {}; try { size(w, h); } finally { console.log = log; } }; }
let __n = 0, __t = null;
function __tick(dt) { __drawing = true; try { __h.tick(dt); } finally { __drawing = false; } }
function __loop(now) {
  requestAnimationFrame(__loop);
  __tick(__t === null ? 16 : Math.min(100, now - __t)); __t = now;
  if (++__n === 1 || __n % 15 === 0) __post({ type: "frame", frame: __n, w: __c.width, h: __c.height, looping: true });
}
window.__shot = () => { __tick(0); return __c.toDataURL("image/png"); };   // im selben Augenblick zeichnen und lesen
addEventListener("load", () => requestAnimationFrame(__loop));
`;
  function frameDoc(before, code, setup, wrap = ["", ""], tag = "<script>") {
    const head = ['<!DOCTYPE html><html><head><meta charset="utf-8">',
      "<style>html,body{margin:0;height:100%;background:transparent;overflow:hidden} canvas{display:block;width:100%!important;height:100%!important}</style>",
      `<script>const PLOTART = __SETUP__;${P5_RUNTIME}${CLOSE}`, "</head><body>", ...before, tag].join("\n") + "\n";
    const text = JSON.stringify({ seed: state.seed, params: state.params, line0: head.split("\n").length - 1, ...setup });
    return head.replace("__SETUP__", () => inline(text)) + wrap[0] + inline(code) + "\n" + wrap[1] + CLOSE + "</body></html>";
  }
  /** iframe zeigen, alles andere anhalten */
  function openFrame(label, keep = false) {       // keep: Regler stehen lassen, bis der Rahmen neue meldet
    p5state.lastErr = null; clearErrorLine(); stopAnimation(true);
    $("svgView").hidden = true; $("p5View").hidden = false;
    fitSheet(); $("console").innerHTML = "";
    $("status").innerHTML = `<span>${label}</span><span>Seed <b>${state.seed}</b></span>`;
    $("seed").value = state.seed; updateConcept(""); showFeatures({}); $("exp3d").hidden = true;
    if (!keep) { p5state.specs = []; buildParams([]); }
  }
  async function runHydra() {
    const id = ++state.req, code = getCode();
    persist();
    if (!loaded.has(HYDRA[0])) setBusy(true, "Hydra wird geladen …");
    try {
      const lib = await fetchText(...HYDRA), files = await assets(code);
      if (id !== state.req) return;
      allow(code); openFrame("Hydra");
      const waits = /\bawait\b/.test(noComments(code));
      $("p5View").srcdoc = frameDoc([filesScript(files), `<script>${inline(lib)}${CLOSE}`, `<script>${HYDRA_JS}${CLOSE}`], code,
        { audio: /\ba\s*\.\s*(?:fft|set|show|hide|vol)/.test(noComments(code)) }, waits ? ["(async () => { ", "})();"] : ["", ""]);
    } catch (e) { if (id === state.req) $("console").innerHTML = `<span class="err">${esc(e.message)}</span>`; }
    finally { if (id === state.req) setBusy(false); }
  }

  // ================================================================== OpenSCAD
  const VIEW = [["Drehung", 35, -180, 180, 1], ["Neigung", 28, -90, 90, 1], ["Größe", 1, 0.2, 5, 0.01], ["Darstellung", "Flächen und Kanten", ["Flächen und Kanten", "Flächen", "Kanten"]],
    ["Farbe", "#f2b632"], ["Hintergrund", "#f6f3ec"], ["Perspektive", true], ["Bildgröße", 1000, 400, 4000, 100]].map(([name, def, min, max, step]) => ({
    name, label: name, default: def, live: true, help: "", choices: Array.isArray(min) ? min.map(o => [o, o]) : null,
    kind: Array.isArray(min) ? "choice" : typeof def === "boolean" ? "bool" : typeof def === "string" ? "color" : Number.isInteger(step) ? "int" : "float",
    min: Array.isArray(min) ? null : min ?? null, max: max ?? null, step: step ?? null }));
  const viewValues = () => Object.fromEntries(VIEW.map(s => [s.name, state.params[s.name] ?? s.default]));
  const WORKER_JS = `
let lib = null;
onmessage = async (e) => {
  const { id, url, args, code, files, kind } = e.data, log = [];
  try {
    if (!lib) lib = await import(url);
    const scad = (await lib.createOpenSCAD({ print: (t) => log.push(t), printErr: (t) => log.push(t) })).getInstance();
    scad.FS.writeFile("/skizze.scad", code);
    for (const [name, data] of Object.entries(files)) scad.FS.writeFile("/" + name, Uint8Array.from(atob(data.split(",")[1]), (c) => c.charCodeAt(0)));
    let text = null;
    try { scad.callMain(["/skizze.scad", "-o", "/modell." + kind, "--backend=manifold", ...args]); text = scad.FS.readFile("/modell." + kind, { encoding: "utf8" }); } catch (err) {}
    postMessage({ id, text: text || null, log: log.join("\\n") });
  } catch (err) { postMessage({ id, error: String(err && err.message || err) }); }
};`;
  let worker = null, workerUrl = null, jobs = new Map(), jobId = 0, installed = null;
  function stopWorker(why = "Abgebrochen.") { if (worker) worker.terminate(); worker = null; for (const j of jobs.values()) j.reject(new Error(why)); jobs.clear(); }
  async function browserScad(code, defines, kind, files) {
    const source = await fetchText(...SCAD);
    if (!worker) {
      workerUrl ||= URL.createObjectURL(new Blob([source], { type: "text/javascript" }));
      worker = new Worker(URL.createObjectURL(new Blob([WORKER_JS], { type: "text/javascript" })), { type: "module" });
      worker.onmessage = (e) => { const j = jobs.get(e.data.id); jobs.delete(e.data.id); if (j) e.data.error ? j.reject(new Error("OpenSCAD im Browser: " + e.data.error)) : j.resolve(e.data); };
      worker.onerror = (e) => stopWorker("OpenSCAD im Browser: " + (e.message || "nicht gestartet"));
    }
    return new Promise((resolve, reject) => {
      const id = ++jobId; jobs.set(id, { resolve, reject });
      worker.postMessage({ id, url: workerUrl, code, kind, files, args: defines.flatMap(d => ["-D", d]) });
    });
  }
  /** Am Computer rechnet ein installiertes OpenSCAD, wenn es die schnelle Technik kennt oder der Code es braucht (Schrift,
      eigene Bibliotheken). Sonst rechnet der Browser: die ältere Fassung 2021.01 ist langsam und liefert keine Farben. */
  async function chooseEngine(code) {
    if (!DESKTOP) return "browser";
    installed ||= await backend.call("scad_status", {}).catch(() => ({ installed: false }));
    if (!installed.installed) return "browser";
    return installed.fast || /\b(?:text\s*\(|use\s*<|include\s*<)/.test(noComments(code)) ? "computer" : "browser";
  }
  const meshes = new Map();
  let engine = "browser", model = null, frameReady = null;      // model: letztes Ergebnis für STL, SVG und plotart
  async function scadMesh(code, defines, files) {
    const key = JSON.stringify([engine, code, defines, Object.keys(files)]);
    if (meshes.has(key)) return meshes.get(key);
    const once = async (kind) => {
      if (engine === "computer") return backend.call("scad_run", { source: code, defines, kind });
      try { return await browserScad(code, defines, kind, files); }
      catch (e) { if (DESKTOP && installed?.installed && e.message !== "Abgebrochen.") { engine = "computer"; return backend.call("scad_run", { source: code, defines, kind }); } throw e; }
    };
    let r = await once("off"), kind = "off";
    if (!r.text && /not a 3D object/i.test(r.log)) { r = await once("svg"); kind = "svg"; }
    const err = /^(?:ERROR|TRACE)?:?\s*(?:Parser error|ERROR)[^\n]*$/m.exec(r.log) || /^ERROR:[^\n]*$/m.exec(r.log);
    const line = err && /line (\d+)/.exec(err[0]);
    const out = { kind, text: r.text, log: r.log, error: null };
    if (!r.text || (err && /Parser error|syntax error/i.test(err[0]))) out.error = {
      line: line ? +line[1] : null, message: err ? err[0].replace(/^ERROR:\s*/, "").replace(/ in file [^,]*,/, ",").replace(/Parser error:?\s*(?:syntax error)?/i, "Syntaxfehler").replace(/,? line \d+$/, "").trim()
        : /empty|no top level/i.test(r.log) ? "Das Modell ist leer: Es enthält keinen sichtbaren Körper." : "OpenSCAD hat kein Modell geliefert." };
    if (!out.error) { if (meshes.size > 400) meshes.clear(); meshes.set(key, out); }
    return out;
  }
  const NOISE = /^(?:\s*error: Cannot load default config|Fontconfig error|WARNING: Can.t get font|Geometries in cache|Geometry cache|CGAL|Total rendering|\s*(?:Top level|Simple|Vertices|Halfedges|Edges|Halffacets|Facets|Volumes|Status|Genus|Contours|Dimensions|Convex)|Current top level|Compiling|Could not initialize localization|Rendering|Warning: Viewall)/i;
  async function runScad() {
    const id = ++state.req, code = getCode(), t0 = performance.now(), stopped = () => id !== state.req || state.lang !== "openscad";
    persist(); setBusy(true, "OpenSCAD rechnet …");
    try {
      const prep = await backend.call("scad_prepare", { source: code, params: state.params, seed: state.seed });
      const viewer = await fetchText("viewer3d.js", null, "Die 3D-Ansicht");
      engine = await chooseEngine(code);
      if (engine === "browser" && !loaded.has(SCAD[0])) setBusy(true, "OpenSCAD wird einmalig geladen (14 MB) …");
      const files = engine === "browser" ? await assets(code) : {};
      if (stopped()) return;
      if (!frameReady) {
        openFrame("OpenSCAD");
        frameReady = new Promise(ok => { ready = ok; });
        $("p5View").srcdoc = frameDoc([], viewer, { view: viewValues() });
      }
      $("console").innerHTML = ""; clearErrorLine(); $("seed").value = state.seed;
      await frameReady;
      if (stopped()) return;
      p5state.specs = [...prep.params, ...VIEW]; buildParams(p5state.specs);
      for (const [name, value] of Object.entries(viewValues())) p5Post({ type: "set", name, value });
      const n = prep.animated ? Math.max(2, Math.min(600, parseInt($("pdeFrames").value, 10) || 60)) : 1;
      let shown = "";
      for (let k = 0; k < n; k++) {
        if (n > 1) setBusy(true, `Bild ${k + 1} von ${n} …`);
        const r = await scadMesh(code, prep.animated ? [...prep.defines, `$t=${k / n}`] : prep.defines, files);
        if (stopped()) return;
        const log = r.log.split("\n").filter(l => l.trim() && !NOISE.test(l) && !(r.error && /^ERROR:|^Can't parse file/.test(l))).join("\n");
        if (log && log !== shown) { appendLog(log + "\n"); shown = log; }
        if (/Can't get font/.test(r.log)) appendLog("Schrift mit text() braucht ein installiertes OpenSCAD.\n", "err");
        if (r.error) { appendLog(`${r.error.line ? "Zeile " + r.error.line + ": " : ""}${r.error.message}\n`, "err"); markErrorLine(r.error.line); return; }
        if (k === 0) { model = r; $("scadStl").disabled = r.kind !== "off"; $("scadSvg").disabled = r.kind !== "svg"; }
        p5Post(r.kind === "off" ? { type: "model", index: k, total: n, off: r.text } : { type: "drawing", index: k, total: n, svg: r.text });
      }
      appendLog(`✓ OpenSCAD ${engine === "browser" ? "im Browser" : (installed?.version || "")}: ${n > 1 ? n + " Bilder" : "fertig"} in ${fmtNum((performance.now() - t0) / 1000)} s\n`, "muted");
    } catch (e) { if (id === state.req) $("console").innerHTML = `<span class="err">${esc(e.message)}</span>`; }
    finally { if (id === state.req) setBusy(false); }
  }
  let ready = null, built = null;

  // ---- was aus dem Modell werden kann
  function stl(off) {
    const lines = off.split("\n").map(l => l.trim()).filter(Boolean), head = (lines.shift().replace(/^OFF\s*/i, "") || lines.shift()).split(/\s+/).map(Number);
    const P = lines.slice(0, head[0]).map(l => l.split(/\s+/).slice(0, 3).map(Number)), tris = [];
    for (const l of lines.slice(head[0], head[0] + head[1])) { const w = l.split(/\s+/).map(Number); for (let j = 2; j < w[0]; j++) tris.push([P[w[1]], P[w[j]], P[w[j + 1]]]); }
    const d = new DataView(new ArrayBuffer(84 + 50 * tris.length)); d.setUint32(80, tris.length, true);
    tris.forEach(([a, b, c], i) => {
      const u = b.map((v, k) => v - a[k]), w = c.map((v, k) => v - a[k]), n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]], l = Math.hypot(...n) || 1;
      [...n.map(v => v / l), ...a, ...b, ...c].forEach((v, k) => d.setFloat32(84 + 50 * i + 4 * k, v, true));
    });
    return new Blob([d], { type: "model/stl" });
  }
  async function toPlotart() {
    if (!model) { toast("Zuerst das Modell ausführen"); return; }
    const flat = model.kind === "svg", name = `${fileStem()}.${model.kind}`, v = viewValues(), title = (/^\/\/\s*(.+)/.exec(getCode()) || [])[1] || "Modell aus OpenSCAD";
    let ref = JSON.stringify(name);
    if (DESKTOP) await backend.call("asset_put", { name, data: btoa(unescape(encodeURIComponent(model.text))) });
    else if (model.text.length > 300000) { toast("Das Modell ist zu groß für die Browser-Version. Am Computer geht es."); return; }
    else ref = `"""${model.text}"""`;
    const doc = title.replace(/["\\]/g, "'"), source = flat
      ? `"""${doc}"""\nsize(900, 900)\nbackground("${v["Hintergrund"]}")\nzeichnung = load_svg(${ref})\nfill(param("Farbe", "${v["Farbe"]}"))\nstroke("#1f2226")\nstroke_weight(1.5)\nbreite = 700 * min(1, zeichnung.width / zeichnung.height)\ndraw_svg(zeichnung, (width - breite) / 2, (height - breite * zeichnung.height / zeichnung.width) / 2, breite, keep_style=False)\n`
      : `"""${doc}"""\n# Modell aus OpenSCAD. Hier lässt es sich plotten, animieren, als Video, STL oder für Blender speichern.\nsize(900, 900)\nmodell = load_mesh(${ref}, 620, max_edge=60)\npunkte, flaechen = modell\n\nbackground("${v["Hintergrund"]}")\northo()\nambient_light(110)\ndirectional_light(color(200), 0.4, 0.8, -0.7)\ntranslate(width / 2, height / 2)\nrotate_x(radians(param("Neigung", ${-v["Neigung"]}, -90, 90)))\nrotate_y(radians(param("Drehung", ${v["Drehung"]}, -180, 180)))\nfarbe = param("Farbe", "${v["Farbe"]}")\nno_stroke()\nfill(farbe)\nmesh(punkte, flaechen, True, [f or farbe for f in modell.colors] if modell.colors else None)\n`;
    state.sources.openscad = getCode();
    setLang("python", source); state.params = {}; state.specSig = null; run(0);
    if (DESKTOP) refreshAssets();
    toast(DESKTOP ? `Übertragen, das Modell liegt in daten/${name}` : "Nach plotart übertragen", 4000);
  }

  // ================================================================== openFrameworks
  function runOf() {
    if (!DESKTOP) { $("console").innerHTML = '<span class="err">openFrameworks läuft nur in der Desktop-Version (python -m plotart).</span>'; return; }
    return runExternal({ label: "openFrameworks", call: async () => {
      let open = true;                         // der erste Bau dauert Minuten: zeigen, was gerade geschieht
      const show = async () => { const s = await backend.call("of_status", {}).catch(() => null); if (open && s && state.lang === "openframeworks") setBusy(true, s.message); };
      const timer = setInterval(show, 1500); show();
      try { return await backend.call("of_run", { source: CodeSync.plain(), seed: state.seed, params: state.params, frames: parseInt($("pdeFrames").value, 10) || null }); }
      finally { open = false; clearInterval(timer); }
    } });
  }

  // ================================================================== Vorlagen
  const HYDRA_TEMPLATE = `// Hydra: Bilder wie an einem Videomischpult verschalten (hydra.ojack.xyz).
// () => … wird in jedem Bild neu gerechnet, dort wirken Regler sofort. mouse.x, time und a.fft[0] (Mikrofon) gehen auch.
setResolution(1080, 1080)

osc(() => plotart.param("Streifen", 12, 1, 60), 0.05, () => plotart.param("Farbversatz", 1.2, 0, 3))
  .kaleid(() => plotart.param("Spiegelungen", 5, 1, 16))
  .modulate(noise(2, 0.1), () => plotart.param("Verzerrung", 0.25, 0, 1))
  .rotate(0, 0.05)
  .out()
`;
  const SCAD_TEMPLATE = `// OpenSCAD: Körper aus Code. Aus „name = wert; // [von:bis]“ wird ein Regler.
// Am Bild ziehen dreht das Modell, „Nach plotart“ übernimmt es zum Plotten oder für Videos.
breite = 40;        // [20:80]
hoehe = 50;         // [10:100]
drehung = 90;       // [0:5:360]
ecken = 6;          // [3:12]
wand = 2;           // [1:0.5:6]

module form(r) {
  linear_extrude(height = hoehe, twist = drehung, slices = 60)
    circle(r = r, $fn = ecken);
}

difference() {
  form(breite / 2);
  translate([0, 0, wand]) form(breite / 2 - wand);
}
`;
  const OF_TEMPLATE = `// openFrameworks (C++): „Ausführen“ übersetzt den Sketch mit deinem installierten openFrameworks.
// plotart::param("Name", Standard, Min, Max) erzeugt einen Regler, plotart::color("Farbe", "#1f5fbf") eine Farbauswahl.
// ofRandom() folgt dem Seed. ofNoise() auch, wenn der Seed mitgerechnet wird: ofNoise(x, plotart::seed()).
class ofApp : public ofBaseApp {
public:
	int linien;
	ofColor farbe;

	void setup() {
		ofSetWindowShape(800, 800);
		ofBackground(246, 243, 236);
		linien = plotart::param("Linien", 60, 10, 200);
		farbe = plotart::color("Farbe", "#1f5fbf");
	}

	void draw() {
		float t = ofGetElapsedTimef();
		ofNoFill();
		ofSetColor(farbe, 150);
		for (int i = 0; i < linien; i++) {
			ofPolyline linie;
			for (int x = 60; x <= 740; x += 8) {
				float y = ofMap(i, 0, linien - 1, 120, 680) + 90 * (ofNoise(x * 0.004, i * 0.05, t * 0.4 + plotart::seed()) - 0.5);
				linie.addVertex(x, y);
			}
			linie.draw();
		}
	}
};
`;

  // ================================================================== Bereich „Bibliotheken“
  const lib = { data: null, q: "", cat: "", busy: false };
  function insertTop(lines) {                     // import-Zeilen nach vorne, aber hinter den Kopf-Kommentar
    const code = getCode(), add = lines.filter(l => !code.includes(l));
    if (!add.length) { toast("Steht schon im Code"); return; }
    const head = /^(?:[ \t]*(?:\/\/[^\n]*)?\n|\/\*[\s\S]*?\*\/[ \t]*\n)*/.exec(code)[0];
    const at = /^[ \t]*import\b/m.test(code) ? code.search(/^[ \t]*import\b/m) : head.length;
    setCode(code.slice(0, at) + add.join("\n") + "\n" + (at === head.length && !/^[ \t]*import\b/m.test(code) ? "\n" : "") + code.slice(at), true); persist();
    toast("Eingefügt: " + add.join(" "));
  }
  async function install(entry) {
    const site = entry.url || "", open = /^http:/i.test(entry.download || "");
    if (!await ask({ title: `„${entry.name}“ einbauen?`, ok: "Einbauen", text: `Geladen wird fremder Code${entry.authors ? " von " + entry.authors : ""} aus dem offiziellen Verzeichnis von Processing. Er läuft in deinen Sketches mit allen Rechten eines Programms.` +
      (open ? " Achtung: Die Quelle bietet nur eine unverschlüsselte Verbindung (http) an." : "") + (site ? ` Seite des Projekts: ${site}` : "") })) return false;
    setBusy(true, `${entry.name} wird geladen …`);
    const timer = setInterval(async () => { const s = await backend.call("pde_lib_status", {}).catch(() => null); if (s?.message && lib.busy) $("busyMsg").textContent = s.message; }, 700);
    lib.busy = true;
    try {
      const r = await backend.call("pde_lib_install", { id: entry.id });
      toast(`Eingebaut: ${r.name}`, 4000);
      return r;
    } catch (e) { appendLog(e.message + "\n", "err"); toast(e.message, 6000); return false; }
    finally { lib.busy = false; clearInterval(timer); setBusy(false); lib.data = null; if (state.lang === "processing") drawPanel(); }
  }
  /** Nach einem Lauf: fehlende Bibliotheken anbieten, danach den Sketch gleich nochmals starten. */
  async function offerMissing(list) {
    if (!list?.length) return;
    const data = await loadList(), entry = data.all.find(e => e.id === list[0].id);
    if (entry && await install(entry)) run(0);
  }
  async function loadList(refresh = false) {
    if (!lib.data || refresh) lib.data = await backend.call("pde_libs_list", { refresh });
    return lib.data;
  }
  async function libraryExamples(name) {
    const r = await backend.call("pde_lib_examples", { name });
    if (!r.examples.length) { toast("Diese Bibliothek bringt keine Beispiele mit"); return; }
    UI.palette([{ head: `Beispiele von ${name}`, items: r.examples.map(ex => ({ label: ex.title, info: ex.path.includes("/") ? ex.path.split("/").slice(0, -1).join(" / ") : "", icon: "code-xml", words: ex.path, fn: async () => {
      const got = await backend.call("pde_lib_examples", { name, path: ex.path });
      await loadExample({ name: ex.title, title: ex.title, source: got.source }, "processing");
      example = { lib: name, path: ex.path, source: got.source };
      run(0);
    } })) }]);
  }
  let example = null;                             // offenes Beispiel einer Bibliothek: seine Bilder und Schriften kommen mit
  /** Zusatz für pde_run: Der Sketch darf verändert werden, solange er erkennbar das Beispiel ist. */
  const pdePayload = () => example && getCode().split("\n")[0] === example.source.split("\n")[0] ? { example: { lib: example.lib, path: example.path } } : {};

  function row(title, info, buttons) {
    const d = document.createElement("div"); d.className = "librow";
    d.innerHTML = `<div><b>${esc(title)}</b><small>${info}</small></div>`;
    for (const [label, fn, extra] of buttons) {
      const b = document.createElement("button"); b.className = "btn small" + (extra === "icon" ? " icon ghost" : ""); b.type = "button";
      if (extra === "icon") { b.innerHTML = icon("chevron-down"); b.title = label; b.setAttribute("aria-label", label); } else b.textContent = label;
      b.onclick = () => fn(b); d.appendChild(b);
    }
    return d;
  }
  async function drawPanel() {
    const box = $("libBox"); if (!box) return;
    if (state.lang === "p5") return drawP5(box);
    if (state.lang !== "processing") return;
    if (!DESKTOP) { box.innerHTML = '<p class="empty">Processing-Bibliotheken gibt es in der Desktop-Version. Sie werden dort in dein Processing eingebaut.</p>'; return; }
    if (!$("libSearch")) box.innerHTML = '<input type="search" id="libSearch" placeholder="Bibliothek suchen, z. B. Physik" aria-label="Bibliothek suchen"><select id="libCat" aria-label="Thema"></select><div id="libList"><p class="empty">Verzeichnis wird geladen …</p></div>';
    $("libSearch").oninput = () => { lib.q = $("libSearch").value; drawList(); };
    $("libCat").onchange = () => { lib.cat = $("libCat").value; drawList(); };
    try { await loadList(); } catch (e) { $("libList").innerHTML = `<p class="empty">${esc(e.message)}</p>`; return; }
    if (state.lang !== "processing" || !$("libCat")) return;
    const cats = [...new Set(lib.data.all.flatMap(e => e.categories || []))].sort((a, b) => a.localeCompare(b, "de"));
    $("libCat").innerHTML = '<option value="">Alle Themen</option>' + cats.map(c => `<option${c === lib.cat ? " selected" : ""}>${esc(c)}</option>`).join("");
    $("libSearch").value = lib.q; drawList();
  }
  function drawList() {
    const list = $("libList"), D = lib.data; list.innerHTML = "";
    const words = lib.q.toLowerCase().split(/\s+/).filter(Boolean);
    // die Beschreibungen sind englisch: häufige deutsche Suchwörter mitnehmen
    const EN = { physik: "physics", ton: "sound", klang: "sound", schrift: "typograph", geometrie: "geometr", bild: "image", kamera: "camera", regler: "gui", knopf: "gui", bewegung: "animation", spiel: "game", drucken: "pdf", karte: "map", daten: "data", netz: "network", gesicht: "face", farbe: "color" };
    const hit = (text) => { const t = text.toLowerCase(); return words.every(w => t.includes(w) || Object.entries(EN).some(([de, en]) => de.startsWith(w) && t.includes(en))); };
    const head = (t) => { const h = document.createElement("h3"); h.textContent = t; list.appendChild(h); };
    const have = D.installed.filter(e => hit([e.name, e.folder, e.sentence].join(" ")));
    if (have.length && !lib.cat) {
      head("In deinem Processing");
      for (const e of have) list.appendChild(row(e.name || e.folder, esc(e.version ? "Version " + e.version : "installiert"), [["Verwenden", async () => insertTop((await backend.call("pde_lib_imports", { name: e.folder })).imports)],
        ["Mehr", (b) => UI.menu(b, [{ label: "Beispiele ansehen", icon: "layout-grid", info: e.examples ? String(e.examples) : "keine", disabled: !e.examples, fn: () => libraryExamples(e.folder).catch(x => toast(x.message)) },
          { label: "Entfernen", icon: "trash-2", fn: async () => {
            if (!await ask({ title: `„${e.name || e.folder}“ entfernen?`, text: "Die Bibliothek wandert in den Ordner libraries/old und lässt sich von dort zurückholen.", ok: "Entfernen" })) return;
            try { await backend.call("pde_lib_remove", { name: e.folder }); lib.data = null; drawPanel(); } catch (x) { toast(x.message); } } }]), "icon"]]));
    }
    const names = new Set(D.installed.flatMap(e => [e.name, e.folder].filter(Boolean).map(n => n.toLowerCase())));
    const there = new Set(D.installed.flatMap(e => e.packages || []));
    const all = D.all.filter(e => !names.has(e.name.toLowerCase()) && !(e.packages.length && e.packages.every(p => there.has(p))) && (!lib.cat || (e.categories || []).includes(lib.cat)) && hit([e.name, e.sentence, e.authors, ...(e.categories || []), ...e.packages].join(" ")));
    head(`Verzeichnis (${all.length})`);
    for (const e of all) list.appendChild(row(e.name, `${esc((e.sentence || "").replace(/\[([^\]]+)\]\([^)]*\)/g, "$1"))} ${/^https?:/.test(e.url || "") ? `<a href="${esc(e.url)}" target="_blank" rel="noopener">Seite</a>` : ""}`, [["Einbauen", () => install(e)]]));
    if (!all.length) list.insertAdjacentHTML("beforeend", `<p class="empty">${D.error_list ? esc(D.error_list) : "Nichts gefunden. Die Beschreibungen sind englisch, „sound“ oder „geometry“ hilft oft weiter."}</p>`);
    list.insertAdjacentHTML("beforeend", `<p class="empty">Ordner: ${esc(D.folder)}. Quelle: <a href="https://github.com/processing/processing-contributions" target="_blank" rel="noopener">Verzeichnis von Processing</a></p>`);
  }
  function drawP5(box) {
    const used = p5Used(getCode()); box.innerHTML = '<p class="empty">Erweiterungen lädt das Studio von selbst, sobald ihre Befehle im Code vorkommen. „Beispiel“ ersetzt den Code durch einen kleinen Anfang.</p>';
    for (const x of P5_EXT) box.appendChild(row(x.name, `${esc(x.info)}${used.includes(x) ? " <em>wird verwendet</em>" : ""} ${x.site ? `<a href="${x.site}" target="_blank" rel="noopener">Seite</a>` : ""}`,
      [["Beispiel", () => loadExample({ name: x.id, title: x.name, source: `// ${x.name}\n${x.snippet}` }, "p5")]]));
    box.insertAdjacentHTML("beforeend", '<p class="empty">Eine andere Bibliothek kommt mit einer Zeile am Anfang dazu:<br><code>// @lib https://cdn.jsdelivr.net/npm/…</code></p>');
  }

  // ================================================================== Anmeldung im Studio
  const LANG = {
    hydra: { name: "Hydra", option: "Hydra (Live-Visuals)", ext: ".hydra.js", framed: true, run: runHydra, template: HYDRA_TEMPLATE },
    openscad: { name: "OpenSCAD", option: "OpenSCAD (3D)", ext: ".scad", framed: true, run: runScad, template: SCAD_TEMPLATE },
    openframeworks: { name: "openFrameworks", option: "openFrameworks (C++)", ext: ".cpp", png: true, run: runOf, template: OF_TEMPLATE },
  };
  const short = (ext) => ext.slice(ext.lastIndexOf("."));                 // ".hydra.js" → ".js" für das Datei-Fenster
  /** Eine Sprache aus einer anderen Datei: { name, option, ext, framed, run, template, message, commands, hint, leave } */
  function register(key, def) {
    LANG[key] = def; $("lang").add(new Option(def.option, key));
    if (!$("fileIn").accept.split(",").includes(short(def.ext))) $("fileIn").accept += "," + short(def.ext);
  }
  let current = null;
  const api = {
    register, kit: { assets, filesScript, inline, frameDoc, openFrame, allow, stl, CLOSE },
    hint: (l) => LANG[l]?.hint || (l === "p5" ? LANG.typescript?.hint : null),
    examples: {}, p5Ext: P5_EXT, p5Extras, offerMissing, pdePayload, fetchText,
    has: (l) => l in LANG,
    run: (l) => LANG[l].run(),
    framed: (l) => l === "p5" || !!LANG[l]?.framed,
    png: (l) => !!LANG[l]?.png,
    ext: (l) => LANG[l]?.ext,
    template: (l) => LANG[l]?.template,
    label: (l) => LANG[l]?.name || "p5.js",
    names: () => Object.fromEntries(Object.entries(LANG).map(([k, v]) => [k, v.name])),
    fromName: (f, text = "") => Object.keys(LANG).find(k => f.endsWith(LANG[k].ext)) || (/\.m?js$/.test(f) && /\bfrom\s*["'][^"']*\bthree\b/.test(text) ? "three" : undefined),
    /** setLang() ruft das bei jedem Wechsel auf */
    changed() { LANG[current]?.leave?.(); current = state.lang; frameReady = null; stopWorker(); if (state.lang !== "processing") example = null; const box = $("libBox"); if (box) { box.innerHTML = ""; if ($("panel-libs").classList.contains("on")) drawPanel(); } },
    /** Nachrichten aus dem iframe, die nur eine Sprache kennt */
    message(m) {
      if (LANG[state.lang]?.message) return LANG[state.lang].message(m);
      if (m.type === "params" && state.lang === "openscad") return true;      // seine Regler stehen im Modell, nicht im iframe
      if (m.type === "ready" && ready) ready();
      if (m.type === "built") built = m;
      if (m.type === "view") { Object.assign(state.params, m.values); state.specSig = null; buildParams(p5state.specs); persist(); }
      return ["ready", "built", "view"].includes(m.type);
    },
    status: () => state.lang === "openscad" && built ? `<span>${built.kind === "2d" ? "Zeichnung" : fmtNum(built.faces, 0) + " Flächen"}</span><span><b>${built.size.slice(0, built.kind === "2d" ? 2 : 3).map(v => fmtNum(v)).join(" × ")} mm</b></span>` : "",
    commands: () => [
      ["processing", "p5"].includes(state.lang) && { label: "Bibliotheken ansehen", icon: "package", fn: openPanel, words: "erweiterung library import ton physik spielfiguren" },
      state.lang === "openscad" && { label: "Modell nach plotart übertragen", icon: "arrow-left-right", fn: () => toPlotart(), words: "python plotter" },
      state.lang === "openscad" && { label: "Modell als STL speichern", icon: "cuboid", fn: () => $("scadStl").click(), words: "3d druck" },
      ...(LANG[state.lang]?.commands?.() || []),
    ].filter(Boolean),
  };
  function openPanel() { UI.panel("libs"); drawPanel(); }

  // ---- Teile der Oberfläche, die nur hier gebraucht werden
  for (const [k, v] of Object.entries(LANG)) $("lang").add(new Option(v.option, k));
  $("fileIn").accept += "," + Object.values(LANG).map(v => v.ext.replace(".hydra", "")).join(",");
  const rail = document.createElement("button");
  rail.dataset.panel = "libs"; rail.className = "libs-only"; rail.innerHTML = icon("package") + "Biblio&shy;theken";
  document.querySelector('.rail button[data-panel="export"]').before(rail);
  rail.addEventListener("click", () => drawPanel());
  const panel = document.createElement("div");
  panel.className = "panel"; panel.id = "panel-libs"; panel.innerHTML = '<div class="panelhead"><h2>Bibliotheken</h2></div><div id="libBox"></div>';
  $("panel-export").before(panel);
  const conv = document.createElement("button");
  conv.className = "btn scad-only"; conv.id = "scadConvert"; conv.title = "Das Modell in eine plotart-Skizze übernehmen"; conv.innerHTML = icon("arrow-left-right") + "Nach plotart";
  $("convertPde").after(conv); conv.onclick = () => toPlotart().catch(e => toast(e.message));
  $("expPng").insertAdjacentHTML("afterend", '<button class="btn wide scad-only" id="scadStl" style="margin-top:8px" title="Modell für den 3D-Druck" disabled>STL speichern</button>' +
    '<button class="btn wide scad-only" id="scadSvg" style="margin-top:8px" title="Flache Zeichnung als SVG" disabled>SVG speichern</button>');
  $("scadStl").onclick = () => model?.kind === "off" && deliver(stl(model.text), `${fileStem()}.stl`);
  $("scadSvg").onclick = () => model?.kind === "svg" && deliver(new Blob([model.text], { type: "image/svg+xml" }), `${fileStem()}.svg`);
  $("cancel").addEventListener("click", () => { if (state.lang === "openscad") { state.req++; stopWorker(); } });
  return api;
})();
