/* plotart Studio – TypeScript und Three.js.
   TypeScript übersetzt und prüft ein Worker (ts-worker.js); das Ergebnis läuft wie p5.js im abgeschirmten iframe.
   Eine Skizze mit import … from "three" bekommt Three.js, sonst p5.js. Alles kommt aus vendor/*.pack, ohne Netz.
   Wird nach langs.js geladen und meldet beide Sprachen dort an. */
const TsLang = (() => {
  const $ = (id) => document.getElementById(id), { esc, icon, toast } = UI, { assets, filesScript, inline, frameDoc, openFrame, allow, CLOSE } = Langs.kit;

  // ================================================================== Worker und Pakete
  let worker = null, jobId = 0; const jobs = new Map(), packs = new Map();
  function ask(job, data) {
    if (!worker) {
      worker = new Worker("ts-worker.js");
      worker.onmessage = (e) => { const j = jobs.get(e.data.id); jobs.delete(e.data.id); if (j) e.data.error ? j.reject(new Error("TypeScript: " + e.data.error)) : j.resolve(e.data.result); };
      worker.onerror = (e) => { worker = null; for (const j of jobs.values()) j.reject(new Error("TypeScript konnte nicht gestartet werden: " + (e.message || "ts-worker.js fehlt"))); jobs.clear(); };
    }
    return new Promise((resolve, reject) => { const id = ++jobId; jobs.set(id, { resolve, reject }); worker.postMessage({ id, job, ...data }); });
  }
  function pack(name) {                          // gzip-gepacktes JSON; manche Server packen es schon beim Senden aus
    if (!packs.has(name)) packs.set(name, (async () => {
      const res = await fetch(name);
      if (!res.ok) throw new Error(`${name} konnte nicht geladen werden.`);
      const data = new Uint8Array(await res.arrayBuffer()), zipped = data[0] === 0x1f && data[1] === 0x8b;
      return (zipped ? new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream("gzip"))) : new Response(data)).json();
    })().catch((e) => { packs.delete(name); throw e; }));
    return packs.get(name);
  }

  // ================================================================== Importe auflösen
  /** Name im mitgelieferten Three.js. Auch ältere Schreibweisen und Adressen aus Anleitungen (unpkg, jsDelivr) führen dorthin. */
  function threeName(name) {
    if (/^https:.*\/three(?:@[^/]+)?\/build\/three(?:\.module)?(?:\.min)?\.js$/.test(name)) return "three";
    const m = /^(?:https:.*\/three(?:@[^/]+)?|three)\/(?:examples\/jsm|addons)\/(.+)$/.exec(name);
    return m ? "three/addons/" + (/\.js$/.test(m[1]) ? m[1] : m[1] + ".js") : name;
  }
  const usesThree = (imports) => imports.some((i) => /^three(?:\/|$)/.test(threeName(i.name)));
  /** { Name: Quelltext } mit allem, was die Skizze und ihre Zusätze brauchen */
  async function collect(imports, three) {
    const out = {}, lib = three ? await pack("vendor/three.pack") : {}, problems = [];
    const add = (name) => {
      if (name in out) return;
      out[name] = lib[name];
      for (const m of lib[name].matchAll(/["'](three(?:\/[\w./-]+)?)["']/g)) if (m[1] in lib) add(m[1]);
    };
    if (three) { add("three"); add("three/addons/exporters/GLTFExporter.js"); }
    else out.p5 = "export default window.p5;";
    for (const { name, line } of imports) {
      const known = threeName(name);
      if (known in lib && known !== "version") { add(known); if (known !== name) out[name] = `export * from "${known}";` + (/\bexport default\b|\bas default\b/.test(lib[known]) ? `export { default } from "${known}";` : ""); }
      else if (!(name in out) && !/^https:/.test(name)) problems.push({ line, message: /^three\/(?:webgpu|tsl)/.test(name) ? `„${name}“ ist nicht dabei. plotart zeichnet Three.js mit WebGL: import * as THREE from "three".`
        : name === "three/addons" ? "Bitte jeden Zusatz einzeln importieren, zum Beispiel aus \"three/addons/controls/OrbitControls.js\"."
        : /^three\//.test(name) ? `Diesen Zusatz gibt es im mitgelieferten Three.js ${lib.version} nicht: „${name}“.`
        : /^\.|^\//.test(name) ? "Eine Skizze ist eine einzelne Datei, andere Dateien lassen sich nicht importieren."
        : `Das Paket „${name}“ ist nicht dabei. Dabei sind „three“ und „p5“; andere gehen mit voller Adresse, zum Beispiel "https://esm.sh/${name}" (braucht Internet).` });
    }
    return { modules: out, problems };
  }

  // ================================================================== im iframe
  // Module laufen als blob:-Adressen: Ein abgeschirmter Rahmen hat keine eigene Herkunft und darf den Server nicht fragen.
  const MODULES_JS = `
{ const map = {};
  for (const [name, code] of Object.entries(PLOTART_MODULES)) map[name] = URL.createObjectURL(new Blob([code], { type: "text/javascript" }));
  const s = document.createElement("script"); s.type = "importmap"; s.textContent = JSON.stringify({ imports: map }); document.head.appendChild(s); }
{ const where = (e, line) => {                                 // erste Stelle, die in der Skizze liegt
    for (const m of String(e && e.stack || "").matchAll(/srcdoc:(\\d+)/g)) if (m[1] - PLOTART.line0 > 0) return m[1] - PLOTART.line0;
    return line > PLOTART.line0 ? line - PLOTART.line0 : null; };
  const text = (m) => (m = m.replace(/^Uncaught /, "")) && /WebGL context/i.test(m) ? "WebGL ist nicht verfügbar. Bitte im Browser die Hardwarebeschleunigung einschalten." : m;
  window.onerror = (msg, src, line, col, e) => { __post({ type: "error", message: text(String(msg)), line: where(e, /^blob:/.test(src || "") ? 0 : line) }); };
  window.addEventListener("unhandledrejection", (e) => { e.stopImmediatePropagation(); __post({ type: "error", message: text(String(e.reason)), line: where(e.reason, 0) }); }, true); }`;
  const P5_TS_JS = `
Object.defineProperties(plotart, { width: { get: () => window.width }, height: { get: () => window.height } });
plotart.size = (w, h) => ({ width: w, height: h });`;
  // Funktionen, die p5.js am Fenster sucht; in einem Modul sind sie sonst nicht sichtbar
  const P5_NAMES = ["preload", "setup", "draw", "windowResized", "keyPressed", "keyReleased", "keyTyped", "mouseMoved", "mouseDragged", "mousePressed", "mouseReleased",
    "mouseClicked", "doubleClicked", "mouseWheel", "touchStarted", "touchMoved", "touchEnded", "deviceMoved", "deviceTurned", "deviceShaken"];
  const P5_EXPOSE = ";" + P5_NAMES.map((n) => `if (typeof ${n} === "function") window.${n} = ${n};`).join("");

  const THREE_JS = `
let __last = null, __n = 0, __ran = false, __idle = 0;
Object.assign(plotart, { width: PLOTART.w, height: PLOTART.h, size: (w, h) => ({ width: w, height: h }) });
Object.defineProperty(window, "devicePixelRatio", { get: () => 1, configurable: true });       // Bildgröße hängt nicht vom Bildschirm ab
{ let s = PLOTART.seed >>> 0;                                  // mulberry32: gleicher Seed, gleicher Zufall
  Math.random = () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const get = HTMLCanvasElement.prototype.getContext;          // sonst ist das Bild beim Speichern schon wieder leer
  HTMLCanvasElement.prototype.getContext = function (type, a) { return get.call(this, type, /webgl/.test(type) ? { ...a, preserveDrawingBuffer: true } : a); };
  const raf = requestAnimationFrame.bind(window);
  window.requestAnimationFrame = (fn) => raf((t) => { __ran = true; __drawing = true; try { fn(t); } finally { __drawing = false; } });
  const tell = (looping) => { const c = window.__canvas || document.querySelector("canvas"); if (c) __post({ type: "frame", frame: __n, w: c.width, h: c.height, looping }); };
  const watch = () => { raf(watch); if (__ran) { __ran = false; __idle = 0; if (++__n === 1 || __n % 15 === 0) tell(true); } else if (++__idle === 20) tell(false); };
  addEventListener("load", () => { if (window.__canvas && !document.body.contains(window.__canvas)) document.body.appendChild(window.__canvas); raf(watch); }); }
window.__THREE_DEVTOOLS__ = new EventTarget();                  // Three.js meldet hier jeden neuen Renderer
__THREE_DEVTOOLS__.addEventListener("observe", (e) => {
  const r = e.detail; if (!r || !r.domElement || window.__canvas) return;
  window.__canvas = r.domElement; r.domElement.dataset.bild = "1";
  let render = r.render;
  const own = function (scene, camera) { const out = render.call(r, scene, camera); if (scene && scene.isScene) __last = { scene, camera, renderer: r }; return out; };
  Object.defineProperty(r, "render", { configurable: true, get: () => own, set: (f) => { render = f; } });
});
/** Tiefenpuffer: welches Dreieck ist an welchem Bildpunkt vorne? .seen: was überhaupt zu sehen ist, .order(): Reihenfolge zum Zeichnen */
function __visible(T, aspect) {
  const h = 900, w = Math.round(h * aspect), Z = new Float32Array(w * h).fill(Infinity), own = new Int32Array(w * h).fill(-1), seen = new Uint8Array(T.length);
  const px = (p) => [(p.x + 1) * w / 2, (1 - p.y) * h / 2, p.z];
  const each = (n, f) => {                         // f(Bildpunkt, Tiefe) für jeden Punkt des Dreiecks
    const { t, S } = T[n], [a, b, c] = t.map((i) => px(S[i])), area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]);
    if (!area) return;
    const x1 = Math.min(w - 1, Math.floor(Math.max(a[0], b[0], c[0]))), y1 = Math.min(h - 1, Math.floor(Math.max(a[1], b[1], c[1])));
    for (let y = Math.max(0, Math.floor(Math.min(a[1], b[1], c[1]))); y <= y1; y++) for (let x = Math.max(0, Math.floor(Math.min(a[0], b[0], c[0]))); x <= x1; x++) {
      const X = x + 0.5, Y = y + 0.5, u = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / area, v = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / area;
      if (u >= 0 && v >= 0 && u + v <= 1) f(y * w + x, a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2]));
    }
  };
  T.forEach((_, n) => each(n, (k, z) => { if (z < Z[k]) { Z[k] = z; own[k] = n; } }));
  for (const n of own) if (n >= 0) seen[n] = 1;
  T.forEach(({ t, S }, n) => {                     // kleiner als ein Bildpunkt: an der Mitte nachsehen
    if (seen[n]) return;
    const q = t.map((i) => px(S[i])), x = (q[0][0] + q[1][0] + q[2][0]) / 3, y = (q[0][1] + q[1][1] + q[2][1]) / 3;
    const area = Math.abs((q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[2][0] - q[0][0]) * (q[1][1] - q[0][1]));
    if (area < 4 && x >= 0 && y >= 0 && x < w && y < h && (q[0][2] + q[1][2] + q[2][2]) / 3 <= Z[Math.floor(y) * w + Math.floor(x)] + 1e-5) seen[n] = 1;
  });
  /** face[n]: Nummer der Fläche zu Dreieck n (oder -1), far[f]: Entfernung. Wer an einem Bildpunkt vorne ist, kommt nach allen dahinter. */
  const order = (face, far) => {
    const count = far.length, after = Array.from({ length: count }, () => new Map()), open = new Int32Array(count), wait = new Float64Array(count), done = new Uint8Array(count), out = [];
    T.forEach((_, n) => {                          // after[f].get(g): an so vielen Bildpunkten liegt g vor f
      const f = face[n]; if (f < 0) return;
      each(n, (k, z) => { const g = own[k] < 0 ? -1 : face[own[k]]; if (g >= 0 && g !== f && z > Z[k] + 1e-6) after[f].set(g, (after[f].get(g) || 0) + 1); });
    });
    // Zwei Flächen durchdringen einander (Ufer im Wasser): Es gilt, wer an mehr Bildpunkten vorne ist
    after.forEach((m, f) => { for (const [g, c] of m) { const back = after[g].get(f); if (back !== undefined && (back > c || (back === c && far[g] > far[f]))) m.delete(g); } });
    for (const m of after) for (const [g, c] of m) { open[g]++; wait[g] += c; }
    const rows = [...far.keys()].sort((a, b) => far[b] - far[a]), rank = new Int32Array(count), heap = [];
    rows.forEach((f, r) => { rank[f] = r; });
    const push = (r) => { let i = heap.push(r) - 1; while (i) { const p = (i - 1) >> 1; if (heap[p] <= r) break; heap[i] = heap[p]; i = p; } heap[i] = r; };
    const pop = () => { const top = heap[0], r = heap.pop(); if (heap.length) { let i = 0; for (;;) { let c = 2 * i + 1; if (c >= heap.length) break; if (c + 1 < heap.length && heap[c + 1] < heap[c]) c++; if (heap[c] >= r) break; heap[i] = heap[c]; i = c; } heap[i] = r; } return top; };
    rows.forEach((f, r) => { if (!open[f]) push(r); });
    let left = rows;
    while (out.length < count) {
      let r = -1;
      if (heap.length) r = pop();
      else {                                       // im Kreis verdeckt: die Fläche, bei der es am wenigsten auffällt
        let best = Infinity; left = left.filter((f) => !done[f]);
        for (const f of left) if (wait[f] < best) { best = wait[f]; r = rank[f]; }
      }
      const f = rows[r]; if (done[f]) continue;
      done[f] = 1; out.push(f);
      for (const [g, c] of after[f]) { wait[g] -= c; if (!--open[g] && !done[g]) push(rank[g]); }
    }
    return out;
  };
  return { seen, order };
}
/** Was die Kamera sieht ("view") oder die ganze Szene mit z nach oben ("print") als OFF-Text */
function __model(space) {
  if (!__last) throw new Error("Es gibt noch keine Szene: renderer.render(szene, kamera) wurde nicht aufgerufen.");
  const { scene, camera, renderer } = __last, view = space === "view", P = [], F = [], T = [], limit = view ? 40000 : 400000;
  scene.updateMatrixWorld(); camera.updateMatrixWorld();
  let other = 0;
  scene.traverseVisible((o) => {
    if (o.isLine || o.isPoints || o.isSprite) other++;
    const g = o.geometry; if (!o.isMesh || !g || !g.attributes.position) return;
    const n = o.isInstancedMesh ? o.count : 1, idx = g.index, total = idx ? idx.count : g.attributes.position.count, mats = [o.material].flat();
    const from = Math.max(0, g.drawRange.start), to = Math.min(total, from + g.drawRange.count);
    const parts = Array.isArray(o.material) && g.groups.length ? g.groups.map((q) => [Math.max(from, q.start), Math.min(to, q.start + q.count), mats[q.materialIndex]]) : [[from, to, mats[0]]];
    const v = o.position.clone(), local = o.matrixWorld.clone(), V = [];
    for (let i = 0; i < g.attributes.position.count; i++) { o.getVertexPosition(i, v); V.push(v.clone()); }
    for (let k = 0; k < n; k++) {
      const m = o.matrixWorld.clone(); if (o.isInstancedMesh) { o.getMatrixAt(k, local); m.multiply(local); }
      if (view) m.premultiply(camera.matrixWorldInverse);
      const flip = m.determinant() < 0, W = V.map((p) => p.clone().applyMatrix4(m)), S = view ? W.map((p) => p.clone().applyMatrix4(camera.projectionMatrix)) : null, at = new Map();
      for (const [a, b, mat] of parts) {
        if (!mat || mat.visible === false || (mat.transparent && mat.opacity < 0.05)) continue;
        let base = mat.color ? mat.color.clone() : null;
        if (base && o.isInstancedMesh && o.instanceColor) base.multiply(base.clone().fromArray(o.instanceColor.array, 3 * k));
        const C = mat.vertexColors && base && g.attributes.color;
        for (let j = a; j + 2 < b; j += 3) {
          let t = [0, 1, 2].map((d) => (idx ? idx.getX(j + d) : j + d)); if (flip) t = [t[0], t[2], t[1]];
          if (view) {
            if (t.some((i) => camera.isPerspectiveCamera ? W[i].z > -camera.near : W[i].z > 0)) continue;
            const q = t.map((i) => S[i]);
            if (["x", "y"].some((c) => q.every((p) => p[c] > 1) || q.every((p) => p[c] < -1))) continue;
            const area = (q[1].x - q[0].x) * (q[2].y - q[0].y) - (q[2].x - q[0].x) * (q[1].y - q[0].y);
            if (Math.abs(area) < 1e-12 || (mat.side === 0 && area < 0) || (mat.side === 1 && area > 0)) continue;
            if (area < 0) t = [t[0], t[2], t[1]];
          }
          let color = base;
          if (C) { color = base.clone(); const s = [0, 0, 0]; for (const i of t) { s[0] += C.getX(i) / 3; s[1] += C.getY(i) / 3; s[2] += C.getZ(i) / 3; } color.r *= s[0]; color.g *= s[1]; color.b *= s[2]; }
          T.push({ t, W, S, at, hex: color ? color.getHex() : -1 });
          if (T.length > 1500000) throw new Error("Die Szene ist zu groß. Mit einfacheren Formen (weniger Unterteilungen) geht es.");
        }
      }
    }
  });
  const look = view ? __visible(T, plotart.width / plotart.height) : null, seen = look && look.seen, face = new Int32Array(T.length).fill(-1);
  let prev = null;
  T.forEach(({ t, W, at, hex }, n) => {
    if (seen && !seen[n]) { prev = null; return; }
    const N = W[t[1]].clone().sub(W[t[0]]).cross(W[t[2]].clone().sub(W[t[0]])).normalize();
    const f = t.map((i) => {                         // gleiche Stelle = gleicher Punkt, auch wenn Three.js ihn doppelt führt
      const p = W[i], key = p.x.toFixed(5) + "," + p.y.toFixed(5) + "," + p.z.toFixed(5);
      if (!at.has(key)) { at.set(key, P.length); P.push(view ? [p.x, p.y, -p.z] : [p.x, -p.z, p.y]); }
      return at.get(key);
    });
    if (new Set(f).size < 3) return;
    if (view) f.reverse();
    // zwei Dreiecke in einer Ebene mit gemeinsamer Kante werden ein Viereck: keine Diagonalen in der Zeichnung
    const same = prev && prev.hex === hex && prev.f.length === 3 && prev.N.dot(N) > 0.99999 ? f.filter((i) => prev.f.includes(i)) : [];
    if (same.length === 2) prev.f.splice(prev.f.findIndex((i, d) => same.includes(i) && same.includes(prev.f[(d + 1) % 3])) + 1, 0, f.find((i) => !prev.f.includes(i)));
    else F.push(prev = { f, hex, N });
    face[n] = F.length - 1;
    if (F.length > limit) throw new Error("Die Szene hat mehr als " + limit.toLocaleString("de-AT") + " sichtbare Flächen. Mit einfacheren Formen (weniger Unterteilungen) geht es.");
  });
  if (!F.length) throw new Error(other ? "Übertragen lassen sich nur Flächen (Mesh), in der Szene sind nur Linien oder Punkte." : "In der Szene ist keine Fläche zu sehen.");
  const rows = view ? look.order(face, F.map(({ f }) => f.reduce((s, i) => s + P[i][2], 0) / f.length)).map((i) => F[i]) : F;   // hinten zuerst
  const rgb = (h) => h < 0 ? "" : " " + [h >> 16, (h >> 8) & 255, h & 255].join(" "), c = renderer.getClearColor(__color());
  const bg = scene.background && scene.background.isColor ? scene.background : renderer.getClearAlpha() > 0 ? c : null;
  return { off: "OFF\\n" + P.length + " " + F.length + " 0\\n" + P.map((p) => p.map((x) => +x.toPrecision(6)).join(" ")).join("\\n") + "\\n" + rows.map(({ f, hex }) => f.length + " " + f.join(" ") + rgb(hex)).join("\\n") + "\\n",
    faces: F.length, other, background: bg ? "#" + bg.getHexString() : "#ffffff", near: camera.near,
    fov: camera.isPerspectiveCamera ? camera.getEffectiveFOV() : null, span: camera.isPerspectiveCamera ? null : (camera.top - camera.bottom) / camera.zoom };
}
addEventListener("message", async (e) => {
  const m = e.data || {}; if (m.type !== "model" && m.type !== "glb") return;
  try {
    if (m.type === "model") { __post({ type: "scene", space: m.space, ...__model(m.space) }); return; }
    if (!__last) __model("view");
    const { GLTFExporter } = await import("three/addons/exporters/GLTFExporter.js");
    __post({ type: "glb", data: await new GLTFExporter().parseAsync(__last.scene, { binary: true, onlyVisible: true }) });
  } catch (err) { __post({ type: "scenefail", message: String(err && err.message || err) }); }
});`;
  const THREE_HEAD = '<style>canvas:not([data-bild]){width:auto!important;height:auto!important}</style>';
  // Bilder und Modelle aus „Daten“ laden; __color() liefert eine neue Farbe
  const THREE_MODULE = `<script type="module">import { DefaultLoadingManager, Color } from "three"; DefaultLoadingManager.setURLModifier(__file); window.__color = () => new Color();${CLOSE}`;

  // ================================================================== Ausführen
  let lines = null, page = null, size = null;                   // Zeilen-Zuordnung, fertige Seite, Größe des Rahmens
  function showProblems(list, kind = "") {
    for (const p of list.slice(0, 12)) appendLog(`${p.line ? "Zeile " + p.line + ": " : ""}${kind}${p.message}${p.code ? ` (TS${p.code})` : ""}\n`, "err");
    if (list.length > 12) appendLog(`… und ${list.length - 12} weitere\n`, "err");
    if (list.length) markErrorLine(list[0].line);
  }
  async function run() {
    const id = ++state.req, lang = state.lang, code = getCode(), late = () => id !== state.req || lang !== state.lang;
    persist();
    if (!worker) setBusy(true, "TypeScript wird gestartet …");
    try {
      const r = await ask("compile", { code });
      if (late()) return;
      if (r.errors.length) { $("console").innerHTML = ""; clearErrorLine(); showProblems(r.errors); return; }
      const three = lang === "three" || usesThree(r.imports), found = await collect(r.imports, three), files = await assets(code);
      if (late()) return;
      if (found.problems.length) { $("console").innerHTML = ""; clearErrorLine(); showProblems(found.problems); return; }
      const modules = `<script>const PLOTART_MODULES = ${inline(JSON.stringify(found.modules)).replace(/<!--/g, "<\\u0021--")};${MODULES_JS}${CLOSE}`, MODULE = '<script type="module">';
      allow(code); lines = r.lines;
      if (three) {
        const m = /\bplotart\s*\.\s*size\s*\(\s*(\d{2,5})\s*,\s*(\d{2,5})\s*\)/.exec(r.js), w = m ? +m[1] : 1080, h = m ? +m[2] : 1080;
        page = frameDoc([THREE_HEAD, filesScript(files), modules, `<script>${THREE_JS}${CLOSE}`, THREE_MODULE], r.js, { w, h }, ["", ""], MODULE);
        document.body.dataset.three = "1";
        size = { w }; Object.assign(state, { width: w, height: h, unit: "px" });
      } else {
        const lib = await p5Library(), extras = await Langs.p5Extras(code);
        if (late()) return;
        page = p5Doc(r.js + "\n" + P5_EXPOSE, lib, { libs: extras.libs, hooks: extras.hooks + modules + `<script>${P5_TS_JS}${CLOSE}`, tag: MODULE });
        delete document.body.dataset.three; size = null;
      }
      openFrame(lang === "three" ? "Three.js" : three ? "TypeScript mit Three.js" : "TypeScript", true);
      fitFrame(); $("p5View").srcdoc = page;
      setBusy(false);
      if (lang === "typescript") {
        const bad = (await ask("check", { code, mode: three ? "three" : "p5", strict: /^\s*\/\/\s*@strict\b/m.test(code) })).filter((d) => !(d.code === 2307 && /https:/.test(d.message)));
        if (late()) return;
        if (bad.length) { showProblems(bad, "Typ passt nicht: "); appendLog("Das Bild läuft trotzdem. Die Hinweise zeigen Stellen, an denen Code und Typen nicht zusammenpassen.\n", "muted"); }
        else appendLog("✓ Typen geprüft\n", "muted");
      }
    } catch (e) { if (!late()) $("console").innerHTML = `<span class="err">${esc(e.message)}</span>`; }
    finally { if (id === state.req) setBusy(false); }
  }
  /** Three.js liest die Fenstergröße: Der Rahmen ist innen immer so breit wie das Bild und wird außen nur verkleinert gezeigt. */
  function fitFrame() {
    const f = $("p5View").style, on = size && !$("p5View").hidden && document.body.dataset.three;
    if (!on) { if (f.transform) f.width = f.height = f.transform = f.transformOrigin = ""; return; }
    const k = $("sheet").clientWidth / size.w || 1;
    f.width = size.w + "px"; f.height = Math.round($("sheet").clientHeight / k) + "px"; f.transformOrigin = "0 0"; f.transform = `scale(${k})`;
  }
  new ResizeObserver(fitFrame).observe($("sheet"));

  // ================================================================== was aus einer Szene werden kann
  let wanted = null;
  const need = (type, space) => { if (!document.body.dataset.three) { toast("Zuerst die Szene ausführen"); return; } wanted = space; p5Post({ type, space }); };
  function stl(off) {                             // längste Seite 80 mm, wie beim STL-Export der Skizzen
    const rows = off.split("\n"), n = +rows[1].split(" ")[0], P = rows.slice(2, 2 + n).map((l) => l.split(" ").map(Number));
    let span = 0; for (const c of [0, 1, 2]) { let lo = Infinity, hi = -Infinity; for (const p of P) { lo = Math.min(lo, p[c]); hi = Math.max(hi, p[c]); } span = Math.max(span, hi - lo); }
    const s = 80 / (span || 1);
    return Langs.kit.stl([rows[0], rows[1], ...P.map((p) => p.map((x) => x * s).join(" ")), ...rows.slice(2 + n)].join("\n"));
  }
  async function toPlotart(m) {
    const name = `${fileStem()}.off`, title = ((/^\/\/\s*(.+)/.exec(getCode()) || [])[1] || "Szene aus Three.js").replace(/["\\]/g, "'"), num = (x) => +x.toPrecision(6);
    let ref = JSON.stringify(name);
    if (DESKTOP) await backend.call("asset_put", { name, data: btoa(m.off) });
    else if (m.off.length > 600000) { toast("Die Szene ist zu groß für die Browser-Version. Am Computer geht es.", 5000); return; }
    else ref = `"""${m.off}"""`;
    const source = `"""${title}"""\n# Szene aus Three.js, so wie die Kamera sie gesehen hat. Hier lässt sie sich plotten, drucken und als SVG speichern.\n` +
      `size(${state.width}, ${state.height})\nmodell = load_mesh(${ref}, center=False, up="y")\npunkte, flaechen = modell\n\nbackground("${m.background}")\n` +
      (m.fov ? `perspective(radians(${num(m.fov)}), ${num(m.near)})\n` : `ortho(${num(state.height / m.span)})\n`) + "camera(0, 0, 0, 0, 0, -1)\nambient_light(130)\ndirectional_light(color(150), 0.4, 0.8, -0.7)\n\n" +
      `farbe = param("Farbe", "#d9d4c7")\nif param("Linien", True):\n    stroke(param("Linienfarbe", "#1f2226"))\n    stroke_weight(param("Strichstärke", 0.8, 0.1, 5.0))\nelse:\n    no_stroke()\n` +
      `mesh(punkte, flaechen, False, [f or farbe for f in modell.colors] if modell.colors else [farbe] * len(flaechen), in_order=True)\n`;
    setLang("python", source); state.params = {}; state.specSig = null; window.run(0);
    if (DESKTOP) refreshAssets();
    toast(DESKTOP ? `Übertragen, das Modell liegt in daten/${name}` : "Nach plotart übertragen", 4000);
  }
  function message(m) {
    if (m.type === "error" && lines && m.line) m.line = lines[Math.min(m.line, lines.length) - 1] ?? m.line;
    if (m.type === "scenefail") toast(m.message, 6000);
    if (m.type === "glb") deliver(new Blob([m.data], { type: "model/gltf-binary" }), `${fileStem()}.glb`);
    if (m.type === "scene") {
      if (m.space === "print") deliver(stl(m.off), `${fileStem()}.stl`); else toPlotart(m).catch((e) => toast(e.message));
      if (m.other) toast("Linien und Punkte der Szene sind nicht dabei, nur Flächen.", 5000);
    }
    return ["scene", "scenefail", "glb"].includes(m.type);
  }
  /** Die laufende Skizze als eine einzige HTML-Datei, die ohne Studio und ohne Internet funktioniert */
  function savePage() {
    if (!page) { toast("Zuerst ausführen"); return; }
    const now = JSON.stringify(state.params).replace(/</g, "\\u003c");
    const html = page.replace("</head>", () => `<title>${esc(fileStem())}</title><meta name="viewport" content="width=device-width"><style>canvas{object-fit:contain}</style><script>Object.assign(PLOTART.params, ${now});${CLOSE}</head>`);
    deliver(new Blob([html], { type: "text/html" }), `${fileStem()}.html`);
  }

  // ================================================================== Vorschläge beim Tippen (Strg+Leertaste)
  async function hint(cm) {
    const code = cm.getValue(), cur = cm.getCursor(), pos = cm.indexFromPos(cur);
    const r = await ask("complete", { code, pos, mode: state.lang === "three" || /["']three["']/.test(code) ? "three" : "p5" }).catch((e) => { toast(e.message); return null; });
    return r && { list: r.names, from: CodeMirror.Pos(cur.line, cur.ch - r.word), to: cur };
  }

  // ================================================================== Vorlagen und Anmeldung
  const TS_TEMPLATE = `// TypeScript: zeichnen wie mit p5.js, dazu prüft das Studio die Typen.
// plotart.param("Name", Standard, Min, Max) erzeugt einen Regler. Strg+Leertaste schlägt Befehle vor.
// Mit import * as THREE from "three" wird daraus eine 3D-Skizze.

interface Kreis { x: number; y: number; r: number; }
let kreise: Kreis[] = [];

${"function"} setup(): void {
  createCanvas(800, 800);
  for (let i = 0; i < 60; i++) kreise.push({ x: random(width), y: random(height), r: random(20, 120) });
}

${"function"} draw(): void {
  const tempo: number = plotart.param("Tempo", 1, 0, 5);
  background(246, 243, 236);
  noFill();
  stroke(31, 95, 191, 160);
  for (const k of kreise) {
    for (let r = k.r; r > 0; r -= 6) circle(k.x, k.y, r * (1 + 0.2 * sin(frameCount * 0.02 * tempo + k.x)));
  }
}
`;
  const THREE_TEMPLATE = `// Three.js: 3D-Szene mit Kamera, Licht und Körpern (threejs.org). Mit der Maus drehen, mit dem Rad zoomen.
// plotart.param() erzeugt Regler; in der Schleife abgefragt, wirken sie sofort. Der Seed gilt für Math.random().
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const { width, height } = plotart.size(1080, 1080);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(width, height);
document.body.appendChild(renderer.domElement);

const szene = new THREE.Scene();
szene.background = new THREE.Color("#f6f3ec");
const kamera = new THREE.PerspectiveCamera(40, width / height, 0.1, 100);
kamera.position.set(6, 5, 8);
const steuerung = new OrbitControls(kamera, renderer.domElement);

szene.add(new THREE.HemisphereLight("#ffffff", "#b7a98f", 2));
const sonne = new THREE.DirectionalLight("#ffffff", 2.5);
sonne.position.set(4, 8, 3);
szene.add(sonne);

const form = new THREE.Mesh(
  new THREE.TorusKnotGeometry(1.6, 0.5, 200, 32, plotart.param("Windungen", 2, 1, 7), 3),
  new THREE.MeshStandardMaterial({ color: plotart.param("Farbe", "#1f5fbf"), roughness: 0.4 }),
);
szene.add(form);

renderer.setAnimationLoop(() => {
  form.rotation.y += 0.01 * plotart.param("Tempo", 1, 0, 5);
  steuerung.update();
  renderer.render(szene, kamera);
});
`;
  const commands = () => document.body.dataset.three ? [
    { label: "Szene nach plotart übertragen", icon: "arrow-left-right", fn: () => need("model", "view"), words: "python plotter svg linien" },
    { label: "Szene als GLB speichern", icon: "box", fn: () => need("glb"), words: "3d modell blender" },
    { label: "Szene als STL speichern", icon: "cuboid", fn: () => need("model", "print"), words: "3d druck" },
  ] : [];
  const more = { framed: true, run, message, commands: () => [...commands(), { label: "Als Web-Seite speichern", icon: "globe", fn: savePage, words: "html website" }], hint,
    leave() { size = null; page = null; lines = null; delete document.body.dataset.three; fitFrame(); } };
  Langs.register("typescript", { name: "TypeScript", option: "TypeScript", ext: ".ts", template: TS_TEMPLATE, ...more });
  Langs.register("three", { name: "Three.js", option: "Three.js (3D)", ext: ".three.js", template: THREE_TEMPLATE, ...more });

  const conv = document.createElement("button");
  conv.className = "btn three-only"; conv.id = "threeConvert"; conv.title = "Die Szene, wie sie gerade zu sehen ist, in eine plotart-Skizze übernehmen: zum Plotten, Drucken und als SVG";
  conv.innerHTML = icon("arrow-left-right") + "Nach plotart"; conv.onclick = () => need("model", "view");
  $("scadConvert").after(conv);
  $("expPng").insertAdjacentHTML("afterend", '<button class="btn wide three-only" id="threeGlb" style="margin-top:8px" title="3D-Modell der Szene, zum Beispiel für Blender">3D-Modell speichern (GLB)</button>' +
    '<button class="btn wide three-only" id="threeStl" style="margin-top:8px" title="Für den 3D-Druck, längste Seite 80 mm">STL speichern</button>' +
    '<button class="btn wide ts-only" id="tsPage" style="margin-top:8px" title="Eine HTML-Datei, die ohne Studio und ohne Internet läuft">Als Web-Seite speichern</button>');
  $("threeGlb").onclick = () => need("glb"); $("threeStl").onclick = () => need("model", "print"); $("tsPage").onclick = savePage;
  return { hint, threeName, ask };
})();
