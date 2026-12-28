"""GPU compute in sketches (WebGPU): millions of particles and lit fractal point clouds.

    teilchen = create_gpu_particles(1_000_000, start="ring")
    teilchen.curl(0.4, scale=180)                 # forces, computed on the graphics card
    def draw():
        teilchen.step()
        draw_gpu_particles(teilchen, palette("ozean"), background="#05070d", trail=0.9)

    draw_fractal_cloud(create_fractal_form("schwamm"), create_fractal_form("zufall"), morph=0.5)

One set of WGSL kernels, two ways to run them:
  - on the desktop through wgpu-py (pip install wgpu – Vulkan, DirectX 12 or Metal),
  - in the browser through navigator.gpu inside Pyodide's worker.
Without WebGPU the same maths runs in numpy with fewer particles (CPU_LIMIT), so every
sketch still works. PLOTART_GPU=cpu forces that path.

The browser only offers *asynchronous* buffer reads, but a sketch is synchronous. So the
finished picture is drawn on an OffscreenCanvas, which can be read synchronously; only
the adapter request is awaited, before the sketch starts (prepare(), see build_web.py).

The idea for the fractal cloud (chaos game on the GPU, light from a voxel grid, morphing
between forms) comes from "Point Cloud Fractals" by Acerola and its WebGPU version by
ipechman (github.com/ipechman/Particles-WebGPU). That repository has no licence, so
nothing was copied: kernels, lighting and fitting here are written from scratch.
"""
from __future__ import annotations

import math
import os
import re
import struct
import sys

CPU_LIMIT = 150_000            # particles without a graphics card
MAX_COUNT = 8_000_000          # 16 bytes each = 128 MB, the guaranteed WebGPU buffer size
MAX_PIXELS = 8_000_000         # same limit for the picture (4 × u32 per pixel)
GROUP = 256                    # 256 × 65535 invocations per dispatch: enough for both
GRID = 64                      # voxels per axis for the light of the fractal cloud
EXTENT = 1.15                  # the voxel grid spans −EXTENT … EXTENT (the form has radius 1)
STEPS = 32                     # chaos-game steps per point
CAMERA = 4.0                   # distance of the camera from the centre of the form
BOUNDS = {"rand": 0.0, "abprallen": 1.0, "offen": 2.0}


class GPUError(Exception):
    pass


def _numpy():
    try:
        import numpy as np
    except ImportError:
        raise GPUError("GPU-Partikel brauchen numpy: pip install numpy") from None
    return np


# ------------------------------------------------------------------------ WGSL
def _params_struct(names: str) -> str:
    return "struct Params { " + ", ".join(f"{n}: f32" for n in names.split()) + " }\n"


HASH = """
fn pcg(v: u32) -> u32 {
  let s = v * 747796405u + 2891336453u;
  let w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u;
  return (w >> 22u) ^ w;
}
fn unit(v: u32) -> f32 { return f32(v >> 8u) / 16777216.0; }
"""

SIM_PARAMS = "n w h time dt drag forces seed bounds life step pad"
SIM = _params_struct(SIM_PARAMS) + HASH + """
@group(0) @binding(0) var<storage, read> P: Params;
@group(0) @binding(1) var<storage, read> F: array<vec4f>;
@group(0) @binding(2) var<storage, read_write> S: array<vec4f>;
@group(0) @binding(3) var<storage, read> H: array<vec2f>;

fn corner(x: i32, y: i32, z: i32, seed: u32) -> f32 {
  return unit(pcg(bitcast<u32>(x) + pcg(bitcast<u32>(y) + pcg(bitcast<u32>(z) + seed))));
}
fn noise_gradient(p: vec3f, seed: u32) -> vec2f {      // d/dx and d/dy of value noise
  let c = floor(p);
  let f = p - c;
  let i = vec3i(c);
  let s = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  let d = 30.0 * f * f * (f * (f - 2.0) + 1.0);
  let c00 = mix(corner(i.x, i.y, i.z, seed), corner(i.x, i.y, i.z + 1, seed), s.z);
  let c10 = mix(corner(i.x + 1, i.y, i.z, seed), corner(i.x + 1, i.y, i.z + 1, seed), s.z);
  let c01 = mix(corner(i.x, i.y + 1, i.z, seed), corner(i.x, i.y + 1, i.z + 1, seed), s.z);
  let c11 = mix(corner(i.x + 1, i.y + 1, i.z, seed), corner(i.x + 1, i.y + 1, i.z + 1, seed), s.z);
  return vec2f(d.x * mix(c10 - c00, c11 - c01, s.y), d.y * mix(c01 - c00, c11 - c10, s.x));
}
@compute @workgroup_size(256)
fn main(@builtin(global_invocation_id) g: vec3u) {
  let id = g.x;
  if (id >= u32(P.n)) { return; }
  var pos = S[id].xy;
  var vel = S[id].zw;
  if (P.life > 0.0 && unit(pcg(id + pcg(u32(P.step) + u32(P.seed)))) < 1.0 / P.life) {
    S[id] = vec4f(H[id], 0.0, 0.0);
    return;
  }
  var a = force(pos, vel, P.time, id);
  for (var k = 0u; k < u32(P.forces); k++) {
    let q = F[2u * k];
    let r = F[2u * k + 1u];
    if (q.x == 1.0) {                                  // curl noise: strength, scale, speed
      let z = P.time * r.x * 0.01;
      let s = u32(P.seed) + k * 7919u;
      let e = noise_gradient(vec3f(pos / q.z, z), s) + 0.5 * noise_gradient(vec3f(pos * 2.0 / q.z, z + 31.0), s);
      a += q.y * vec2f(e.y, -e.x);
    } else if (q.x == 2.0 || q.x == 3.0) {             // attraction / swirl: x, y, strength, radius
      let d = q.yz - pos;
      let m = d * 2.0 * q.w * r.x / (dot(d, d) + r.x * r.x);
      a += select(vec2f(m.y, -m.x), m, q.x == 2.0);
    } else if (q.x == 4.0) {
      a += q.yz;
    } else {                                           // back to the starting point
      a += (H[id] - pos) * q.y;
    }
  }
  vel = (vel + a * P.dt) * P.drag;
  pos += vel * P.dt;
  let size = vec2f(P.w, P.h);
  if (P.bounds == 0.0) {
    pos -= floor(pos / size) * size;
  } else if (P.bounds == 1.0) {
    if (pos.x < 0.0 || pos.x > size.x) { vel.x = -vel.x; }
    if (pos.y < 0.0 || pos.y > size.y) { vel.y = -vel.y; }
    pos = clamp(pos, vec2f(0.0), size);
  }
  S[id] = vec4f(pos, vel);
}
"""
NO_FORCE = "fn force(pos: vec2f, vel: vec2f, time: f32, id: u32) -> vec2f { return vec2f(0.0); }\n"

