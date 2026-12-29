/* plotart – 3D-Ansicht für OpenSCAD, läuft im abgeschotteten iframe (WebGL2, ohne Fremdcode).
   Nachrichten vom Studio: { type: "model", index, total, off } oder { type: "drawing", index, total, svg },
   { type: "set", name, value } für die Ansicht. Ziehen dreht, das Mausrad ändert die Größe. */
(() => {
  const V = PLOTART.view, models = [];
  let canvas = null, gl = null, ctx = null, prog = null, uni = null, current = 0, dirty = true, playing = false, fps = 30, last = 0, total = 1;

  // die beiden Farben, die OpenSCAD selbst vergibt, wenn im Modell kein color() steht
  const PLAIN = new Set(["249,215,44", "157,203,81"]);
  function parseOff(text) {
    const lines = text.split("\n").map(l => l.split("#")[0].trim()).filter(Boolean);
    let head = lines.shift().replace(/^OFF\s*/i, "") || lines.shift();
    const [nv, nf] = head.split(/\s+/).map(Number), P = [], F = [];
    for (let i = 0; i < nv; i++) P.push(lines[i].split(/\s+/).slice(0, 3).map(Number));
    for (let i = nv; i < nv + nf; i++) {
      const w = lines[i].split(/\s+/).map(Number), n = w[0];
      F.push([w.slice(1, 1 + n), w.length >= n + 4 && !PLAIN.has(w.slice(1 + n, 4 + n).join()) ? w.slice(1 + n, 4 + n).map(c => c / 255) : null]);
    }
    return { P, F };
  }
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const unit = (a) => { const l = Math.hypot(...a) || 1; return a.map(c => c / l); };

  /** OFF → Dreiecke mit Normalen, dazu die Kanten, an denen die Fläche abknickt oder die Farbe wechselt. */
  function build(text) {
    const { P, F } = parseOff(text), tri = [], col = [], edges = new Map(), ids = new Map();
    const id = P.map(p => { const k = p.map(c => c.toFixed(4)).join(); if (!ids.has(k)) ids.set(k, ids.size); return ids.get(k); });
    const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
    for (const p of P) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], p[k]); hi[k] = Math.max(hi[k], p[k]); }
    for (const [f, c] of F) {
      let n = [0, 0, 0];
      for (let j = 1; j < f.length - 1; j++) { const m = cross(sub(P[f[j]], P[f[0]]), sub(P[f[j + 1]], P[f[0]])); n = n.map((v, k) => v + m[k]); }
      n = unit(n);
      for (let j = 1; j < f.length - 1; j++) for (const v of [f[0], f[j], f[j + 1]]) { tri.push(...P[v], ...n); col.push(...(c ? [...c, 1] : [0, 0, 0, 0])); }
      for (let j = 0; j < f.length; j++) {
        const a = f[j], b = f[(j + 1) % f.length], k = id[a] < id[b] ? id[a] + "," + id[b] : id[b] + "," + id[a];
        if (id[a] === id[b]) continue;
        const e = edges.get(k);
        if (!e) edges.set(k, { a: P[a], b: P[b], n, c: String(c), sharp: true });
        else { const d = e.n[0] * n[0] + e.n[1] * n[1] + e.n[2] * n[2]; e.sharp = d < 0.88 || e.c !== String(c); }
      }
    }
    const line = [];
    for (const e of edges.values()) if (e.sharp) for (const [end, side] of [[0, -1], [1, -1], [1, 1], [0, -1], [1, 1], [0, 1]]) line.push(...e.a, ...e.b, end, side);
    return { kind: "3d", lo, hi, tri: new Float32Array(tri), col: new Float32Array(col), line: new Float32Array(line), faces: F.length, points: P.length };
  }

  const VS = `#version 300 es
precision highp float; layout(location=0) in vec3 p; layout(location=1) in vec3 n; layout(location=2) in vec4 c;
layout(location=3) in vec3 a; layout(location=4) in vec3 b; layout(location=5) in vec2 e;
uniform mat3 R; uniform vec3 mid; uniform float zoom, persp, lineWidth; uniform vec2 size; uniform int mode; out vec3 N; out vec4 C;
vec4 project(vec3 q) { vec3 v = R * (q - mid) * zoom; float w = 1.0 - v.z * persp * 0.32; float m = min(size.x, size.y);
  return vec4(v.x * m / size.x, v.y * m / size.y, -v.z * 0.3 * w, w); }
void main() {
  if (mode == 0) { gl_Position = project(p); N = R * n; C = c; return; }
  vec4 A = project(a), B = project(b), Q = e.x < 0.5 ? A : B;
  vec2 d = (B.xy / B.w - A.xy / A.w) * size; d = length(d) > 0.0 ? normalize(d) : vec2(1.0, 0.0);
  Q.xy += (vec2(-d.y, d.x) * e.y + d * (e.x * 2.0 - 1.0)) * lineWidth / size * Q.w; Q.z -= 0.0012 * Q.w; gl_Position = Q; N = vec3(0.0); C = vec4(0.0); }`;
  const FS = `#version 300 es
precision highp float; precision highp int; in vec3 N; in vec4 C; uniform vec3 base, edge, back; uniform int mode; uniform float flatFill; out vec4 o;
void main() {
  if (mode == 1) { o = vec4(edge, 1.0); return; }
  if (flatFill > 0.5) { o = vec4(back, 1.0); return; }
  vec3 n = normalize(N); vec3 col = C.a > 0.5 ? C.rgb : base;
  if (!gl_FrontFacing) { n = -n; col = mix(col, vec3(0.75, 0.25, 0.3), 0.55); }
  float l = 0.42 + 0.5 * max(dot(n, normalize(vec3(-0.45, 0.75, 0.6))), 0.0) + 0.16 * max(dot(n, normalize(vec3(0.8, 0.1, 0.5))), 0.0) + 0.06 * n.y;
  o = vec4(min(col * l * 1.08, 1.0), 1.0); }`;

  function fresh(kind) {
    if (canvas && (kind === "3d") === !!gl) return;
    if (canvas) canvas.remove();
    canvas = document.createElement("canvas"); document.body.appendChild(canvas); gl = ctx = null;
    if (kind !== "3d") { ctx = canvas.getContext("2d"); return; }
    gl = canvas.getContext("webgl2", { antialias: true, preserveDrawingBuffer: true });
    if (!gl) throw new Error("Die 3D-Ansicht braucht WebGL 2, das dieser Browser nicht anbietet.");
    prog = gl.createProgram();
    for (const [type, src] of [[gl.VERTEX_SHADER, VS], [gl.FRAGMENT_SHADER, FS]]) {
      const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      gl.attachShader(prog, s);
    }
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
    gl.useProgram(prog);
    uni = new Proxy({}, { get: (_, n) => gl.getUniformLocation(prog, n) });
    for (const m of models) if (m) m.vao = null;
  }
  function upload(m) {
    const make = (parts) => {
      const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
      for (const [data, stride, attrs] of parts) {
        gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
        for (const [loc, n, off] of attrs) { gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, n, gl.FLOAT, false, stride * 4, off * 4); }
      }
      return vao;
    };
    m.vao = make([[m.tri, 6, [[0, 3, 0], [1, 3, 3]]], [m.col, 4, [[2, 4, 0]]]]);
    m.edges = make([[m.line, 8, [[3, 3, 0], [4, 3, 3], [5, 2, 6]]]]);
  }
  const rgb = (hex) => [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255);
  /** Dieselbe Mitte und Größe für alle Bilder einer Animation, sonst springt das Modell. */
  function bounds() {
    const have = models.filter(Boolean), lo = [0, 1, 2].map(k => Math.min(...have.map(m => m.lo[k]))), hi = [0, 1, 2].map(k => Math.max(...have.map(m => m.hi[k])));
    return { mid: lo.map((v, k) => (v + hi[k]) / 2), size: Math.hypot(...sub(hi, lo)) || 1, lo, hi };
  }
  function draw() {
    const m = models[current];
    if (!m) return;
    fresh(m.kind);
    const S = Math.max(64, Math.min(8192, V["Bildgröße"]));
    if (canvas.width !== S) canvas.width = canvas.height = S;
    const box = bounds(), dark = rgb(V["Hintergrund"]).reduce((a, b) => a + b) < 1.2, ink = dark ? "#f0f0f0" : "#1f2226";
    if (ctx) {
      const w = box.hi[0] - box.lo[0], h = box.hi[1] - box.lo[1], s = S * 0.8 * V["Größe"] / (Math.max(w, h) || 1);
      ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = V["Hintergrund"]; ctx.fillRect(0, 0, S, S);
      ctx.translate(S / 2, S / 2); ctx.rotate(V["Drehung"] * Math.PI / 180); ctx.scale(s, s); ctx.translate(-box.mid[0], -box.mid[1]);
      ctx.lineWidth = S * 0.0022 / s; ctx.lineJoin = "round"; ctx.strokeStyle = ink; ctx.fillStyle = V["Farbe"];
      if (V["Darstellung"] !== "Kanten") ctx.fill(m.path, "evenodd");
      if (V["Darstellung"] !== "Flächen") ctx.stroke(m.path);
      return;
    }
    if (!m.vao) upload(m);
    const a = V["Drehung"] * Math.PI / 180, t = V["Neigung"] * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a), ct = Math.cos(t), st = Math.sin(t);
    // Modell: z zeigt nach oben; Bild: x rechts, y oben, z zum Betrachter
    const R = [ca, sa * st, sa * -ct, -sa, ca * st, -ca * ct, 0, ct, st];
    gl.viewport(0, 0, S, S); gl.clearColor(...rgb(V["Hintergrund"]), 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST);
    gl.uniformMatrix3fv(uni.R, false, R); gl.uniform3fv(uni.mid, box.mid); gl.uniform1f(uni.zoom, 1.62 * V["Größe"] / box.size);
    gl.uniform1f(uni.persp, V["Perspektive"] ? 1 : 0); gl.uniform2f(uni.size, S, S); gl.uniform1f(uni.lineWidth, Math.max(1, S * 0.0022));
    gl.uniform3fv(uni.base, rgb(V["Farbe"])); gl.uniform3fv(uni.back, rgb(V["Hintergrund"])); gl.uniform3fv(uni.edge, rgb(ink));
    gl.uniform1f(uni.flatFill, V["Darstellung"] === "Kanten" ? 1 : 0);
    gl.uniform1i(uni.mode, 0); gl.bindVertexArray(m.vao); gl.drawArrays(gl.TRIANGLES, 0, m.tri.length / 6);
    if (V["Darstellung"] !== "Flächen") { gl.uniform1i(uni.mode, 1); gl.bindVertexArray(m.edges); gl.drawArrays(gl.TRIANGLES, 0, m.line.length / 8); }
  }
  function loop(now) {
    requestAnimationFrame(loop);
    if (playing && now - last > 1000 / fps - 2) { last = now; const n = models.length; for (let k = 1; k <= n; k++) if (models[(current + k) % n]) { current = (current + k) % n; break; } dirty = true; }
    if (!dirty) return;
    dirty = false;
    try { draw(); } catch (e) { __post({ type: "error", message: e.message }); return; }
    if (canvas) __post({ type: "frame", frame: current + 1, w: canvas.width, h: canvas.height, looping: playing });
  }
  requestAnimationFrame(loop);

  addEventListener("message", (e) => {
    const m = e.data || {};
    if (m.type === "set") { V[m.name] = m.value; dirty = true; }
    if (m.type === "model" || m.type === "drawing") {
      try {
        if (m.index === 0) models.length = 0;
        total = m.total;
        if (m.type === "model") models[m.index] = build(m.off);
        else {
          const doc = new DOMParser().parseFromString(m.svg, "image/svg+xml"), box = doc.documentElement.getAttribute("viewBox").split(/\s+/).map(Number);
          models[m.index] = { kind: "2d", path: new Path2D([...doc.querySelectorAll("path")].map(p => p.getAttribute("d")).join(" ")), lo: [box[0], box[1], 0], hi: [box[0] + box[2], box[1] + box[3], 0] };
        }
        const M = models[m.index]; current = Math.min(current, models.length - 1); playing = total > 1 && models.length > 1; dirty = true;
        __post({ type: "built", index: m.index, kind: M.kind, faces: M.faces || 0, size: sub(M.hi, M.lo) });
      } catch (err) { __post({ type: "error", message: "Das Modell ist nicht lesbar: " + err.message }); }
    }
  });
  // ---- drehen und vergrößern mit der Maus oder dem Finger; die Regler im Studio ziehen nach
  let grab = null, told = null;
  const tell = () => { clearTimeout(told); told = setTimeout(() => __post({ type: "view", values: { "Drehung": V["Drehung"], "Neigung": V["Neigung"], "Größe": V["Größe"] } }), 150); };
  addEventListener("pointerdown", (e) => { grab = [e.clientX, e.clientY]; document.body.style.cursor = "grabbing"; });
  addEventListener("pointermove", (e) => {
    if (!grab) return;
    const s = 200 / Math.max(200, innerWidth);
    V["Drehung"] = Math.round(((V["Drehung"] + (gl ? 1 : -1) * (e.clientX - grab[0]) * s * 1.4 + 540) % 360 + 360) % 360 - 180);
    V["Neigung"] = Math.round(Math.max(-90, Math.min(90, V["Neigung"] + (e.clientY - grab[1]) * s * 1.4)));
    if (Math.hypot(e.clientX - grab[0], e.clientY - grab[1]) * s * 1.4 >= 0.5) grab = [e.clientX, e.clientY];
    dirty = true; tell();
  });
  for (const t of ["pointerup", "pointercancel", "pointerleave"]) addEventListener(t, () => { grab = null; document.body.style.cursor = "grab"; });
  addEventListener("wheel", (e) => { V["Größe"] = +Math.max(0.2, Math.min(5, V["Größe"] * Math.exp(-e.deltaY * 0.001))).toFixed(2); dirty = true; tell(); }, { passive: true });
  document.body.style.cursor = "grab"; document.body.style.touchAction = "none";
  window.__shot = () => { draw(); return canvas.toDataURL("image/png"); };
  __post({ type: "ready" });
})();
