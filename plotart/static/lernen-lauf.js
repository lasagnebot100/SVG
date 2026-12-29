/* plotart Kurse – führt Übungen aus, die im Browser laufen: p5.js, TypeScript, Three.js und Shader.
   Skizzen laufen in einem abgeschirmten iframe ohne Zugriff auf die Seite. Beim Zeichnen zählt es mit, welche Funktionen
   wie oft liefen (für die Ziele der Übung), und merkt sich alle Pfade (für das Plotter-Projekt).

   Lauf.start(box, { lang, source, params, seed, onParams, onError, onLog, onReport }) → { set(name, wert), paths(), grid(), stop() } */
const Lauf = (() => {
  "use strict";
  const CLOSE = "</" + "script>", inline = (code) => code.replace(/<\/script/gi, "<\\/script").replace(/<!--/g, "<\\!--");
  const once = new Map(), load = (key, fn) => { if (!once.has(key)) once.set(key, fn().catch((e) => { once.delete(key); throw e; })); return once.get(key); };
  const text = (name) => load(name, async () => { const r = await fetch(name); if (!r.ok) throw new Error(`${name} konnte nicht geladen werden.`); return r.text(); });
  const pack = (name) => load(name, async () => {               // gzip-gepacktes JSON; manche Server packen es schon beim Senden aus
    const r = await fetch(name); if (!r.ok) throw new Error(`${name} konnte nicht geladen werden.`);
    const data = new Uint8Array(await r.arrayBuffer());
    return (data[0] === 0x1f && data[1] === 0x8b ? new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream("gzip"))) : new Response(data)).json();
  });

  // ================================================================== im iframe
  const RUNTIME = `
const __post = (m) => parent.postMessage(Object.assign({ plotartKurs: LAUF.id }, m), "*");
const __specs = [], __max = {}; let __n = {}, __timer = null;
const __kind = (d, lo, st) => typeof d === "boolean" ? "bool" : typeof d === "string" ? (d.startsWith("#") ? "color" : "text")
  : [d, lo ?? 0, st ?? 1].every(Number.isInteger) ? "int" : "float";
window.plotart = { seed: LAUF.seed, param(name, def, min, max, step) {
  if (!__specs.find((s) => s.name === name)) {
    const opts = Array.isArray(min) ? min : null, kind = opts ? "choice" : __kind(def, min, step), num = kind === "int" || kind === "float";
    const lo = num ? min ?? 0 : null, hi = num ? max ?? Math.max(kind === "int" ? 10 : 1, def * 3) : null;
    __specs.push({ name, label: name, default: def, kind, choices: opts && opts.map((o) => [String(o), String(o)]), min: lo, max: hi,
      step: num ? step ?? (kind === "int" ? 1 : +((hi - lo) / 200).toFixed(6) || 0.001) : null });
    clearTimeout(__timer); __timer = setTimeout(() => __post({ type: "params", specs: __specs }), 30);
  }
  return name in LAUF.params ? LAUF.params[name] : def;
} };
const __count = (name) => { __n[name] = (__n[name] || 0) + 1; };
const __picture = () => { for (const k in __n) __max[k] = Math.max(__max[k] || 0, __n[k]); __n = {}; };
const __report = (w, h) => __post({ type: "report", report: { calls: __max, params: __specs.map((s) => s.name), w, h } });
const __where = (e, line) => { for (const m of String(e && e.stack || "").matchAll(/srcdoc:(\\d+)/g)) if (m[1] - LAUF.line0 > 0) return m[1] - LAUF.line0;
  return line > LAUF.line0 ? line - LAUF.line0 : null; };
window.onerror = (msg, src, line, col, e) => { __post({ type: "error", message: String(msg).replace(/^Uncaught /, ""), line: __where(e, line) }); };
addEventListener("unhandledrejection", (e) => __post({ type: "error", message: String(e.reason), line: __where(e.reason, 0) }));
for (const k of ["log", "info", "warn", "error"]) console[k] = (...a) =>
  __post({ type: "log", level: k, text: a.map((x) => typeof x === "object" ? JSON.stringify(x) : String(x)).join(" ") });
const __canvas = () => window.__own || document.querySelector("canvas");
addEventListener("message", (e) => { const m = e.data || {};
  if (m.type === "set") LAUF.params[m.name] = m.value;
  if (m.type === "paths") __post({ type: "paths", paths: typeof __paths === "function" ? __paths() : null });
  if (m.type === "grid") { const c = __canvas(); __post({ type: "grid", png: c ? c.toDataURL("image/png") : null }); }
});`;

  // Alle Pfade mitschreiben, die auf der Leinwand landen: So bekommt der Plotter echte Linien und keine nachgezogenen Bildpunkte.
  const RECORDER = `
let __shapes = [], __numbers = 0;
{ const P = CanvasRenderingContext2D.prototype, cur = new WeakMap(), LIMIT = 900000;
  const at = (c) => cur.get(c) || (cur.set(c, []), cur.get(c));
  const pt = (c, x, y) => { const m = c.getTransform(); return [m.a * x + m.c * y + m.e, m.b * x + m.d * y + m.f]; };
  const move = (c, x, y) => at(c).push({ p: pt(c, x, y), closed: 0 });
  const add = (c, x, y) => { const s = at(c), l = s[s.length - 1]; if (!l || l.closed) return move(c, x, y); l.p.push(...pt(c, x, y)); };
  const wrap = (name, fn) => { const old = P[name]; P[name] = function (...a) { try { fn(this, ...a); } catch (e) {} return old.apply(this, a); }; };
  const last = new WeakMap();                                        // letzter Punkt in den Maßen des Aufrufs, für Kurven
  wrap("beginPath", (c) => cur.set(c, []));
  wrap("moveTo", (c, x, y) => { move(c, x, y); last.set(c, [x, y]); });
  wrap("lineTo", (c, x, y) => { add(c, x, y); last.set(c, [x, y]); });
  wrap("closePath", (c) => { const s = at(c); if (s.length) s[s.length - 1].closed = 1; });
  const curve = (c, q) => { const a = last.get(c) || q[0], n = 24, all = [a, ...q];
    for (let i = 1; i <= n; i++) { const t = i / n; let r = all.map((v) => v.slice());
      while (r.length > 1) r = r.slice(1).map((v, k) => [r[k][0] + (v[0] - r[k][0]) * t, r[k][1] + (v[1] - r[k][1]) * t]);
      add(c, r[0][0], r[0][1]); } last.set(c, q[q.length - 1]); };
  wrap("bezierCurveTo", (c, a, b, d, e, x, y) => curve(c, [[a, b], [d, e], [x, y]]));
  wrap("quadraticCurveTo", (c, a, b, x, y) => curve(c, [[a, b], [x, y]]));
  const ellipse = (c, x, y, rx, ry, rot, a0, a1, ccw) => { let d = a1 - a0; const T = Math.PI * 2;
    if (Math.abs(d) >= T - 1e-6) d = ccw ? -T : T; else { d = ((d % T) + T) % T; if (ccw && d) d -= T; }
    const m = c.getTransform(), r = Math.max(rx, ry) * Math.hypot(m.a, m.b), n = Math.max(6, Math.min(90, Math.ceil(Math.abs(d) * Math.sqrt(r) * 1.1))), s = at(c), join = s.length && !s[s.length - 1].closed;
    for (let i = 0; i <= n; i++) { const w = a0 + d * i / n, u = rx * Math.cos(w), v = ry * Math.sin(w), X = x + u * Math.cos(rot) - v * Math.sin(rot), Y = y + u * Math.sin(rot) + v * Math.cos(rot);
      i || join ? add(c, X, Y) : move(c, X, Y); last.set(c, [X, Y]); }
    if (Math.abs(d) > T - 1e-6 && !join) at(c)[at(c).length - 1].closed = 1; };
  wrap("arc", (c, x, y, r, a, b, w) => ellipse(c, x, y, r, r, 0, a, b, w));
  wrap("ellipse", (c, x, y, rx, ry, rot, a, b, w) => ellipse(c, x, y, rx, ry, rot, a, b, w));
  const rect = (c, x, y, w, h) => { move(c, x, y); add(c, x + w, y); add(c, x + w, y + h); add(c, x, y + h); const s = at(c); s[s.length - 1].closed = 1; };
  wrap("rect", rect);
  if (P.roundRect) wrap("roundRect", (c, x, y, w, h) => rect(c, x, y, w, h));
  const hex = (v) => { if (typeof v !== "string") return null; if (v[0] === "#") return v.slice(0, 7); const n = v.match(/[\\d.]+/g).map(Number);
    return n.length > 3 && n[3] < 0.02 ? null : "#" + n.slice(0, 3).map((x) => Math.round(x).toString(16).padStart(2, "0")).join(""); };
  const put = (c, kind, subs) => { const color = hex(kind === "f" ? c.fillStyle : c.strokeStyle);
    if (!color || c.canvas !== __canvas() || __numbers > LIMIT) return;
    const m = c.getTransform(), w = kind === "f" ? 0 : c.lineWidth * Math.hypot(m.a, m.b);
    for (const s of subs) if (s.p.length > 3) { __numbers += s.p.length; __shapes.push([kind, color, w, s.p.slice(), kind === "f" ? 1 : s.closed]); } };
  wrap("stroke", (c, path) => { if (!path) put(c, "s", at(c)); });
  wrap("fill", (c, path) => { if (!path || typeof path === "string") put(c, "f", at(c)); });
  const box = (c, x, y, w, h) => [pt(c, x, y), pt(c, x + w, y), pt(c, x + w, y + h), pt(c, x, y + h)];
  const covers = (c, q) => c.canvas === __canvas() && Math.min(...q.map((p) => p[0])) <= 1 && Math.min(...q.map((p) => p[1])) <= 1
    && Math.max(...q.map((p) => p[0])) >= c.canvas.width - 1 && Math.max(...q.map((p) => p[1])) >= c.canvas.height - 1;
  wrap("fillRect", (c, x, y, w, h) => { const q = box(c, x, y, w, h), a = /rgba.*,\\s*([\\d.]+)\\)/.exec(c.fillStyle);
    if (covers(c, q)) { if (!a || +a[1] > 0.5) { __shapes = []; __numbers = 0; } return; }      // deckender Hintergrund: neues Blatt
    put(c, "f", [{ p: q.flat(), closed: 1 }]); });
  wrap("strokeRect", (c, x, y, w, h) => put(c, "s", [{ p: box(c, x, y, w, h).flat(), closed: 1 }]));
  wrap("clearRect", (c, x, y, w, h) => { if (covers(c, box(c, x, y, w, h))) { __shapes = []; __numbers = 0; } });
}
function __paths() {
  const c = __canvas(); if (!c || !__shapes.length) return null;
  const w = window.width || c.width, k = w / c.width, r = (v) => Math.round(v * 100) / 100;
  return { w, h: c.height * k, shapes: __shapes.map(([kind, color, weight, p, closed]) => [kind, color, r(weight * k), p.map((v) => r(v * k)), closed]) };
}`;
  const P5_HOOKS = `
for (const name of ["circle","ellipse","rect","square","line","triangle","quad","arc","point","bezier","curve","vertex","box","sphere","cylinder","cone","torus","plane","text","image",
  "translate","rotate","scale","fill","noFill","stroke","noStroke","random","noise","sin","cos","dist","map","updatePixels","loadPixels"]) {
  const old = p5.prototype[name]; if (typeof old === "function") p5.prototype[name] = function (...a) { __n[name] = (__n[name] || 0) + 1; return old.apply(this, a); }; }
p5.prototype.registerMethod("init", function () { this.randomSeed(LAUF.seed); this.noiseSeed(LAUF.seed); });
let __drawn = 0;
p5.prototype.registerMethod("post", function () { __picture(); __drawn++; if (__drawn === 1 || __drawn === 40 || !this.isLooping()) __report(this.width, this.height); });
addEventListener("load", () => setTimeout(() => { if (__drawn || !__canvas()) return; __picture(); __report(window.width || __canvas().width, window.height || __canvas().height); }, 120));`;
  const MODULES = `
{ const map = {}; for (const [name, code] of Object.entries(LAUF_MODULE)) map[name] = URL.createObjectURL(new Blob([code], { type: "text/javascript" }));
  const s = document.createElement("script"); s.type = "importmap"; s.textContent = JSON.stringify({ imports: map }); document.head.appendChild(s); }`;
  const THREE = `
Object.defineProperty(window, "devicePixelRatio", { get: () => 1, configurable: true });
plotart.size = (w, h) => { plotart.width = w; plotart.height = h; return { width: w, height: h }; };
{ let s = LAUF.seed >>> 0;
  Math.random = () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const get = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (type, a) { return get.call(this, type, /webgl/.test(type) ? { ...a, preserveDrawingBuffer: true } : a); };
  const raf = requestAnimationFrame.bind(window); let n = 0;
  window.requestAnimationFrame = (fn) => raf((t) => { fn(t); n++; const c = __canvas(); if (c && (n === 1 || n === 40)) { __max.frame = n; __report(c.width, c.height); } });
}`;
  const P5_NAMES = ["preload", "setup", "draw", "windowResized", "keyPressed", "keyReleased", "keyTyped", "mouseMoved", "mouseDragged", "mousePressed", "mouseReleased", "mouseClicked",
    "doubleClicked", "mouseWheel", "touchStarted", "touchMoved", "touchEnded"];
  function doc(setup, head, code, tag = "<script>") {
    const before = ['<!DOCTYPE html><html lang="de"><head><meta charset="utf-8">',
      "<style>html,body{margin:0;height:100%;overflow:hidden;background:transparent}body{display:grid;place-items:center}main{display:contents}canvas{display:block;max-width:100vw!important;max-height:100vh!important;width:auto!important;height:auto!important;object-fit:contain}</style>",
      "<script>const LAUF = __LAUF__;" + RUNTIME + CLOSE, ...head, "</head><body>" + tag].join("\n") + "\n";
    return before.replace("__LAUF__", () => JSON.stringify({ ...setup, line0: before.split("\n").length - 1 }).replace(/</g, "\\u003c")) + inline(code) + "\n" + CLOSE + "</body></html>";
  }

  // ================================================================== TypeScript: übersetzt der Worker des Studios
  let worker = null, jobs = new Map(), jobId = 0;
  function ts(job, data) {
    if (!worker) { worker = new Worker("ts-worker.js");
      worker.onmessage = (e) => { const j = jobs.get(e.data.id); jobs.delete(e.data.id); if (j) e.data.error ? j.no(new Error("TypeScript: " + e.data.error)) : j.ok(e.data.result); };
      worker.onerror = () => { worker = null; for (const j of jobs.values()) j.no(new Error("TypeScript konnte nicht gestartet werden.")); jobs.clear(); }; }
    return new Promise((ok, no) => { const id = ++jobId; jobs.set(id, { ok, no }); worker.postMessage({ id, job, ...data }); });
  }
  async function modules(imports) {
    const lib = imports.some((i) => /^three(\/|$)/.test(i.name)) ? await pack("vendor/three.pack") : {}, out = { p5: "export default window.p5;" };
    const add = (name) => { if (name in out || !(name in lib)) return; out[name] = lib[name]; for (const m of lib[name].matchAll(/["'](three(?:\/[\w./-]+)?)["']/g)) add(m[1]); };
    for (const { name, line } of imports) { add(name); if (!(name in out) && !/^https:/.test(name)) throw Object.assign(new Error(`Das Paket „${name}“ ist nicht dabei. Dabei sind „three“ und „p5“.`), { line }); }
    return out;
  }

  // ================================================================== Skizzen
  let count = 0;
  async function sketch(box, o, alive) {
    const id = ++count, setup = { id, seed: o.seed, params: o.params }, lib = async () => `<script>${inline(await text("vendor/p5.min.js"))}${CLOSE}`;
    let page, lines = null, check = null;
    if (o.lang === "p5") page = doc(setup, [await lib(), `<script>${RECORDER}${P5_HOOKS}${CLOSE}`], o.source);
    else {
      const r = await ts("compile", { code: o.source });
      if (!alive()) return null;
      if (r.errors.length) { for (const e of r.errors.slice(0, 5)) o.onError({ message: `${e.message} (TS${e.code})`, line: e.line }); return null; }
      lines = r.lines;
      const mods = await modules(r.imports), three = "three" in mods, head = `<script>const LAUF_MODULE = ${inline(JSON.stringify(mods))};${MODULES}${CLOSE}`;
      page = three ? doc(setup, [head, `<script>${THREE}${CLOSE}`], r.js, '<script type="module">')
        : doc(setup, [await lib(), `<script>${RECORDER}${P5_HOOKS}${CLOSE}`, head], r.js + "\n;" + P5_NAMES.map((n) => `if (typeof ${n} === "function") window.${n} = ${n};`).join(""), '<script type="module">');
      if (o.lang === "typescript") check = () => ts("check", { code: o.source, mode: three ? "three" : "p5", strict: false }).then((list) => { if (alive()) o.onTypes?.(list); }, () => {});
    }
    if (!alive()) return null;
    const frame = document.createElement("iframe"), waiting = {};
    frame.setAttribute("sandbox", "allow-scripts"); frame.title = "Bild der Übung"; frame.srcdoc = page;
    const hear = (e) => {
      const m = e.data || {}; if (e.source !== frame.contentWindow || m.plotartKurs !== id) return;
      if (m.type === "params") o.onParams(m.specs);
      else if (m.type === "error") o.onError({ message: m.message, line: lines && m.line ? lines[Math.min(m.line, lines.length) - 1] ?? m.line : m.line });
      else if (m.type === "log") o.onLog(m.text, m.level);
      else if (m.type === "report") o.onReport(m.report);
      else if (waiting[m.type]) { waiting[m.type](m); delete waiting[m.type]; }
    };
    addEventListener("message", hear);
    box.replaceChildren(frame);
    check?.();
    const ask = (type) => new Promise((ok) => { waiting[type] = ok; frame.contentWindow.postMessage({ type }, "*"); setTimeout(() => ok({}), 4000); });
    return { set: (name, value) => { o.params[name] = value; frame.contentWindow.postMessage({ type: "set", name, value }, "*"); return /function\s+draw\b|setAnimationLoop|requestAnimationFrame/.test(o.source) && !/\bnoLoop\s*\(/.test(o.source) && draws(o.source, name); },
      paths: async () => (await ask("paths")).paths || null, grid: async () => { const { png } = await ask("grid"); return png ? gridOf(await picture(png)) : null; },
      stop: () => { removeEventListener("message", hear); frame.remove(); } };
  }
  /** Fragt draw() den Regler selbst ab? Dann wirkt er sofort, sonst muss die Skizze neu starten. */
  function draws(source, name) {
    const at = source.search(/function\s+draw\b|setAnimationLoop/), where = source.indexOf(name);
    return at >= 0 && where > at;
  }

  // ================================================================== Shader
  const BUILTIN = { iResolution: "vec3", iTime: "float", iTimeDelta: "float", iFrame: "int", iMouse: "vec4" };
  function wrap(source) {                                       // wie wrap_fragment() in sketch/shader.py
    const src = source.replace(/^\s*#version[^\n]*\n?/gm, "").replace(/^\s*precision\s+\w+\s+\w+\s*;[^\n]*\n?/gm, "");
    const head = "#version 300 es\nprecision highp float;\nprecision highp int;\n";
    if (/\bvoid\s+main\s*\(/.test(src)) return head + "#line 1\n" + src;
    if (!/\bvoid\s+mainImage\s*\(/.test(src)) throw new Error("Der Shader braucht eine Funktion mainImage(out vec4 fragColor, in vec2 fragCoord) oder ein eigenes void main().");
    const own = Object.entries(BUILTIN).filter(([n]) => !new RegExp("\\buniform\\s+\\w+\\s+" + n + "\\b").test(src)).map(([n, t]) => `uniform ${t} ${n};`).join("\n");
    return head + own + "\nout vec4 plotart_FragColor;\n#line 1\n" + src + "\nvoid main() { vec4 c = vec4(0.0, 0.0, 0.0, 1.0); mainImage(c, gl_FragCoord.xy); plotart_FragColor = c; }\n";
  }
  /** „uniform float zoom; // 6 1 20“ → Regler: Start, kleinster und größter Wert (ebenso uniforms() in learn/project.py) */
  function uniforms(source) {
    return [...source.matchAll(/^\s*uniform\s+(float|int)\s+(\w+)\s*;[ \t]*(?:\/\/([^\n]*))?/gm)].filter((m) => !(m[2] in BUILTIN)).map(([, kind, name, note]) => {
      const n = (note || "").match(/-?\d+(?:\.\d+)?/g)?.map(Number) || [], start = n[0] ?? 1, [lo, hi] = n.length > 2 ? [n[1], n[2]] : [0, Math.max(1, start * 3)];
      return { name, label: name, kind, default: start, min: lo, max: hi, step: kind === "int" ? 1 : +((hi - lo) / 200).toFixed(6), choices: null };
    });
  }
  const SIZE = 720;
  function shader(box, o) {
    const canvas = document.createElement("canvas"), gl = canvas.getContext("webgl2", { preserveDrawingBuffer: true });
    canvas.width = canvas.height = SIZE; canvas.setAttribute("role", "img"); canvas.setAttribute("aria-label", "Bild der Übung");
    if (!gl) { o.onError({ message: "WebGL ist nicht verfügbar. Bitte im Browser die Hardwarebeschleunigung einschalten.", line: null }); return null; }
    const compile = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (gl.getShaderParameter(s, gl.COMPILE_STATUS)) return s;
      const m = /ERROR:\s*\d+:(\d+):\s*(.*)/.exec(gl.getShaderInfoLog(s) || ""); throw Object.assign(new Error(m ? `Shader: Zeile ${m[1]}: ${m[2]}` : "Shader: " + gl.getShaderInfoLog(s)), { line: m ? +m[1] : null }); };
    const prog = gl.createProgram(), specs = uniforms(o.source);
    o.onParams(specs);
    try {
      gl.attachShader(prog, compile(gl.VERTEX_SHADER, "#version 300 es\nin vec2 p;\nvoid main() { gl_Position = vec4(p, 0.0, 1.0); }"));
      gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, wrap(o.source))); gl.linkProgram(prog);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error("Shader: " + gl.getProgramInfoLog(prog));
    } catch (e) { o.onError({ message: e.message, line: e.line ?? null }); return null; }
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const a = gl.getAttribLocation(prog, "p"); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
    gl.useProgram(prog);
    const at = (n) => gl.getUniformLocation(prog, n), t0 = performance.now(), mouse = [0, 0, 0, 0];
    let raf = 0, n = 0, last = 0;
    const draw = (time, w, h) => {
      gl.viewport(0, 0, w, h); gl.uniform3f(at("iResolution"), w, h, 1); gl.uniform1f(at("iTime"), time); gl.uniform1f(at("iTimeDelta"), Math.max(0, time - last)); gl.uniform1i(at("iFrame"), n);
      gl.uniform4f(at("iMouse"), ...mouse.map((v) => v * w / SIZE));
      for (const s of specs) { const v = Number(o.params[s.name] ?? s.default); s.kind === "int" ? gl.uniform1i(at(s.name), v) : gl.uniform1f(at(s.name), v); }
      gl.drawArrays(gl.TRIANGLES, 0, 3); last = time; };
    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const loop = () => { draw((performance.now() - t0) / 1000, SIZE, SIZE); n++; if (!still) raf = requestAnimationFrame(loop); };
    canvas.onpointermove = (e) => { if (!e.buttons) return; const r = canvas.getBoundingClientRect(); mouse[0] = (e.clientX - r.left) / r.width * SIZE; mouse[1] = (1 - (e.clientY - r.top) / r.height) * SIZE; mouse[2] = 1; };
    /** Bild zur Zeit time als Bildpunkte, oberste Zeile zuerst */
    const pixels = (time, w, h) => {
      const t = gl.createTexture(), f = gl.createFramebuffer(), out = new Uint8Array(w * h * 4);
      gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
      gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
      draw(time, w, h); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, out); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteTexture(t); gl.deleteFramebuffer(f);
      const top = new Uint8ClampedArray(out.length); for (let y = 0; y < h; y++) top.set(out.subarray((h - 1 - y) * w * 4, (h - y) * w * 4), y * w * 4);
      return new ImageData(top, w, h); };
    const small = (img, k = 16) => { const out = []; for (let y = 0; y < k; y++) for (let x = 0; x < k; x++) { const i = (Math.floor((y + .5) * img.height / k) * img.width + Math.floor((x + .5) * img.width / k)) * 4; out.push(img.data[i], img.data[i + 1], img.data[i + 2]); } return out; };
    const report = () => o.onReport({ a: small(pixels(0, 320, 320)), b: small(pixels(1.3, 320, 320)), n: 16 });
    box.replaceChildren(canvas); report(); loop();
    return { set: (name, value) => { o.params[name] = value; if (still) draw(0, SIZE, SIZE); return true; }, paths: async () => null,
      grid: async () => gridOf(pixels((performance.now() - t0) / 1000, 240, 240)), stop: () => { cancelAnimationFrame(raf); gl.getExtension("WEBGL_lose_context")?.loseContext(); canvas.remove(); } };
  }

  // ================================================================== Bild → Helligkeiten, für die Näherung am Plotter
  async function picture(url, w = 240) {
    const img = new Image(); img.src = url; await img.decode();
    const c = document.createElement("canvas"); c.width = w; c.height = Math.max(1, Math.round(w * (img.naturalHeight || 1) / (img.naturalWidth || 1)));
    const g = c.getContext("2d"); g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height); g.drawImage(img, 0, 0, c.width, c.height);
    return g.getImageData(0, 0, c.width, c.height);
  }
  function gridOf(img, cols = 120) {
    const n = Math.min(cols, img.width), m = Math.max(2, Math.round(n * img.height / img.width)), rows = [];
    for (let j = 0; j < m; j++) { let row = "";
      for (let i = 0; i < n; i++) { let sum = 0, k = 0;
        for (let y = Math.floor(j * img.height / m); y < Math.max((j + 1) * img.height / m, 1) && y < img.height; y++) for (let x = Math.floor(i * img.width / n); x < (i + 1) * img.width / n && x < img.width; x++) {
          const p = (y * img.width + x) * 4; sum += 0.299 * img.data[p] + 0.587 * img.data[p + 1] + 0.114 * img.data[p + 2]; k++; }
        row += Math.round((1 - sum / k / 255) * 35).toString(36); }
      rows.push(row); }
    return { w: img.width, h: img.height, rows };
  }

  async function start(box, o, alive = () => true) {
    try { return o.lang === "glsl" ? shader(box, o) : await sketch(box, o, alive); }
    catch (e) { if (alive()) o.onError({ message: e.message, line: e.line ?? null }); return null; }
  }
  return { start, gridOf: async (url) => gridOf(await picture(url)) };
})();