SPLAT_PARAMS = "n w h scale speed own pad1 pad2"
SPLAT = _params_struct(SPLAT_PARAMS) + """
@group(0) @binding(0) var<storage, read> P: Params;
@group(0) @binding(1) var<storage, read> S: array<vec4f>;
@group(0) @binding(2) var<storage, read> C: array<u32>;
@group(0) @binding(3) var<storage, read> L: array<u32>;
@group(0) @binding(4) var<storage, read_write> A: array<atomic<u32>>;
fn put(x: i32, y: i32, weight: f32, c: u32) {
  let w = u32(weight * 64.0 + 0.5);
  if (w == 0u || x < 0 || y < 0 || x >= i32(P.w) || y >= i32(P.h)) { return; }
  let i = 4u * (u32(y) * u32(P.w) + u32(x));
  if (atomicLoad(&A[i + 3u]) > 8000000u) { return; }   // saturated long ago; keeps the sums below 2^32
  atomicAdd(&A[i], w * (c & 255u));
  atomicAdd(&A[i + 1u], w * ((c >> 8u) & 255u));
  atomicAdd(&A[i + 2u], w * ((c >> 16u) & 255u));
  atomicAdd(&A[i + 3u], w);
}
@compute @workgroup_size(256)
fn main(@builtin(global_invocation_id) g: vec3u) {
  if (g.x >= u32(P.n)) { return; }
  let s = S[g.x];
  let p = s.xy * P.scale - 0.5;
  if (!(abs(p.x) < 1e6 && abs(p.y) < 1e6)) { return; }
  var c = C[g.x];
  if (P.own == 0.0) { c = L[u32(clamp(length(s.zw) / P.speed, 0.0, 1.0) * 255.0)]; }
  let b = floor(p);
  let f = p - b;
  let x = i32(b.x);
  let y = i32(b.y);
  put(x, y, (1.0 - f.x) * (1.0 - f.y), c);
  put(x + 1, y, f.x * (1.0 - f.y), c);
  put(x, y + 1, (1.0 - f.x) * f.y, c);
  put(x + 1, y + 1, f.x * f.y, c);
}
"""

FADE = _params_struct("n keep") + """
@group(0) @binding(0) var<storage, read> P: Params;
@group(0) @binding(1) var<storage, read_write> A: array<u32>;
@compute @workgroup_size(256)
fn main(@builtin(global_invocation_id) g: vec3u) {
  let i = 4u * g.x;
  if (g.x >= u32(P.n)) { return; }
  for (var k = 0u; k < 4u; k++) { A[i + k] = u32(f32(A[i + k]) * P.keep); }
}
"""

# one resolve pass for both pictures: sums → colour and coverage (premultiplied alpha)
RESOLVE_PARAMS = "n density glow bg_r bg_g bg_b bg_a pad"
RESOLVE = _params_struct(RESOLVE_PARAMS) + """
@group(0) @binding(0) var<storage, read> P: Params;
@group(0) @binding(1) var<storage, read> A: array<u32>;
@group(0) @binding(2) var<storage, read_write> O: array<u32>;
@compute @workgroup_size(256)
fn main(@builtin(global_invocation_id) g: vec3u) {
  if (g.x >= u32(P.n)) { return; }
  let i = 4u * g.x;
  let count = f32(A[i + 3u]);
  var rgb = vec3f(f32(A[i]), f32(A[i + 1u]), f32(A[i + 2u])) / (255.0 * max(count, 1.0));
  let d = count * P.density;
  let alpha = 1.0 - exp(-d);
  rgb += (1.0 - rgb) * (1.0 - exp(-d * P.glow));
  let under = P.bg_a * (1.0 - alpha);
  O[g.x] = pack4x8unorm(vec4f(rgb * alpha + vec3f(P.bg_r, P.bg_g, P.bg_b) * under, alpha + under));
}
"""

GEN_PARAMS = "n maps seed cx cy cz fit pad"
GEN = _params_struct(GEN_PARAMS) + HASH + f"const STEPS = {STEPS}u;\n" + """
@group(0) @binding(0) var<storage, read> P: Params;
@group(0) @binding(1) var<storage, read> M: array<vec4f>;
@group(0) @binding(2) var<storage, read_write> X: array<vec4f>;
@compute @workgroup_size(256)
fn main(@builtin(global_invocation_id) g: vec3u) {
  if (g.x >= u32(P.n)) { return; }
  let maps = u32(P.maps);
  var r = pcg(g.x + pcg(u32(P.seed)));
  var p = vec4f(0.0, 0.0, 0.0, 1.0);
  var c = 0.5;
  for (var k = 0u; k < STEPS; k++) {                   // chaos game: random maps, one after the other
    r = pcg(r);
    let m = min(u32(unit(r) * P.maps), maps - 1u);
    p = vec4f(dot(M[3u * m], p), dot(M[3u * m + 1u], p), dot(M[3u * m + 2u], p), 1.0);
    c = 0.5 * (c + f32(m) / max(P.maps - 1.0, 1.0));
  }
  X[g.x] = vec4f((p.xyz - vec3f(P.cx, P.cy, P.cz)) * P.fit, c);
}
"""

VOXEL = f"const GRID = {GRID}; const EXTENT = {EXTENT};\n" + """
fn cell(p: vec3f) -> vec3f { return (p / EXTENT * 0.5 + 0.5) * f32(GRID) - 0.5; }
fn inside(c: vec3i) -> bool { return all(c >= vec3i(0)) && all(c < vec3i(GRID)); }
fn at(c: vec3i) -> u32 { return u32(c.x + GRID * (c.y + GRID * c.z)); }
"""
VOXELIZE = _params_struct("n pad") + VOXEL + """
@group(0) @binding(0) var<storage, read> P: Params;
@group(0) @binding(1) var<storage, read> X: array<vec4f>;
@group(0) @binding(2) var<storage, read_write> V: array<atomic<u32>>;
@compute @workgroup_size(256)
fn main(@builtin(global_invocation_id) g: vec3u) {
  if (g.x >= u32(P.n)) { return; }
  let c = vec3i(floor(cell(X[g.x].xyz) + 0.5));
  if (inside(c)) { atomicAdd(&V[at(c)], 1u); }
}
"""

LIGHT_PARAMS = "full ao shadow ambient lx ly lz pad"
LIGHT = _params_struct(LIGHT_PARAMS) + VOXEL + """
@group(0) @binding(0) var<storage, read> P: Params;
@group(0) @binding(1) var<storage, read> V: array<u32>;
@group(0) @binding(2) var<storage, read_write> B: array<f32>;
fn solid(c: vec3i) -> f32 {
  if (!inside(c)) { return 0.0; }
  return 1.0 - exp(-f32(V[at(c)]) / P.full);
}
@compute @workgroup_size(256)
fn main(@builtin(global_invocation_id) g: vec3u) {
  let i = i32(g.x);
  if (i >= GRID * GRID * GRID) { return; }
  let c = vec3i(i % GRID, (i / GRID) % GRID, i / (GRID * GRID));
  var near = 0.0;                                      // ambient occlusion: matter around the voxel
  for (var z = -1; z <= 1; z++) { for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) {
    let d = vec3i(x, y, z);
    if (all(d == vec3i(0))) { continue; }
    near += solid(c + d) + solid(c + 2 * d) + solid(c + 5 * d);
  } } }
  var block = 0.0;                                     // shadow: matter on the way to the light
  for (var s = 2; s < 26; s++) {
    block += solid(c + vec3i(floor(vec3f(P.lx, P.ly, P.lz) * f32(s) + 0.5)));
  }
  let ao = exp(-P.ao * 3.5 * max(near / 78.0 - 0.3, 0.0));      // a flat wall alone fills about a third
  B[g.x] = 1.3 * ao * (P.ambient + (1.0 - P.ambient) * exp(-P.shadow * 0.22 * block));
}
"""

VIEW_PARAMS = "n w h size ax ay az bx by bz ex ey ez fog bg_r bg_g bg_b pad"
VIEW = _params_struct(VIEW_PARAMS) + f"const CAMERA = {CAMERA};\n" + """
@group(0) @binding(0) var<storage, read> P: Params;
@group(0) @binding(1) var<storage, read> X: array<vec4f>;
fn project(p: vec3f) -> vec3f {                        // pixel x, pixel y, distance (−1 = not visible)
  let far = CAMERA - dot(vec3f(P.ex, P.ey, P.ez), p);
  if (far < 0.2) { return vec3f(0.0, 0.0, -1.0); }
  let k = P.size * CAMERA / far;
  let x = floor(P.w * 0.5 + dot(vec3f(P.ax, P.ay, P.az), p) * k);
  let y = floor(P.h * 0.5 + dot(vec3f(P.bx, P.by, P.bz), p) * k);
  if (x < 0.0 || y < 0.0 || x >= P.w || y >= P.h) { return vec3f(0.0, 0.0, -1.0); }
  return vec3f(x, y, far);
}
"""
DEPTH = VIEW + """
@group(0) @binding(2) var<storage, read_write> D: array<atomic<u32>>;
@compute @workgroup_size(256)
fn main(@builtin(global_invocation_id) g: vec3u) {
  if (g.x >= u32(P.n)) { return; }
  let q = project(X[g.x].xyz);
  if (q.z < 0.0) { return; }
  // atomicMax on "nearness", so a cleared buffer (0) means "nothing here"
  atomicMax(&D[u32(q.y) * u32(P.w) + u32(q.x)], u32((8.0 - min(q.z, 7.9)) * 1048576.0));
}
"""
SHADE = VIEW + VOXEL + """
@group(0) @binding(2) var<storage, read> D: array<u32>;
@group(0) @binding(3) var<storage, read> B: array<f32>;
@group(0) @binding(4) var<storage, read> L: array<u32>;
@group(0) @binding(5) var<storage, read_write> A: array<atomic<u32>>;
fn light(p: vec3f) -> f32 {                            // trilinear
  let q = clamp(cell(p), vec3f(0.0), vec3f(f32(GRID) - 1.001));
  let c = vec3i(floor(q));
  let f = q - floor(q);
  let o = vec2i(0, 1);
  let a = mix(mix(B[at(c)], B[at(c + o.yxx)], f.x), mix(B[at(c + o.xyx)], B[at(c + o.yyx)], f.x), f.y);
  let b = mix(mix(B[at(c + o.xxy)], B[at(c + o.yxy)], f.x), mix(B[at(c + o.xyy)], B[at(c + o.yyy)], f.x), f.y);
  return mix(a, b, f.z);
}
@compute @workgroup_size(256)
fn main(@builtin(global_invocation_id) g: vec3u) {
  if (g.x >= u32(P.n)) { return; }
  let v = X[g.x];
  let q = project(v.xyz);
  if (q.z < 0.0) { return; }
  let i = u32(q.y) * u32(P.w) + u32(q.x);
  if (u32((8.0 - min(q.z, 7.9)) * 1048576.0) + 20000u < D[i]) { return; }     // hidden behind a nearer point
  let base = unpack4x8unorm(L[u32(clamp(v.w, 0.0, 1.0) * 255.0)]).rgb;
  let away = clamp((q.z - CAMERA + 1.0) * 0.5, 0.0, 1.0) * P.fog;
  let rgb = vec3u(clamp(mix(base * light(v.xyz), vec3f(P.bg_r, P.bg_g, P.bg_b), away), vec3f(0.0), vec3f(1.0)) * 255.0 + 0.5);
  if (atomicLoad(&A[4u * i + 3u]) > 8000000u) { return; }
  atomicAdd(&A[4u * i], rgb.x);
  atomicAdd(&A[4u * i + 1u], rgb.y);
  atomicAdd(&A[4u * i + 2u], rgb.z);
  atomicAdd(&A[4u * i + 3u], 1u);
}
"""


def _wgsl_error(log) -> GPUError:
    """Compiler message with line number: naga 'wgsl:3:5' and Tint ':3:5 error: …'."""
    text = str(log)
    m = re.search(r"wgsl:(\d+):\d+", text) or re.search(r"(?m)^\s*:?(\d+):\d+\s+error", text)
    msg = re.search(r"(?m)(?:error|Shader '[^']*' parsing error|Parsing error)\s*:\s*(.+)$", text)
    what = (msg.group(1) if msg else text.strip().splitlines()[0] if text.strip() else "unbekannter Fehler").strip()
    return GPUError("WGSL-Fehler" + (f" in Zeile {m.group(1)}" if m else "") + f": {what[:400]}")


# ------------------------------------------------------------------------ backends
class _Native:
    """WebGPU on the desktop (wgpu-py)."""
    name = "WebGPU"

    def __init__(self):
        import wgpu
        self.wgpu = wgpu
        adapter = wgpu.gpu.request_adapter_sync(power_preference="high-performance")
        if adapter is None:
            raise GPUError("keine passende Grafikkarte gefunden")
        self.device = adapter.request_device_sync()
        self.adapter = str(adapter.info.get("device") or adapter.info.get("description") or "?")
        self.pipelines: dict = {}
        self.shared: dict = {}

    def buffer(self, size, data=None):
        u = self.wgpu.BufferUsage
        b = self.device.create_buffer(size=max(16, (int(size) + 3) // 4 * 4),
                                      usage=u.STORAGE | u.COPY_DST | u.COPY_SRC)
        if data is not None:
            self.write(b, data)
        return b

    def write(self, buf, data):
        self.device.queue.write_buffer(buf, 0, data)

    def clear(self, buf):
        enc = self.device.create_command_encoder()
        enc.clear_buffer(buf)
        self.device.queue.submit([enc.finish()])

    def run(self, code, bufs, n):
        pipe = self.pipelines.get(code)
        if pipe is None:
            try:
                module = self.device.create_shader_module(code=code)
                pipe = self.device.create_compute_pipeline(layout="auto",
                                                           compute={"module": module, "entry_point": "main"})
            except Exception as exc:
                raise _wgsl_error(exc) from None
            if len(self.pipelines) > 48:
                self.pipelines.pop(next(iter(self.pipelines)))
            self.pipelines[code] = pipe
        group = self.device.create_bind_group(layout=pipe.get_bind_group_layout(0), entries=[
            {"binding": i, "resource": {"buffer": b, "offset": 0, "size": b.size}} for i, b in enumerate(bufs)])
        enc = self.device.create_command_encoder()
        cp = enc.begin_compute_pass()
        cp.set_pipeline(pipe)
        cp.set_bind_group(0, group)
        cp.dispatch_workgroups(-(-int(n) // GROUP))
        cp.end()
        self.device.queue.submit([enc.finish()])

    def read_image(self, buf, w, h) -> bytes:
        """Packed premultiplied pixels → straight RGBA bytes."""
        np = _numpy()
        px = np.frombuffer(self.device.queue.read_buffer(buf, 0, w * h * 4), np.uint8).reshape(-1, 4)
        return _straight(np, px)


# The browser side. Pipelines report compile errors only asynchronously: check() is awaited after each command.
BROWSER_JS = r"""
(async () => {
  if (typeof navigator === "undefined" || !navigator.gpu) return null;
  const adapter = await navigator.gpu.requestAdapter({ powerPreference: "high-performance" });
  if (!adapter) return null;
  const device = await adapter.requestDevice();
  const canvas = new OffscreenCanvas(16, 16), ctx = canvas.getContext("webgpu");
  const flat = new OffscreenCanvas(16, 16), c2d = flat.getContext("2d", { willReadFrequently: true });
  if (!ctx || !c2d) return null;
  ctx.configure({ device, format: "rgba8unorm", alphaMode: "premultiplied" });
  const pipes = new Map();
  let infos = [], failed = "";
  const me = { lost: false, name: (adapter.info && (adapter.info.description || adapter.info.device || adapter.info.vendor)) || "Browser" };
  device.lost.then(() => { me.lost = true; });
  device.addEventListener("uncapturederror", (e) => { failed = failed || e.error.message; });
  const blit = device.createShaderModule({ code: `
    @group(0) @binding(0) var<storage, read> O: array<u32>;
    @group(0) @binding(1) var<uniform> W: vec4u;
    @vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f {
      return vec4f(f32(i & 1u) * 4.0 - 1.0, f32(i >> 1u) * 4.0 - 1.0, 0.0, 1.0); }
    @fragment fn fs(@builtin(position) p: vec4f) -> @location(0) vec4f {
      return unpack4x8unorm(O[u32(p.y) * W.x + u32(p.x)]); }` });
  const blitPipe = device.createRenderPipeline({ layout: "auto", vertex: { module: blit, entryPoint: "vs" },
    fragment: { module: blit, entryPoint: "fs", targets: [{ format: "rgba8unorm" }] } });
  const size = device.createBuffer({ size: 16, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
  me.buffer = (n) => device.createBuffer({ size: Math.max(16, Math.ceil(n / 4) * 4),
    usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
  me.write = (b, u8) => device.queue.writeBuffer(b, 0, u8);
  me.clear = (b) => { const e = device.createCommandEncoder(); e.clearBuffer(b); device.queue.submit([e.finish()]); };
  me.run = (code, bufs, groups) => {
    let pipe = pipes.get(code);
    if (!pipe) {
      const module = device.createShaderModule({ code });
      infos.push([code, module.getCompilationInfo()]);
      pipe = device.createComputePipeline({ layout: "auto", compute: { module, entryPoint: "main" } });
      if (pipes.size > 48) pipes.delete(pipes.keys().next().value);
      pipes.set(code, pipe);
    }
    const group = device.createBindGroup({ layout: pipe.getBindGroupLayout(0),
      entries: bufs.map((buffer, binding) => ({ binding, resource: { buffer } })) });
    const e = device.createCommandEncoder(), p = e.beginComputePass();
    p.setPipeline(pipe); p.setBindGroup(0, group); p.dispatchWorkgroups(groups); p.end();
    device.queue.submit([e.finish()]);
  };
  me.read = (buffer, w, h) => {
    for (const c of [canvas, flat]) if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
    device.queue.writeBuffer(size, 0, new Uint32Array([w, h, 0, 0]));
    const e = device.createCommandEncoder();
    const p = e.beginRenderPass({ colorAttachments: [{ view: ctx.getCurrentTexture().createView(),
      loadOp: "clear", storeOp: "store", clearValue: [0, 0, 0, 0] }] });
    p.setPipeline(blitPipe);
    p.setBindGroup(0, device.createBindGroup({ layout: blitPipe.getBindGroupLayout(0),
      entries: [{ binding: 0, resource: { buffer } }, { binding: 1, resource: { buffer: size } }] }));
    p.draw(3); p.end();
    device.queue.submit([e.finish()]);
    c2d.clearRect(0, 0, w, h);
    c2d.drawImage(canvas, 0, 0);
    return c2d.getImageData(0, 0, w, h).data;
  };
  me.check = async () => {                              // "" or the first error since the last check
    const list = infos; infos = [];
    let text = "";
    for (const [code, info] of list) for (const m of (await info).messages)
      if (m.type === "error" && !text) { text = m.lineNum + ":" + m.linePos + " error: " + m.message; pipes.delete(code); }
    await device.queue.onSubmittedWorkDone();
    text = text || failed; failed = "";
    return text;
  };
  // Some browser/driver combinations cannot read a WebGPU canvas back (blank picture, dead GPU process): try it once.
  const probe = me.buffer(1024);
  me.write(probe, new Uint8Array(1024).fill(255));
  const seen = me.read(probe, 16, 16);
  if (await me.check() || seen[0] !== 255 || seen[1023] !== 255) throw new Error("Bilder lassen sich nicht zurücklesen");
  probe.destroy();
  return me;
})()
"""


class _BrowserBuffer:
    def __init__(self, js):
        self.js = js

    def __del__(self):
        try:
            self.js.destroy()              # the browser would free video memory much too late
        except Exception:
            pass


class _Browser:
    """WebGPU in Pyodide's web worker."""
    name = "WebGPU"

    def __init__(self, js):
        self.js, self.adapter, self.shared = js, str(js.name), {}

    def buffer(self, size, data=None):
        b = _BrowserBuffer(self.js.buffer(int(size)))
        if data is not None:
            self.write(b, data)
        return b

    def write(self, buf, data):
        from pyodide.ffi import to_js
        self.js.write(buf.js, to_js(memoryview(data).cast("B")))

    def clear(self, buf):
        self.js.clear(buf.js)

    def run(self, code, bufs, n):
        from pyodide.ffi import to_js
        self.js.run(code, to_js([b.js for b in bufs]), -(-int(n) // GROUP))

    def read_image(self, buf, w, h) -> bytes:
        return self.js.read(buf.js, w, h).to_bytes()


_BACKEND = None                 # None = not tried yet, False = no WebGPU
_REASON = ""


def backend():
    """The WebGPU backend of this process, or None (→ numpy)."""
    global _BACKEND, _REASON
    if os.environ.get("PLOTART_GPU", "").lower() == "cpu":
        _REASON = "PLOTART_GPU=cpu ist gesetzt"
        return None
    if _BACKEND is None and sys.platform != "emscripten":
        try:
            _BACKEND = _Native()
        except ImportError:
            _BACKEND, _REASON = False, "am Computer mit „pip install wgpu“ nachrüsten"
        except Exception as exc:               # no driver, no adapter, …
            _BACKEND, _REASON = False, f"WebGPU startet nicht: {str(exc).strip().splitlines()[0] if str(exc) else exc!r}"
    return _BACKEND or None


async def prepare() -> bool:
    """Browser only: request the graphics card before the sketch runs (the only asynchronous step)."""
    global _BACKEND, _REASON
    if isinstance(_BACKEND, _Browser) and _BACKEND.js.lost:
        _BACKEND = None                        # driver reset: start again
    if _BACKEND is None:
        from pyodide.code import run_js
        try:
            js = await run_js(BROWSER_JS)
        except Exception as exc:
            js, _REASON = None, f"WebGPU startet nicht: {exc}"
        if js:
            _BACKEND = _Browser(js)
        else:
            _BACKEND, _REASON = False, _REASON or "dieser Browser bietet kein WebGPU an"
    return bool(_BACKEND)


async def check() -> str:
    """Browser only: errors of the last command as a readable message ("" = all fine)."""
    if not isinstance(_BACKEND, _Browser):
        return ""
    try:
        text = str(await _BACKEND.js.check())
    except Exception as exc:
        if not _BACKEND.js.lost:
            raise
        text = str(exc)
    if _BACKEND.js.lost:
        return "Die Grafikkarte hat die Verbindung beendet (meist zu viele Teilchen). Mit weniger noch einmal starten."
    return str(_wgsl_error(text)) if text else ""


def info() -> str:
    b = backend()
    return f"{b.name}: {b.adapter}" if b else f"Prozessor (numpy) – {_REASON}"


def limit_count(count, what: str) -> int:
    """Check the number of points; without a graphics card use fewer and say so."""
    count = int(count)
    if count < 1:
        raise GPUError(f"{what}: count muss mindestens 1 sein.")
    if count > MAX_COUNT:
        raise GPUError(f"{what}: höchstens {MAX_COUNT // 1_000_000} Millionen Punkte (gewünscht: {count}).")
    if backend() is None and count > CPU_LIMIT:
        print(f"Hinweis: Keine Grafikkarte über WebGPU ({_REASON}). "
              f"Der Prozessor rechnet mit {CPU_LIMIT} statt {count} Punkten.")
        return CPU_LIMIT
    return count


# ------------------------------------------------------------------------ shared helpers
def _pack(names: str, **values) -> bytes:
    order = names.split()
    return struct.pack(f"{len(order)}f", *(float(values.get(n, 0.0)) for n in order))


def _straight(np, px):
    """Premultiplied → straight alpha."""
    a = px[:, 3:4].astype(np.float32)
    out = px.copy()
    if (a < 255).any():
        out[:, :3] = np.minimum(px[:, :3] * 255.0 / np.maximum(a, 1.0) + 0.5, 255).astype(np.uint8)
    return out.tobytes()


def _rgba(color):
    if color is None:
        return (0.0, 0.0, 0.0, 0.0)
    from .color import to_color
    c = to_color(color if isinstance(color, tuple) else (color,))
    return (c.r / 255, c.g / 255, c.b / 255, c.a)


def ramp(colors, default):
    """256 colours (packed 0xAABBGGRR) between the given ones."""
    np = _numpy()
    if colors is None:
        colors = default
    elif isinstance(colors, str) or hasattr(colors, "r"):
        colors = [colors]
    stops = np.array([_rgba(c)[:3] for c in colors], dtype=np.float64)
    if not len(stops):
        raise GPUError("Die Farbliste ist leer.")
    at = np.linspace(0, 1, 256)
    ch = [np.interp(at, np.linspace(0, 1, len(stops)), stops[:, k]) if len(stops) > 1
          else np.full(256, stops[0, k]) for k in range(3)]
    return _pack_rgb(np, np.stack(ch, axis=1) * 255)


def _pack_rgb(np, rgb):
    c = np.clip(np.asarray(rgb) + 0.5, 0, 255).astype(np.uint32)
    return c[:, 0] | (c[:, 1] << 8) | (c[:, 2] << 16) | np.uint32(0xFF000000)


def _unpack_rgb(np, c):
    return np.stack([c & 255, (c >> 8) & 255, (c >> 16) & 255], axis=1).astype(np.float32)


def _pcg(np, v):
    s = v * np.uint32(747796405) + np.uint32(2891336453)
    w = ((s >> ((s >> np.uint32(28)) + np.uint32(4))) ^ s) * np.uint32(277803737)
    return (w >> np.uint32(22)) ^ w


def _unit(np, v):
    return (v >> np.uint32(8)).astype(np.float32) / np.float32(16777216.0)


def picture_size(w, h, scale):
    """Pixels for w × h units; very large exports are limited to what one GPU buffer can hold."""
    scale = min(float(scale), math.sqrt(MAX_PIXELS / (w * h)) * 0.999)
    return max(1, round(w * scale)), max(1, round(h * scale))


def _resolve_cpu(np, acc, density, glow, bg):
    count = acc[:, 3:4]
    rgb = acc[:, :3] / (255.0 * np.maximum(count, 1.0))
    d = count * density
    alpha = 1.0 - np.exp(-d)
    rgb = rgb + (1.0 - rgb) * (1.0 - np.exp(-d * glow))
    under = bg[3] * (1.0 - alpha)
    px = np.concatenate([rgb * alpha + np.array(bg[:3]) * under, alpha + under], axis=1)
    return _straight(np, np.clip(px * 255 + 0.5, 0, 255).astype(np.uint8))


def _resolve_gpu(b, acc, w, h, density, glow, bg):
    out = _shared(b, "out", w * h * 4)
    b.run(RESOLVE, [_uniform(b, "resolve", _pack(RESOLVE_PARAMS, n=w * h, density=density, glow=glow, bg_r=bg[0],
                                               bg_g=bg[1], bg_b=bg[2], bg_a=bg[3])), acc, out], w * h)
    return b.read_image(out, w, h)


def _shared(b, name, size):
    """Scratch buffers are kept between frames."""
    have = b.shared.get(name)
    if have is None or have[0] != size:
        b.shared.pop(name, None)
        have = b.shared[name] = (size, b.buffer(size))
    return have[1]


def _uniform(b, name, data):
    buf = _shared(b, "params-" + name, len(data))
    b.write(buf, data)
    return buf


# ------------------------------------------------------------------------ particles
class GPUParticles:
    """Particle system; created with create_gpu_particles(). Forces are added once and may be changed any time."""

    def __init__(self, count, width, height, start="zufall", colors=None, drag=0.96, bounds="rand", life=0,
                 wgsl=None, fallback=None, rng=None):
        np = self._np = _numpy()
        import random
        rng = rng or random.Random(1)
        self.width, self.height = float(width), float(height)
        if bounds not in BOUNDS:
            raise GPUError(f'create_gpu_particles(): bounds="{bounds}" gibt es nicht. Möglich: ' +
                           ", ".join(f'"{k}"' for k in BOUNDS))
        self.bounds, self.drag, self.life = bounds, float(drag), float(life)
        self.count = limit_count(count, "create_gpu_particles()")
        self._gpu = backend()
        self.wgsl, self.fallback = wgsl, fallback
        if wgsl is not None and not re.search(r"\bfn\s+force\s*\(", str(wgsl)):
            raise GPUError("create_gpu_particles(): wgsl braucht die Funktion "
                           "fn force(pos: vec2f, vel: vec2f, time: f32, id: u32) -> vec2f { … }")
        if wgsl is not None and self._gpu is None and fallback is None:
            raise GPUError(f"Eigene Kräfte in WGSL laufen nur auf der Grafikkarte ({_REASON}). "
                           "Ersatz für den Prozessor: fallback=funktion(x, y, vx, vy, time) → (ax, ay).")
        self.seed = rng.getrandbits(20)
        gen = np.random.default_rng(rng.getrandbits(64))
        self.time = 0.0
        self.generation = 0
        self._forces: list = []
        self.home, own = self._place(gen, start)
        if own is None and colors is not None:                      # fixed colour per particle
            own = ramp(colors, ())[gen.integers(0, 256, self.count)]
        self.own = own
        state = np.zeros((self.count, 4), np.float32)
        state[:, :2] = self.home
        self._acc, self._acc_size = None, None
        if self._gpu:
            self._state = self._gpu.buffer(state.nbytes, state)
            self._home = self._gpu.buffer(self.home.nbytes, self.home)
            self._own = self._gpu.buffer(self.count * 4, own if own is not None else np.zeros(self.count, np.uint32))
        else:
            self._state = state

    def __repr__(self):
        return f"<GPUParticles {self.count} {'WebGPU' if self._gpu else 'numpy'}>"

    def _place(self, g, start):
        np, n, w, h = self._np, self.count, self.width, self.height
        own = None
        if not isinstance(start, str) and (hasattr(start, "to_pil") or hasattr(start, "getdata")):
            from .shader import image_rgba
            data, iw, ih = image_rgba(start)                        # picture: position + colour of its pixels
            px = np.frombuffer(data, np.uint8).reshape(-1, 4)
            seen = np.flatnonzero(px[:, 3] > 127)
            if not len(seen):
                raise GPUError("create_gpu_particles(): Das Bild ist ganz durchsichtig.")
            pick = seen[g.integers(0, len(seen), n)]
            s = min(w / iw, h / ih)                                 # fit into the canvas, centred
            x = (pick % iw + g.random(n)) * s + (w - iw * s) / 2
            y = (pick // iw + g.random(n)) * s + (h - ih * s) / 2
            own = _pack_rgb(np, px[pick, :3])
        elif not isinstance(start, str):
            pts = np.asarray([(p[0], p[1]) for p in start], dtype=float).reshape(-1, 2)
            if not len(pts):
                raise GPUError("create_gpu_particles(): start enthält keine Punkte.")
            pick = np.arange(n) % len(pts)
            x, y = pts[pick, 0], pts[pick, 1]
        elif start == "zufall":
            x, y = g.random(n) * w, g.random(n) * h
        elif start in ("kreis", "ring", "mitte"):
            a, u = g.random(n) * math.tau, g.random(n)
            r = {"kreis": 0.4 * np.sqrt(u), "ring": 0.32 + 0.03 * u, "mitte": 0.03 * np.sqrt(u)}[start] * min(w, h)
            x, y = w / 2 + np.cos(a) * r, h / 2 + np.sin(a) * r
        else:
            raise GPUError(f'create_gpu_particles(): start="{start}" gibt es nicht. Möglich: "zufall", "kreis", '
                           '"ring", "mitte", ein Bild oder eine Liste von Punkten.')
        return np.stack([x, y], axis=1).astype(np.float32), own

    # ---------------------------------------------------------------- forces
    def _force(self, *v):
        self._forces.append([float(x) for x in v] + [0.0] * (8 - len(v)))
        return self

    def clear_forces(self):
        """Alle Kräfte entfernen (z. B. am Anfang von draw(), wenn sie sich ändern)."""
        self._forces = []
        return self

    def curl(self, strength=0.4, scale=200.0, speed=1.0):
        """Wirbelige Strömung ohne Quellen und Senken (Curl Noise)."""
        if not scale > 0:
            raise GPUError("curl(): scale muss größer als 0 sein.")
        return self._force(1, strength, scale, 0, speed)

    def attract(self, x, y, strength=0.5, radius=100.0):
        """Anziehung zu einem Punkt, am stärksten im Abstand radius; negative Stärke stößt ab."""
        return self._force(2, x, y, strength, max(1e-3, radius))

    def swirl(self, x, y, strength=0.5, radius=100.0):
        """Drehung um einen Punkt; negative Stärke dreht andersherum."""
        return self._force(3, x, y, strength, max(1e-3, radius))

    def gravity(self, x=0.0, y=0.1):
        """Gleichmäßiger Zug in eine Richtung."""
        return self._force(4, x, y)

    def go_home(self, strength=0.01):
        """Feder zurück zum Startpunkt."""
        return self._force(5, strength)

    # ---------------------------------------------------------------- simulation
    def step(self, n=1, dt=1.0):
        """n Schritte rechnen."""
        for _ in range(int(n)):
            (self._step_gpu if self._gpu else self._step_cpu)(float(dt))
            self.time += dt
            self.generation += 1
        return self

    def _step_gpu(self, dt):
        b = self._gpu
        forces = [x for f in self._forces for x in f] or [0.0] * 8
        p = _pack(SIM_PARAMS, n=self.count, w=self.width, h=self.height, time=self.time, dt=dt, drag=self.drag,
                  forces=len(self._forces), seed=self.seed, bounds=BOUNDS[self.bounds], life=self.life,
                  step=self.generation % 1048576)
        b.run((str(self.wgsl) + "\n" if self.wgsl else NO_FORCE) + SIM,      # own code first: its line numbers fit
              [_uniform(b, "sim", p), _uniform(b, f"forces{len(forces)}", struct.pack(f"{len(forces)}f", *forces)),
               self._state, self._home], self.count)

    def _noise_gradient(self, x, y, z, seed):
        np = self._np
        cx, cy, cz = np.floor(x), np.floor(y), math.floor(z)
        fx, fy, fz = x - cx, y - cy, z - cz

        def fade(f):
            return f * f * f * (f * (f * 6 - 15) + 10)

        def slope(f):
            return 30 * f * f * (f * (f - 2) + 1)
        ix, iy = cx.astype(np.int32).astype(np.uint32), cy.astype(np.int32).astype(np.uint32)
        layer = [_pcg(np, np.array([(cz + k + seed) & 0xFFFFFFFF], np.uint32)) for k in (0, 1)]
        su, sv, sw = fade(fx), fade(fy), fade(fz)

        def corner(dx, dy):
            a, b = (_unit(np, _pcg(np, ix + np.uint32(dx) + _pcg(np, iy + np.uint32(dy) + q))) for q in layer)
            return a + (b - a) * np.float32(sw)
        c00, c10, c01, c11 = corner(0, 0), corner(1, 0), corner(0, 1), corner(1, 1)
        ex, ey = c10 - c00, c01 - c00
        return slope(fx) * (ex + (c11 - c01 - ex) * sv), slope(fy) * (ey + (c11 - c10 - ey) * su)

    def _step_cpu(self, dt):
        np, s = self._np, self._state
        x, y, vx, vy = s[:, 0], s[:, 1], s[:, 2], s[:, 3]
        ax, ay = np.zeros_like(x), np.zeros_like(y)
        born = None
        if self.life > 0:
            q = _pcg(np, np.array([(self.generation % 1048576 + self.seed) & 0xFFFFFFFF], np.uint32))
            born = _unit(np, _pcg(np, np.arange(self.count, dtype=np.uint32) + q)) < 1.0 / self.life
        if self.fallback is not None and self.wgsl is not None:
            fx, fy = self.fallback(x, y, vx, vy, self.time)
            ax, ay = ax + fx, ay + fy
        for k, f in enumerate(self._forces):
            kind = f[0]
            if kind == 1:
                z, seed, scale = self.time * f[4] * 0.01, self.seed + k * 7919, np.float32(f[2])
                gx, gy = self._noise_gradient(x / scale, y / scale, z, seed)
                hx, hy = self._noise_gradient(x * 2 / scale, y * 2 / scale, z + 31.0, seed)
                ax, ay = ax + f[1] * (gy + 0.5 * hy), ay - f[1] * (gx + 0.5 * hx)
            elif kind in (2, 3):
                dx, dy = f[1] - x, f[2] - y
                m = 2 * f[3] * f[4] / (dx * dx + dy * dy + f[4] * f[4])
                dx, dy = dx * m, dy * m
                ax, ay = (ax + dx, ay + dy) if kind == 2 else (ax + dy, ay - dx)
            elif kind == 4:
                ax, ay = ax + f[1], ay + f[2]
            else:
                ax, ay = ax + (self.home[:, 0] - x) * f[1], ay + (self.home[:, 1] - y) * f[1]
        vx, vy = (vx + ax * dt) * self.drag, (vy + ay * dt) * self.drag
        x, y = x + vx * dt, y + vy * dt
        if self.bounds == "rand":
            x, y = x - np.floor(x / self.width) * self.width, y - np.floor(y / self.height) * self.height
        elif self.bounds == "abprallen":
            vx = np.where((x < 0) | (x > self.width), -vx, vx)
            vy = np.where((y < 0) | (y > self.height), -vy, vy)
            x, y = np.clip(x, 0, self.width), np.clip(y, 0, self.height)
        new = np.stack([x, y, vx, vy], axis=1).astype(np.float32)
        if born is not None:
            new[born, :2], new[born, 2:] = self.home[born], 0.0
        self._state = new

    # ---------------------------------------------------------------- picture
    def render(self, w, h, colors=None, background=None, trail=0.0, brightness=1.0, glow=0.0, speed=4.0) -> bytes:
        """RGBA pixels of the whole field at w × h."""
        np = self._np
        trail = min(max(float(trail), 0.0), 0.995)
        lut = ramp(colors, ("#16324f", "#2a9d8f", "#e9c46a", "#fff7e0"))
        density = max(0.0, float(brightness)) * w * h / self.count / 64.0 * 0.6    # same look for any count and size
        bg = _rgba(background)
        fresh = self._acc is None or self._acc_size != (w, h)
        own = self.own is not None and colors is None
        speed = max(1e-6, float(speed))
        if self._gpu:
            b = self._gpu
            if fresh:
                self._acc, self._acc_size = b.buffer(w * h * 16), (w, h)
            if fresh or trail == 0:
                b.clear(self._acc)
            else:
                b.run(FADE, [_uniform(b, "fade", _pack("n keep", n=w * h, keep=trail)), self._acc], w * h)
            p = _pack(SPLAT_PARAMS, n=self.count, w=w, h=h, scale=w / self.width, speed=speed, own=own)
            b.run(SPLAT, [_uniform(b, "splat", p), self._state, self._own, _uniform(b, "ramp", lut.tobytes()),
                          self._acc], self.count)
            return _resolve_gpu(b, self._acc, w, h, density, float(glow), bg)
        if fresh:
            self._acc, self._acc_size = np.zeros((w * h, 4)), (w, h)
        self._acc = np.floor(self._acc * trail)
        s = self._state
        c = self.own if own else \
            lut[(np.clip(np.hypot(s[:, 2], s[:, 3]) / speed, 0, 1) * 255).astype(np.intp)]
        rgb = _unpack_rgb(np, c)
        px, py = s[:, 0] * (w / self.width) - 0.5, s[:, 1] * (w / self.width) - 0.5
        ok = (np.abs(px) < 1e6) & (np.abs(py) < 1e6)
        px, py, rgb = px[ok], py[ok], rgb[ok]
        bx, by = np.floor(px), np.floor(py)
        fx, fy = px - bx, py - by
        for dx, dy, weight in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            ix, iy = bx.astype(np.intp) + dx, by.astype(np.intp) + dy
            k = (ix >= 0) & (iy >= 0) & (ix < w) & (iy < h)
            i, q = iy[k] * w + ix[k], np.floor(weight[k] * 64 + 0.5)
            for ch in range(3):
                self._acc[:, ch] += np.bincount(i, q * rgb[k, ch], w * h)
            self._acc[:, 3] += np.bincount(i, q, w * h)
        return _resolve_cpu(np, self._acc, density, float(glow), bg)


# ------------------------------------------------------------------------ fractal cloud
def _quat(rx, ry, rz):
    """Euler angles (radians, x then y then z) → quaternion (w, x, y, z)."""
    def mul(a, b):
        return (a[0] * b[0] - a[1] * b[1] - a[2] * b[2] - a[3] * b[3],
                a[0] * b[1] + a[1] * b[0] + a[2] * b[3] - a[3] * b[2],
                a[0] * b[2] - a[1] * b[3] + a[2] * b[0] + a[3] * b[1],
                a[0] * b[3] + a[1] * b[2] - a[2] * b[1] + a[3] * b[0])
    qx = (math.cos(rx / 2), math.sin(rx / 2), 0, 0)
    qy = (math.cos(ry / 2), 0, math.sin(ry / 2), 0)
    qz = (math.cos(rz / 2), 0, 0, math.sin(rz / 2))
    return mul(qz, mul(qy, qx))


def _slerp(a, b, t):
    d = sum(x * y for x, y in zip(a, b))
    if d < 0:
        b, d = tuple(-x for x in b), -d
    if d > 0.9995:
        q = [x + (y - x) * t for x, y in zip(a, b)]
    else:
        w = math.acos(d)
        q = [(x * math.sin((1 - t) * w) + y * math.sin(t * w)) / math.sin(w) for x, y in zip(a, b)]
    n = math.sqrt(sum(x * x for x in q))
    return tuple(x / n for x in q)


def _rotation(q):
    w, x, y, z = q
    return ((1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)),
            (2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)),
            (2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)))


FORMS = ("tetraeder", "oktaeder", "schwamm", "kreuz", "zufall")


class FractalForm:
    """An iterated function system: a list of maps (scale, quaternion, shift)."""

    def __init__(self, maps, name="eigene"):
        self.maps, self.name = maps, name

    def __repr__(self):
        return f"<FractalForm {self.name}, {len(self.maps)} Abbildungen>"

    @classmethod
    def make(cls, form, maps=5, rng=None):
        flat = (1.0, 0.0, 0.0, 0.0)
        if not isinstance(form, str):
            out = []
            for m in form:
                try:
                    scale, turn, shift = m
                    scale, turn, shift = float(scale), [float(a) for a in turn], tuple(float(v) for v in shift)
                    if len(turn) != 3 or len(shift) != 3:
                        raise ValueError
                except (TypeError, ValueError):
                    raise GPUError("create_fractal_form(): Jede Abbildung ist (Verkleinerung, (rx, ry, rz), "
                                   "(x, y, z)).") from None
                if not abs(scale) < 1:
                    raise GPUError("create_fractal_form(): Die Verkleinerung muss zwischen -1 und 1 liegen.")
                out.append((scale, _quat(*turn), shift))
            if not out:
                raise GPUError("create_fractal_form(): Es fehlt mindestens eine Abbildung.")
            return cls(out)
        r3 = [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)]
        if form == "tetraeder":
            pts, k = [(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)], 1 / 2
        elif form == "oktaeder":
            pts, k = [p for p in r3 if sum(map(abs, p)) == 1], 1 / 2
        elif form == "schwamm":
            pts, k = [p for p in r3 if sum(map(abs, p)) >= 2], 1 / 3
        elif form == "kreuz":
            pts, k = [p for p in r3 if sum(map(abs, p)) <= 1], 1 / 3
        elif form == "zufall":
            if rng is None:
                import random
                rng = random.Random(1)
            count = int(maps)
            if not 2 <= count <= 32:
                raise GPUError("create_fractal_form(): maps muss zwischen 2 und 32 liegen.")
            # total size of the pieces ≈ a surface (scale² · maps ≈ 1), so that it is neither dust nor a blob
            size = min(0.78, 1.05 / math.sqrt(count))
            return cls([(min(0.8, size * rng.uniform(0.85, 1.15)),
                         _quat(*(rng.uniform(-1.6, 1.6) for _ in range(3))),
                         tuple(rng.uniform(-0.75, 0.75) for _ in range(3))) for _ in range(count)], form)
        else:
            raise GPUError(f'create_fractal_form(): "{form}" gibt es nicht. Möglich: ' +
                           ", ".join(f'"{f}"' for f in FORMS) + " oder eine Liste von Abbildungen.")
        return cls([(k, flat, tuple(c * (1 - k) for c in p)) for p in pts], form)


def _matrices(a: FractalForm, b, t):
    """Maps between two forms as rows of 3 × 4 matrices; the shorter list repeats."""
    np = _numpy()
    b = b or a
    t = min(max(float(t), 0.0), 1.0)
    n = max(len(a.maps), len(b.maps)) if t > 0 else len(a.maps)
    if t == 1:
        a, n = b, len(b.maps)
    rows = []
    for i in range(n):
        s0, q0, p0 = a.maps[i % len(a.maps)]
        s1, q1, p1 = b.maps[i % len(b.maps)]
        s = s0 + (s1 - s0) * t
        for row, u, v in zip(_rotation(_slerp(q0, q1, t)), p0, p1):
            rows.append([s * c for c in row] + [u + (v - u) * t])
    return np.array(rows, np.float32)


def _chaos(np, mats, count, seed):
    """The chaos game in numpy – same random numbers as the WGSL kernel."""
    m = mats.reshape(-1, 3, 4)
    n = len(m)
    r = _pcg(np, np.arange(count, dtype=np.uint32) + _pcg(np, np.array([seed], np.uint32)))
    p, c = np.zeros((count, 3), np.float32), np.full(count, 0.5, np.float32)
    for _ in range(STEPS):
        r = _pcg(np, r)
        k = np.minimum((_unit(np, r) * np.float32(n)).astype(np.intp), n - 1)
        q = m[k]
        p = q[:, :, 0] * p[:, 0:1] + q[:, :, 1] * p[:, 1:2] + q[:, :, 2] * p[:, 2:3] + q[:, :, 3]
        c = 0.5 * (c + k.astype(np.float32) / max(n - 1, 1))
    return p, c


def render_cloud(a, b, morph, w, h, count, seed, rotate=(0.0, 0.0, 0.0), zoom=1.0, colors=None, background=None,
                 light=(-0.5, -0.8, 0.6), ao=1.0, shadow=1.0, ambient=0.35, fog=0.25, brightness=1.0) -> bytes:
    """RGBA pixels of a fractal point cloud. count must already be checked with limit_count()."""
    np = _numpy()
    mats = _matrices(a, b, morph)
    lut = ramp(colors, ("#f4a261", "#e76f51", "#2a9d8f", "#e9ecef"))
    bg = _rgba(background)
    sample, _ = _chaos(np, mats, 20_000, seed)                       # position and size: a sample is enough
    mid = (sample.min(0) + sample.max(0)) / 2
    fit = 1.0 / max(1e-6, float(np.sqrt(((sample - mid) ** 2).sum(1)).max()))
    rx, ry, rz = rotate                                              # spin around y first, then tilt: like a turntable
    view = np.array(_rotation(_quat(rx, 0, rz)), np.float32) @ np.array(_rotation(_quat(0, ry, 0)), np.float32)
    lit = np.asarray(light, dtype=float)
    lit = view.T @ (lit / max(1e-9, float(np.sqrt((lit ** 2).sum()))))        # fixed to the viewer
    size = 0.48 * min(w, h) * max(1e-3, float(zoom))
    full = max(0.5, count / (GRID * GRID * 8))
    density = max(0.0, float(brightness)) * w * h / count * 2.0
    b_ = backend()
    if b_ is None:
        return _cloud_cpu(np, mats, count, seed, mid, fit, view, lit, size, full, density, w, h, lut, bg,
                          ao, shadow, ambient, fog)
    pts = _shared(b_, "points", count * 16)
    b_.run(GEN, [_uniform(b_, "gen", _pack(GEN_PARAMS, n=count, maps=len(mats) // 3, seed=seed, cx=mid[0], cy=mid[1],
                                         cz=mid[2], fit=fit)), _uniform(b_, f"maps{len(mats)}", mats.tobytes()), pts], count)
    vox, lamp = _shared(b_, "voxels", GRID ** 3 * 4), _shared(b_, "light", GRID ** 3 * 4)
    depth, acc = _shared(b_, "depth", w * h * 4), _shared(b_, "sums", w * h * 16)
    for buf in (vox, depth, acc):
        b_.clear(buf)
    b_.run(VOXELIZE, [_uniform(b_, "voxel", _pack("n pad", n=count)), pts, vox], count)
    b_.run(LIGHT, [_uniform(b_, "light", _pack(LIGHT_PARAMS, full=full, ao=ao, shadow=shadow, ambient=ambient,
                                             lx=lit[0], ly=lit[1], lz=lit[2])), vox, lamp], GRID ** 3)
    v = _uniform(b_, "view", _pack(VIEW_PARAMS, n=count, w=w, h=h, size=size, fog=fog, bg_r=bg[0], bg_g=bg[1],
                                 bg_b=bg[2], **{r + c: view[i][j] for i, r in enumerate("abe")
                                                for j, c in enumerate("xyz")}))
    b_.run(DEPTH, [v, pts, depth], count)
    b_.run(SHADE, [v, pts, depth, lamp, _uniform(b_, "ramp", lut.tobytes()), acc], count)
    return _resolve_gpu(b_, acc, w, h, density, 0.0, bg)


def _cloud_cpu(np, mats, count, seed, mid, fit, view, lit, size, full, density, w, h, lut, bg, ao, shadow, ambient, fog):
    p, c = _chaos(np, mats, count, seed)
    p = (p - mid) * np.float32(fit)
    cell = (p / EXTENT * 0.5 + 0.5) * GRID - 0.5
    k = np.floor(cell + 0.5).astype(np.intp)
    k = k[((k >= 0) & (k < GRID)).all(1)]
    vox = np.bincount(k[:, 0] + GRID * (k[:, 1] + GRID * k[:, 2]), minlength=GRID ** 3).reshape(GRID, GRID, GRID)
    solid = (1 - np.exp(-vox / full)).astype(np.float32)             # axes z, y, x

    def moved(d):
        """solid at (cell + d), 0 outside the grid"""
        out = np.zeros_like(solid)
        dst = tuple(slice(max(0, -v), GRID - max(0, v)) for v in (d[2], d[1], d[0]))
        src = tuple(slice(max(0, v), GRID + min(0, v)) for v in (d[2], d[1], d[0]))
        if all(abs(v) < GRID for v in d):
            out[dst] = solid[src]
        return out
    near, block = np.zeros_like(solid), np.zeros_like(solid)
    for z in (-1, 0, 1):
        for y in (-1, 0, 1):
            for x in (-1, 0, 1):
                if x or y or z:
                    for s in (1, 2, 5):
                        near += moved((x * s, y * s, z * s))
    for s in range(2, 26):
        block += moved([math.floor(v * s + 0.5) for v in lit])
    lamp = 1.3 * np.exp(-ao * 3.5 * np.maximum(near / 78 - 0.3, 0)) * (ambient + (1 - ambient) * np.exp(-shadow * 0.22 * block))

    q = p @ view.T
    far = CAMERA - q[:, 2]
    ok = far >= 0.2
    kf = size * CAMERA / np.maximum(far, 0.2)
    ix, iy = np.floor(w * 0.5 + q[:, 0] * kf).astype(np.intp), np.floor(h * 0.5 + q[:, 1] * kf).astype(np.intp)
    ok &= (ix >= 0) & (iy >= 0) & (ix < w) & (iy < h)
    i, far, cell, c = (iy * w + ix)[ok], far[ok], cell[ok], c[ok]
    near_ = ((8 - np.minimum(far, 7.9)) * 1048576).astype(np.int64)
    depth = np.zeros(w * h, np.int64)
    np.maximum.at(depth, i, near_)
    seen = near_ + 20000 >= depth[i]
    i, far, cell, c = i[seen], far[seen], cell[seen], c[seen]
    cell = np.clip(cell, 0, GRID - 1.001)
    b0 = np.floor(cell).astype(np.intp)
    f = cell - b0
    light = np.zeros(len(i))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                light += lamp[b0[:, 2] + dz, b0[:, 1] + dy, b0[:, 0] + dx] * \
                    (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
    rgb = _unpack_rgb(np, lut[(np.clip(c, 0, 1) * 255).astype(np.intp)]) / 255 * light[:, None]
    away = (np.clip((far - CAMERA + 1) * 0.5, 0, 1) * fog)[:, None]
    rgb = np.floor(np.clip(rgb + (np.array(bg[:3]) - rgb) * away, 0, 1) * 255 + 0.5)
    acc = np.stack([np.bincount(i, rgb[:, ch], w * h) for ch in range(3)] + [np.bincount(i, minlength=w * h)], axis=1)
    return _resolve_cpu(np, acc.astype(float), density, 0.0, bg)
