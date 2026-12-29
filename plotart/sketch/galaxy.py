"""A spiral galaxy made of up to eight million stars, with a camera that flies through it.

    g = create_galaxy(1_000_000, arms=2)
    def draw():
        g.turn(0.01)
        galaxy_control(g)                 # drag, mouse wheel, W A S D, double click on a star
        draw_galaxy(g)

Every star is computed from its number alone (hash → kind, orbit, brightness), so nothing has to be uploaded
or stored: one WGSL kernel places, dims and draws it. The same formulas run in numpy without a graphics card.

  Arms     density waves: the stars overtake the arms and linger in them. The phase φ of a star relative to
           the arm is bent towards the crest (φ − s·sin φ), which gives a density of 1 / (1 − s·cos φ).
  Dust     not drawn but computed: the light of each star is dimmed and reddened by the dust between star
           and camera, sampled along the way. Seen from the side, that gives the dark lane.
  Picture  sum of all light → gas and bloom at a quarter of the resolution → automatic exposure → tone curve.

Inspired by Galaxcelerate by Chris Benjaminsen (https://chrisbenjaminsen.com/labs/galaxcelerate); the code and
the formulas here are written from scratch. Density waves: C. C. Lin & F. H. Shu 1964, https://doi.org/10.1086/147955
"""
from __future__ import annotations

import math

from .gpu import (HASH, GPUError, _numpy, _pack, _params_struct, _pcg, _rgba, _shared, _straight, _uniform, _unit,
                  backend, limit_count)

LOW = 4                         # gas and bloom are computed at 1 / LOW of the resolution
GAS = 9000                      # soft clouds (pink nebulae and haze), independent of the number of stars
REACH = 14                      # largest radius of a cloud in low-resolution pixels
FAR = 2500                      # stars of the distant sky
DUST_STEPS = 6
UNIT = 256.0                    # fixed-point value of the average pixel

SKY_PARAMS = ("n w h time arms twist strength bulge bar thick young nebula haze dust seed focal ex ey ez rx ry rz "
              "ux uy uz fx fy fz flux gas gasflux spikes")
COLOR_NAMES = ("kern", "scheibe", "jung", "nebel")
COLORS = ("#ffb870", "#ffe2bd", "#86aeff", "#ff4d78")

MODEL = _params_struct(SKY_PARAMS) + HASH + """
const TAU = 6.2831853;
struct Star { p: vec3f, kind: u32, lum: f32 }
fn corner(x: i32, y: i32, seed: u32) -> f32 { return unit(pcg(bitcast<u32>(x) + pcg(bitcast<u32>(y) + pcg(seed)))); }
fn vnoise(p: vec2f, seed: u32) -> f32 {
  let c = floor(p);
  let f = p - c;
  let i = vec2i(c);
  let s = f * f * (3.0 - 2.0 * f);
  return mix(mix(corner(i.x, i.y, seed), corner(i.x + 1, i.y, seed), s.x),
             mix(corner(i.x, i.y + 1, seed), corner(i.x + 1, i.y + 1, seed), s.x), s.y);
}
fn spiral(a: f32) -> f32 { return -P.twist * log(a + 0.06); }
fn wobble(a: f32, angle: f32) -> f32 {                 // arms are not perfectly smooth
  let q = a * vec2f(cos(angle), sin(angle));
  let s = u32(P.seed);
  return 1.6 * (vnoise(q * 5.0 + 40.0, s + 3u) - 0.5) + 0.8 * (vnoise(q * 13.0 + 80.0, s + 4u) - 0.5);
}
fn star(id: u32) -> Star {
  var h = pcg(id + pcg(u32(P.seed) + 77u));
  let u0 = unit(h); h = pcg(h);
  let u1 = unit(h); h = pcg(h);
  let u2 = unit(h); h = pcg(h);
  let u3 = unit(h); h = pcg(h);
  let u4 = unit(h); h = pcg(h);
  let u5 = unit(h); h = pcg(h);
  let u6 = unit(h);
  var out: Star;
  let pattern = P.time * 1.1;
  let core = 0.32 * P.bulge;
  if (id >= u32(P.gas) && u0 < core) {                 // central bulge
    let q = sqrt(u1) * 0.93;
    let r = 0.045 * q / (1.0 - q);
    let c = 2.0 * u2 - 1.0;
    let s = sqrt(max(0.0, 1.0 - c * c));
    let angle = TAU * u3 + P.time * 0.25 / (r + 0.12);
    let e = r * s * vec2f(cos(angle), sin(angle)) * vec2f(1.0 + 1.6 * P.bar, 1.0 - 0.35 * P.bar);
    out.p = vec3f(e.x * cos(pattern) - e.y * sin(pattern), e.x * sin(pattern) + e.y * cos(pattern), 0.7 * r * c);
    out.kind = 0u;
    out.lum = 0.5 + 0.5 * min(pow(u4 + 1e-6, -0.5), 12.0);
    return out;
  }
  out.kind = 1u;
  var v1 = u1; var v2 = u2; var v3 = u3;
  var bend = P.strength * 0.72;
  if (id < u32(P.gas)) {
    out.kind = select(4u, 3u, u0 < 0.35);              // pink nebulae, haze
    bend = select(P.strength * 0.85, min(0.97, P.strength * 1.12), out.kind == 3u);
  } else if (u0 < core + (1.0 - core) * 0.45 * P.young) {
    out.kind = 2u;                                     // young stars are born in clusters
    bend = min(0.95, P.strength * 1.05);
    if (u4 < 0.55) {
      var g = pcg(id / 48u + pcg(u32(P.seed) + 991u));
      v1 = unit(g); g = pcg(g);
      v2 = unit(g); g = pcg(g);
      v3 = unit(g);
    }
  }
  var a = -0.155 * log(max(v1 * v2, 1e-7));
  if (out.kind >= 2u) { a = 0.13 + a * 0.9; }
  a = a * (1.0 + 0.05 * (u5 - 0.5));
  let angle = TAU * v3 + P.time * 0.55 / (a + 0.12);
  let rel = angle - pattern;
  var phase = P.arms * (rel - spiral(a)) + wobble(a, rel);
  phase = phase - TAU * floor(phase / TAU);
  let s = bend * smoothstep(0.05, 0.2, a);
  var bent = phase - s * sin(phase);
  bent = bent - 0.75 * s * sin(bent);
  let t = angle + (bent - phase) / P.arms;
  let spread = select(0.0, 0.011, out.kind == 2u) * vec2f(u5 + u6 - 1.0, u6 - u5);
  let high = select(0.25, 1.0, out.kind == 1u || out.kind == 4u) * P.thick;
  let z = 0.022 * high * log(max(u6, 1e-5)) * select(-1.0, 1.0, fract(u5 * 64.0) < 0.5);
  var flat = a * vec2f(cos(t), sin(t));
  if (P.bar > 0.0) {                                   // the inner disc is drawn out into a bar
    let k = P.bar * (1.0 - smoothstep(0.1, 0.3, a));
    let c = cos(pattern);
    let d = sin(pattern);
    let e = vec2f(flat.x * c + flat.y * d, flat.y * c - flat.x * d) * vec2f(1.0 + 0.7 * k, 1.0 - 0.6 * k);
    flat = vec2f(e.x * c - e.y * d, e.x * d + e.y * c);
  }
  out.p = vec3f(flat + spread, z);
  let edge = 1.0 - smoothstep(0.85, 1.35, a);
  out.lum = edge * (0.4 + 0.5 * min(pow(u2 * 0.5 + u5 * 0.5 + 1e-6, -0.7), 6.0));
  if (out.kind == 2u) { out.lum = edge * 1.3 * min(pow(fract(u5 * 977.0) + 1e-5, -0.6), 28.0); }
  if (out.kind == 3u) { out.lum = edge * P.nebula * 0.75 * (0.2 + 2.5 * u4 * u4 * u4); }
  if (out.kind == 4u) { out.lum = edge * P.haze * 1.1; }
  return out;
}
fn dust_at(p: vec3f) -> f32 {
  let a = length(p.xy);
  let rel = atan2(p.y, p.x) - P.time * 1.1;
  let phase = P.arms * (rel - spiral(a)) + wobble(a, rel) + 0.75;       // just inside the arms
  let lane = 0.12 + 1.5 * exp(3.5 * P.strength * (cos(phase) - 1.0));
  let q = a * vec2f(cos(rel), sin(rel));
  let s = u32(P.seed);
  let curl = 1.0 - abs(2.0 * vnoise(q * 11.0 + 20.0, s + 9u) - 1.0);
  let fine = 1.0 - abs(2.0 * vnoise(q * 31.0 + 60.0, s + 10u) - 1.0);
  return lane * (0.25 + 1.5 * curl * curl * (0.4 + fine)) * smoothstep(0.03, 0.14, a) * exp(-a * 1.9) * exp(-abs(p.z) / 0.011);
}
fn dust_between(p: vec3f, eye: vec3f, id: u32) -> f32 {
  if (P.dust <= 0.0) { return 0.0; }
  let d = eye - p;
  let slab = 0.05;                                     // no dust above and below this height
  var t0 = 0.0;
  var t1 = 1.0;
  if (abs(d.z) > 1e-5) {
    let a = (-slab - p.z) / d.z;
    let b = (slab - p.z) / d.z;
    t0 = max(t0, min(a, b));
    t1 = min(t1, max(a, b));
  } else if (abs(p.z) > slab) { return 0.0; }
  let full = length(d);
  t1 = min(t1, t0 + 1.6 / max(full, 1e-5));
  if (t1 <= t0) { return 0.0; }
  let step = (t1 - t0) / STEPS;
  var sum = 0.0;
  let shift = unit(pcg(id + 5u));
  for (var k = 0.0; k < STEPS; k += 1.0) { sum += dust_at(p + d * (t0 + (k + shift) * step)); }
  return sum * step * full * P.dust * 70.0;
}
fn view(p: vec3f) -> vec3f {                           // pixel x, pixel y, distance along the view
  let d = p - vec3f(P.ex, P.ey, P.ez);
  let far = dot(d, vec3f(P.fx, P.fy, P.fz));
  let k = P.focal / max(far, 1e-6);
  return vec3f(P.w * 0.5 + dot(d, vec3f(P.rx, P.ry, P.rz)) * k, P.h * 0.5 - dot(d, vec3f(P.ux, P.uy, P.uz)) * k, far);
}
""".replace("STEPS", f"{DUST_STEPS}.0")

STARS = MODEL + """
@group(0) @binding(0) var<storage, read> P: Params;
@group(0) @binding(1) var<storage, read> C: array<vec4f>;
@group(0) @binding(2) var<storage, read_write> A: array<atomic<u32>>;
fn put(x: i32, y: i32, light: vec3f, luck: f32) {
  if (x < 0 || y < 0 || x >= i32(P.w) || y >= i32(P.h)) { return; }
  let i = 3u * (u32(y) * u32(P.w) + u32(x));
  let v = vec3u(min(light, vec3f(1e7)) + luck);        // random rounding keeps faint stars
  if (atomicLoad(&A[i]) > 1000000000u) { return; }
  if (v.x > 0u) { atomicAdd(&A[i], v.x); }
  if (v.y > 0u) { atomicAdd(&A[i + 1u], v.y); }
  if (v.z > 0u) { atomicAdd(&A[i + 2u], v.z); }
}
@compute @workgroup_size(256)
fn main(@builtin(global_invocation_id) g: vec3u) {
  let id = g.x + u32(P.gas);
  if (g.x >= u32(P.n)) { return; }
  var q: vec3f;
  var light: vec3f;
  if (g.x < FARu) {                                    // distant sky: directions only
    var h = pcg(id + pcg(u32(P.seed) + 4242u));
    let c = 2.0 * unit(h) - 1.0; h = pcg(h);
    let t = TAU * unit(h); h = pcg(h);
    let s = sqrt(max(0.0, 1.0 - c * c));
    q = view(vec3f(P.ex, P.ey, P.ez) + 100.0 * vec3f(s * cos(t), s * sin(t), c));
    light = mix(C[0].rgb, C[2].rgb, unit(pcg(h))) * 250.0 * pow(unit(h) + 1e-4, -0.5);
  } else {
    let s = star(id);
    q = view(s.p);
    if (q.z < 0.0005 || q.x < -9.0 || q.y < -9.0 || q.x > P.w + 9.0 || q.y > P.h + 9.0) { return; }
    let tau = dust_between(s.p, vec3f(P.ex, P.ey, P.ez), id);
    light = C[s.kind].rgb * s.lum * P.flux / max(q.z * q.z, 0.0004) * exp(-tau * vec3f(0.75, 1.1, 1.6));
  }
  if (q.z < 0.0005) { return; }
  let luck = unit(pcg(id * 7u + 3u));
  let p = q.xy - 0.5;
  let near = clamp(0.0011 * P.focal / q.z - 0.6, 0.0, 6.0);          // close stars become small discs
  if (near > 0.35) {
    let r = i32(ceil(near + 0.5));
    let m = floor(p + 0.5);
    var total = 0.0;
    for (var y = -r; y <= r; y++) { for (var x = -r; x <= r; x++) {
      let d = m + vec2f(f32(x), f32(y)) - p;
      total += exp(-dot(d, d) / (0.35 * near * near + 0.2)); } }
    for (var y = -r; y <= r; y++) { for (var x = -r; x <= r; x++) {
      let d = m + vec2f(f32(x), f32(y)) - p;
      put(i32(m.x) + x, i32(m.y) + y, light * exp(-dot(d, d) / (0.35 * near * near + 0.2)) / total, luck); } }
  } else {
    let b = floor(p);
    let f = p - b;
    let x = i32(b.x);
    let y = i32(b.y);
    put(x, y, light * (1.0 - f.x) * (1.0 - f.y), luck);
    put(x + 1, y, light * f.x * (1.0 - f.y), luck);
    put(x, y + 1, light * (1.0 - f.x) * f.y, luck);
    put(x + 1, y + 1, light * f.x * f.y, luck);
  }
  let power = max(light.x, max(light.y, light.z));
  if (P.spikes > 0.0 && power > 9000.0) {              // rays of the brightest stars
    let long = i32(min(60.0, P.spikes * 5.0 * log2(power / 9000.0) * P.h / 800.0 + 2.0));
    let m = vec2i(floor(q.xy));
    for (var k = 1; k <= long; k++) {
      let fade = 1.0 - f32(k) / f32(long + 1);
      let l = light * 0.05 * fade * fade;
      put(m.x + k, m.y, l, luck); put(m.x - k, m.y, l, luck);
      put(m.x, m.y + k, l, luck); put(m.x, m.y - k, l, luck);
    }
  }
}
""".replace("FARu", f"{FAR}u")

CLOUDS = MODEL + """
@group(0) @binding(0) var<storage, read> P: Params;
@group(0) @binding(1) var<storage, read> C: array<vec4f>;
@group(0) @binding(2) var<storage, read_write> A: array<atomic<u32>>;
@compute @workgroup_size(256)
fn main(@builtin(global_invocation_id) g: vec3u) {
  if (g.x >= u32(P.gas)) { return; }
  let s = star(g.x);
  if (s.lum <= 0.0) { return; }
  let q = view(s.p);
  if (q.z < 0.01) { return; }
  let w = i32(ceil(P.w / LOW));
  let h = i32(ceil(P.h / LOW));
  let size = select(0.05, 0.007 + 0.012 * unit(pcg(g.x + 9u)), s.kind == 3u) * P.focal / (q.z * LOW);
  let r = clamp(size, 1.0, REACH);
  let p = q.xy / LOW - 0.5;
  if (p.x < -r || p.y < -r || p.x > f32(w) + r || p.y > f32(h) + r) { return; }
  let tau = 0.6 * dust_between(s.p, vec3f(P.ex, P.ey, P.ez), g.x);
  let tone = select(mix(C[1].rgb, C[2].rgb, 0.5), C[3].rgb, s.kind == 3u);
  // the same light on fewer pixels; clouds larger than REACH would be too bright, so they are dimmed
  let light = tone * s.lum * P.gasflux / (q.z * q.z) * exp(-tau * vec3f(0.75, 1.1, 1.6)) * min(1.0, REACH * REACH / (size * size))
              * smoothstep(0.02, 0.15, q.z) * 1.273 / (r * r);
  let luck = unit(pcg(g.x * 7u + 3u));
  for (var y = i32(ceil(p.y - r)); y <= i32(floor(p.y + r)); y++) {
    for (var x = i32(ceil(p.x - r)); x <= i32(floor(p.x + r)); x++) {
      if (x < 0 || y < 0 || x >= w || y >= h) { continue; }
      let d = vec2f(f32(x), f32(y)) - p;
      let k = max(0.0, 1.0 - dot(d, d) / (r * r));
      let v = vec3u(min(light * k * k * k, vec3f(1e7)) + luck);
      let i = 3u * u32(y * w + x);
      if (atomicLoad(&A[i]) > 1000000000u) { continue; }
      atomicAdd(&A[i], v.x);
      atomicAdd(&A[i + 1u], v.y);
      atomicAdd(&A[i + 2u], v.z);
    }
  }
}
""".replace("LOW", f"{LOW}.0").replace("REACH", f"{REACH}.0")

SHRINK = _params_struct("n w h lw lh pad") + """
@group(0) @binding(0) var<storage, read> P: Params;
@group(0) @binding(1) var<storage, read> A: array<u32>;
@group(0) @binding(2) var<storage, read> G: array<u32>;
@group(0) @binding(3) var<storage, read_write> O: array<vec4f>;
@compute @workgroup_size(256)
fn main(@builtin(global_invocation_id) g: vec3u) {
  if (g.x >= u32(P.n)) { return; }
  let x = g.x % u32(P.lw);
  let y = g.x / u32(P.lw);
  var sum = vec4f(0.0);
  for (var j = 0u; j < LOWu; j++) { for (var i = 0u; i < LOWu; i++) {
    let px = LOWu * x + i;
    let py = LOWu * y + j;
    if (px >= u32(P.w) || py >= u32(P.h)) { continue; }
    let k = 3u * (py * u32(P.w) + px);
    sum += vec4f(f32(A[k]), f32(A[k + 1u]), f32(A[k + 2u]), 1.0);
  } }
  let k = 3u * g.x;
  O[g.x] = vec4f((sum.rgb / max(sum.a, 1.0) + vec3f(f32(G[k]), f32(G[k + 1u]), f32(G[k + 2u]))) / UNIT, 1.0);
}
""".replace("LOW", str(LOW)).replace("UNIT", f"{UNIT}")

BLUR = _params_struct("n w h dx dy sigma pad1 pad2") + """
@group(0) @binding(0) var<storage, read> P: Params;
@group(0) @binding(1) var<storage, read> I: array<vec4f>;
@group(0) @binding(2) var<storage, read_write> O: array<vec4f>;
@compute @workgroup_size(256)
fn main(@builtin(global_invocation_id) g: vec3u) {
  if (g.x >= u32(P.n)) { return; }
  let w = i32(P.w);
  let x = i32(g.x) % w;
  let y = i32(g.x) / w;
  let r = i32(ceil(2.5 * P.sigma));
  var sum = vec4f(0.0);
  var total = 0.0;
  for (var k = -r; k <= r; k++) {
    let a = x + k * i32(P.dx);
    let b = y + k * i32(P.dy);
    let v = exp(-0.5 * f32(k * k) / (P.sigma * P.sigma));
    total += v;
    if (a < 0 || b < 0 || a >= w || b >= i32(P.h)) { continue; }
    sum += v * I[b * w + a];
  }
  O[g.x] = sum / total;
}
"""

# automatic exposure: how bright is the picture where there is light? (contraharmonic mean of a sample)
METER = _params_struct("n count step pad") + """
@group(0) @binding(0) var<storage, read> P: Params;
@group(0) @binding(1) var<storage, read> I: array<vec4f>;
@group(0) @binding(2) var<storage, read_write> E: array<f32>;
@compute @workgroup_size(256)
fn main(@builtin(global_invocation_id) g: vec3u) {
  if (g.x > 0u) { return; }
  var a = 1e-6;
  var b = 1e-9;
  for (var i = 0u; i < u32(P.count); i += u32(P.step)) {
    let l = dot(I[i].rgb, vec3f(0.3, 0.5, 0.2));
    a += l;
    b += l * l;
  }
  E[0] = a / b;
}
"""

FINISH_PARAMS = "n w h lw lh exposure adapt bloom film bg_r bg_g bg_b"
FINISH = _params_struct(FINISH_PARAMS) + HASH + """
@group(0) @binding(0) var<storage, read> P: Params;
@group(0) @binding(1) var<storage, read> A: array<u32>;
@group(0) @binding(2) var<storage, read> G: array<u32>;
@group(0) @binding(3) var<storage, read> B: array<vec4f>;
@group(0) @binding(4) var<storage, read> W: array<vec4f>;
@group(0) @binding(5) var<storage, read> E: array<f32>;
@group(0) @binding(6) var<storage, read_write> O: array<u32>;
fn low(x: i32, y: i32) -> vec3f {
  let i = u32(clamp(y, 0, i32(P.lh) - 1) * i32(P.lw) + clamp(x, 0, i32(P.lw) - 1));
  return vec3f(f32(G[3u * i]), f32(G[3u * i + 1u]), f32(G[3u * i + 2u])) / UNIT
         + P.bloom * (0.10 * B[i].rgb + 0.10 * W[i].rgb);
}
@compute @workgroup_size(256)
fn main(@builtin(global_invocation_id) g: vec3u) {
  if (g.x >= u32(P.n)) { return; }
  let x = g.x % u32(P.w);
  let y = g.x / u32(P.w);
  let p = (vec2f(f32(x), f32(y)) + 0.5) / LOW - 0.5;
  let b = vec2i(floor(p));
  let f = p - floor(p);
  let soft = mix(mix(low(b.x, b.y), low(b.x + 1, b.y), f.x), mix(low(b.x, b.y + 1), low(b.x + 1, b.y + 1), f.x), f.y);
  let i = 3u * g.x;
  var c = vec3f(f32(A[i]), f32(A[i + 1u]), f32(A[i + 2u])) / UNIT + soft;
  c *= P.exposure * mix(1.0, 1.7 * E[0], P.adapt);
  if (P.film > 0.0) {
    let d = (vec2f(f32(x), f32(y)) + 0.5) / vec2f(P.w, P.h) * 2.0 - 1.0;
    c *= 1.0 - 0.38 * P.film * dot(d, d);
  }
  c = c / (1.0 + 0.18 * max(c.r, max(c.g, c.b)));      // keeps the colour of bright places a little longer
  c = 1.0 - exp(-c);
  if (P.film > 0.0) { c += P.film * 0.05 * (unit(pcg(g.x + 11u)) - 0.5); }
  c = c + vec3f(P.bg_r, P.bg_g, P.bg_b) * (1.0 - c);
  O[g.x] = pack4x8unorm(vec4f(c, 1.0));
}
""".replace("LOW", f"{LOW}.0").replace("UNIT", f"{UNIT}")


class Galaxy:
    """A galaxy and the camera in front of it. Radius of the visible disc: about 1."""

    def __init__(self, stars=1_000_000, arms=2, twist=3.2, strength=0.8, bulge=0.6, bar=0.0, thickness=1.0, young=0.5,
                 nebula=0.6, haze=0.5, dust=0.6, seed=1):
        self.count = limit_count(stars, "create_galaxy()")
        if int(arms) < 1 or int(arms) > 12:
            raise GPUError("create_galaxy(): arms liegt zwischen 1 und 12.")
        self.arms, self.twist, self.strength = int(arms), float(twist), min(0.95, max(0.0, float(strength)))
        self.bulge, self.bar = min(2.0, max(0.0, float(bulge))), min(1.0, max(0.0, float(bar)))
        self.thickness, self.young = max(0.05, float(thickness)), min(2.0, max(0.0, float(young)))
        self.nebula, self.haze, self.dust = max(0.0, float(nebula)), max(0.0, float(haze)), max(0.0, float(dust))
        self.seed = int(seed) & 0xFFFFF
        self.time = 20.0
        self.fov = 0.9
        self.eye, self.right, self.up, self.forward = (0.0, 0.0, 2.4), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, -1.0)
        self.target = None                              # number of the star the camera travels to
        self._pull = (0.0, 0.0, 0.0)
        self._last_press = None
        self._frame = 0

    def __repr__(self):
        return f"Galaxie({self.count} Sterne, {self.arms} Arme)"

    def turn(self, dt=0.01):
        """Zeit vergeht: innen drehen sich die Sterne schneller als außen, die Arme bleiben erhalten."""
        self.time += float(dt)
        return self

    # ---------------------------------------------------------------- camera
    def camera(self, distance=2.4, tilt=0.9, angle=0.0, center=(0.0, 0.0, 0.0), roll=0.0):
        """Kamera auf einer Kugel um center: tilt 0 = von oben, π/2 = genau von der Seite. angle dreht rundherum."""
        ct, st, ca, sa = math.cos(tilt), math.sin(tilt), math.cos(angle), math.sin(angle)
        back = (st * sa, -st * ca, ct)
        right, up = (ca, sa, 0.0), (-ct * sa, ct * ca, st)
        cr, sr = math.cos(roll), math.sin(roll)
        self.forward = tuple(-v for v in back)
        self.right = tuple(cr * a + sr * b for a, b in zip(right, up))
        self.up = tuple(cr * b - sr * a for a, b in zip(right, up))
        self.eye = tuple(c + distance * b for c, b in zip(center, back))
        self.target = None
        return self

    def look(self, yaw=0.0, pitch=0.0, roll=0.0):
        """Blick drehen (Bogenmaß): nach rechts, nach oben, um die eigene Achse."""
        def spin(a, b, w):
            c, s = math.cos(w), math.sin(w)
            return tuple(c * p + s * q for p, q in zip(a, b)), tuple(c * q - s * p for p, q in zip(a, b))
        self.forward, self.right = spin(self.forward, self.right, yaw)
        self.forward, self.up = spin(self.forward, self.up, pitch)
        self.right, self.up = spin(self.right, self.up, roll)
        self._straighten()
        return self

    def orbit(self, dx, dy):
        """Um die Mitte (oder den angeflogenen Stern) kreisen."""
        c = self.position(self.target) if self.target is not None else (0.0, 0.0, 0.0)
        d = tuple(e - q for e, q in zip(self.eye, c))
        local = [sum(p * q for p, q in zip(d, axis)) for axis in (self.right, self.up, self.forward)]
        self.look(dx, dy)
        self.eye = tuple(c[k] + local[0] * self.right[k] + local[1] * self.up[k] + local[2] * self.forward[k] for k in range(3))
        return self

    def move(self, forward=0.0, right=0.0, up=0.0):
        """Fliegen: nach vorne, nach rechts, nach oben (1 = Halbmesser der Galaxie)."""
        self.eye = tuple(e + forward * f + right * r + up * u
                         for e, f, r, u in zip(self.eye, self.forward, self.right, self.up))
        return self

    def _straighten(self):                              # rounding errors would add up over thousands of frames
        def unit(v):
            n = math.sqrt(sum(p * p for p in v)) or 1.0
            return tuple(p / n for p in v)
        f = self.forward = unit(self.forward)
        d = sum(p * q for p, q in zip(self.up, f))
        u = self.up = unit(tuple(p - d * q for p, q in zip(self.up, f)))
        self.right = (f[1] * u[2] - f[2] * u[1], f[2] * u[0] - f[0] * u[2], f[0] * u[1] - f[1] * u[0])

    def fly_to(self, star, ease=0.06, distance=0.03):
        """Ein Stück auf einen Stern zufliegen (jedes Bild aufrufen); star ist die Nummer aus .pick() oder .stars()."""
        self.target = int(star)
        d = tuple(p - e for p, e in zip(self.position(self.target), self.eye))
        far = math.sqrt(sum(v * v for v in d)) or 1e-9
        ahead = max(-1.0, min(1.0, sum(p * q for p, q in zip(d, self.forward)) / far))
        side, high = (sum(p * q for p, q in zip(d, axis)) for axis in (self.right, self.up))
        turn = math.acos(ahead) * min(1.0, ease * 2)
        n = math.hypot(side, high)
        if n > 1e-9:
            self.look(turn * side / n, turn * high / n)
        go = (far - distance) * ease / far
        self.eye = tuple(e + go * v for e, v in zip(self.eye, d))
        return self

    def control(self, inp, keys, events, width, height):
        """One frame of mouse and keyboard, see galaxy_control()."""
        self._frame += 1
        for ev in events:
            kind = ev.get("type")
            if kind == "mouse_pressed" and "x" in ev:
                last, self._last_press = self._last_press, (self._frame, ev["x"], ev["y"])
                if last and self._frame - last[0] < 14 and math.hypot(ev["x"] - last[1], ev["y"] - last[2]) < width * 0.02:
                    self.target, self._last_press = self.pick(ev["x"], ev["y"], width, height), None
            elif kind == "key_pressed" and str(ev.get("key", "")).lower() in ("escape", "x"):
                self.target = None
        middle = math.sqrt(sum(v * v for v in self.eye))
        if inp.get("mouse_is_pressed"):
            dx = (inp.get("mouse_x", 0) - inp.get("pmouse_x", 0)) / width * 3
            dy = (inp.get("mouse_y", 0) - inp.get("pmouse_y", 0)) / height * 3
            if self.target is not None or middle > 0.9:
                self.orbit(-dx, dy)
            else:                                       # inside the galaxy dragging turns the view
                self.look(-dx * 0.5, dy * 0.5)
        speed = 0.0025 * max(0.15, min(middle, 3.0)) * (5.0 if "shift" in keys else 1.0)
        want = [speed * ((a in keys) - (b in keys)) for a, b in (("w", "s"), ("d", "a"), (" ", "c"))]
        self._pull = tuple(p + 0.15 * (w - p) for p, w in zip(self._pull, want))      # soft start and stop
        if any(want):
            self.target = None
        if max(map(abs, self._pull)) > 1e-7:
            self.move(*self._pull)
        roll = ("e" in keys) - ("q" in keys)
        if roll:
            self.look(roll=0.02 * roll)
        wheel = inp.get("wheel") or 0.0
        if wheel:
            c = self.position(self.target) if self.target is not None else (0.0, 0.0, 0.0)
            k = 1.0015 ** max(-600.0, min(600.0, wheel))
            self.eye = tuple(q + (e - q) * k for e, q in zip(self.eye, c))
        elif self.target is not None:
            self.fly_to(self.target)
        return self

    # ---------------------------------------------------------------- numbers
    def _params(self, w, h, **more):
        focal = 0.5 * min(w, h) / math.tan(self.fov / 2)
        values = dict(n=self.count, w=w, h=h, time=self.time, arms=self.arms, twist=self.twist, strength=self.strength,
                      bulge=self.bulge, bar=self.bar, thick=self.thickness, young=self.young, nebula=self.nebula,
                      haze=self.haze, dust=self.dust, seed=self.seed, focal=focal, gas=GAS,
                      flux=UNIT * w * h / self.count, gasflux=UNIT * w * h / LOW ** 2 / GAS * 0.8)
        for name, v in zip("erufo", (self.eye, self.right, self.up, self.forward)):
            values.update({name + axis: value for axis, value in zip("xyz", v)})
        values.update(more)
        return values

    def position(self, star):
        """Ort eines Sterns (x, y, z) zur jetzigen Zeit."""
        np = _numpy()
        p, _, _ = _stars(np, np.array([star], np.uint32), self._params(100, 100))
        return tuple(float(v) for v in p[0])

    def _visible(self, w, h, sample):
        np = _numpy()
        P = self._params(w, h)
        ids = np.arange(GAS + FAR, GAS + max(FAR + 1, min(self.count, FAR + sample)), dtype=np.uint32)
        p, kind, lum = _stars(np, ids, P)
        x, y, far = _view(np, p, P)
        ok = (far > 0.001) & (x >= 0) & (y >= 0) & (x < w) & (y < h) & (lum > 0)
        return np, P, ids[ok], p[ok], kind[ok], lum[ok], x[ok], y[ok], far[ok]

    def pick(self, x, y, width, height):
        """Nummer eines hellen Sterns nahe (x, y) auf der Leinwand, None ohne Treffer."""
        np, _, ids, _, _, lum, sx, sy, far = self._visible(width, height, 120_000)
        if not len(ids):
            return None
        miss = np.hypot(sx - x, sy - y) / width
        return int(ids[np.argmin(miss + 0.004 / (0.2 + lum / np.maximum(far, 0.05)) + 0.02 * np.minimum(far, 3.0))])

    def stars(self, n, width, height, contrast=1.0):
        """n sichtbare Sterne als Punkte (x, y, Helligkeit 0 … 1, Art) auf der Leinwand, z. B. für den Plotter.

        Art: 0 Kern, 1 Scheibe, 2 junge Sterne. Staub lässt dunkle Bahnen frei; contrast betont die hellen Sterne.
        """
        np, P, ids, p, kind, lum, x, y, far = self._visible(width, height, 200_000)
        if not len(ids):
            return []
        dim = np.exp(-1.1 * _dust_between(np, p, ids, P))
        weight = (np.minimum(lum, 6) * dim / np.maximum(far, 0.05) ** 2) ** float(contrast)
        gen = np.random.default_rng(self.seed)
        order = np.argsort(-(gen.random(len(ids)) ** (1 / np.maximum(weight / weight.max(), 1e-9))), kind="stable")
        take = order[:max(0, int(n))]
        light = weight[take] ** 0.5
        light = light / max(light.max(), 1e-9) if len(take) else light
        return list(zip(x[take].tolist(), y[take].tolist(), light.tolist(), kind[take].tolist()))

    # ---------------------------------------------------------------- picture
    def render(self, w, h, exposure=1.0, auto=True, bloom=1.0, spikes=0.5, film=0.0, colors=None, background=None) -> bytes:
        """RGBA pixels."""
        np = _numpy()
        colors = tuple(colors or COLORS)
        if len(colors) != 4:
            raise GPUError(f"draw_galaxy(): colors braucht vier Farben: {', '.join(COLOR_NAMES)}.")
        tone = np.array([(*_rgba(c)[:3], 1.0) for c in colors], np.float32) ** np.float32([1.6, 1.6, 1.6, 1.0])
        tone[:, :3] /= np.maximum(tone[:, :3] @ np.float32([0.3, 0.5, 0.2]), 0.12)[:, None]      # equally bright
        bg = _rgba(background)
        lw, lh = -(-w // LOW), -(-h // LOW)
        P = self._params(w, h, spikes=max(0.0, float(spikes)))
        near, wide = max(0.8, min(lw, lh) * 0.012), max(1.5, min(lw, lh) * 0.06)
        end = dict(n=w * h, w=w, h=h, lw=lw, lh=lh, exposure=max(0.0, float(exposure)), adapt=1.0 if auto else 0.0,
                   bloom=max(0.0, float(bloom)), film=max(0.0, float(film)), bg_r=bg[0], bg_g=bg[1], bg_b=bg[2])
        step = max(1, lw * lh // 16384) | 1             # odd: does not follow the columns
        b = backend()
        if b is None:
            return _render_cpu(np, P, tone[:, :3], w, h, lw, lh, near, wide, step, end)
        low = lw * lh
        sums, gas = _shared(b, "galaxy", w * h * 12), _shared(b, "galaxy-gas", low * 12)
        for buf in (sums, gas):
            b.clear(buf)
        u = _uniform(b, "galaxy", _pack(SKY_PARAMS, **P))
        c = _uniform(b, "galaxy-colors", tone.tobytes())
        b.run(STARS, [u, c, sums], self.count)
        b.run(CLOUDS, [u, c, gas], GAS)
        small, one, two, big = (_shared(b, "galaxy-" + k, low * 16) for k in ("small", "one", "two", "big"))
        b.run(SHRINK, [_uniform(b, "shrink", _pack("n w h lw lh pad", n=low, w=w, h=h, lw=lw, lh=lh)), sums, gas, small], low)
        for k, (src, dst, dx, sigma) in enumerate(((small, one, 1, near), (one, two, 0, near), (two, one, 1, wide),
                                                   (one, big, 0, wide))):
            b.run(BLUR, [_uniform(b, f"blur{k}", _pack("n w h dx dy sigma pad1 pad2", n=low, w=lw, h=lh, dx=dx, dy=1 - dx,
                                                       sigma=sigma)), src, dst], low)
        meter, out = _shared(b, "meter", 16), _shared(b, "out", w * h * 4)
        b.run(METER, [_uniform(b, "meter", _pack("n count step pad", n=1, count=low, step=step)), two, meter], 1)
        b.run(FINISH, [_uniform(b, "finish", _pack(FINISH_PARAMS, **end)), sums, gas, two, big, meter, out], w * h)
        return b.read_image(out, w, h)


# ------------------------------------------------------------------------ the same in numpy
def _corner(np, x, y, seed):
    return _unit(np, _pcg(np, x + _pcg(np, y + _pcg(np, np.full(1, seed, np.uint32)))))


def _vnoise(np, x, y, seed):
    cx, cy = np.floor(x), np.floor(y)
    fx, fy = x - cx, y - cy
    ix, iy = cx.astype(np.int64).astype(np.uint32), cy.astype(np.int64).astype(np.uint32)
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    one = np.uint32(1)
    a = _corner(np, ix, iy, seed)
    b = _corner(np, ix, iy + one, seed)
    a = a + (_corner(np, ix + one, iy, seed) - a) * sx
    b = b + (_corner(np, ix + one, iy + one, seed) - b) * sx
    return a + (b - a) * sy


def _smooth(np, a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _spiral(np, P, a):
    return -P["twist"] * np.log(a + 0.06)


def _wobble(np, P, a, angle):
    x, y = a * np.cos(angle), a * np.sin(angle)
    return 1.6 * (_vnoise(np, x * 5 + 40, y * 5 + 40, P["seed"] + 3) - 0.5) + \
        0.8 * (_vnoise(np, x * 13 + 80, y * 13 + 80, P["seed"] + 4) - 0.5)


def _stars(np, ids, P):
    """star() of the kernel → positions (n × 3), kinds, luminosities."""
    tau = 2 * np.pi
    h = _pcg(np, ids + _pcg(np, np.full(1, P["seed"] + 77, np.uint32)))
    u = []
    for _ in range(7):
        u.append(_unit(np, h).astype(np.float64))
        h = _pcg(np, h)
    u0, u1, u2, u3, u4, u5, u6 = u
    pattern, core = P["time"] * 1.1, 0.32 * P["bulge"]
    is_gas = ids < P["gas"]
    is_core = ~is_gas & (u0 < core)
    is_young = ~is_gas & ~is_core & (u0 < core + (1 - core) * 0.45 * P["young"])
    kind = np.where(is_gas, np.where(u0 < 0.35, 3, 4), np.where(is_core, 0, np.where(is_young, 2, 1)))
    cp, sp = math.cos(pattern), math.sin(pattern)
    # bulge
    q = np.sqrt(u1) * 0.93
    r = 0.045 * q / (1 - q)
    c = 2 * u2 - 1
    s = np.sqrt(np.maximum(0, 1 - c * c))
    angle = tau * u3 + P["time"] * 0.25 / (r + 0.12)
    ex, ey = r * s * np.cos(angle) * (1 + 1.6 * P["bar"]), r * s * np.sin(angle) * (1 - 0.35 * P["bar"])
    p_core = np.stack([ex * cp - ey * sp, ex * sp + ey * cp, 0.7 * r * c], 1)
    lum_core = 0.5 + 0.5 * np.minimum((u4 + 1e-6) ** -0.5, 12)
    # disc
    bend = np.select([kind == 3, kind == 4, kind == 2], [min(0.97, P["strength"] * 1.12), P["strength"] * 0.85,
                                                        min(0.95, P["strength"] * 1.05)], P["strength"] * 0.72)
    g = _pcg(np, ids // np.uint32(48) + _pcg(np, np.full(1, P["seed"] + 991, np.uint32)))
    group = (kind == 2) & (u4 < 0.55)
    v = []
    for own in (u1, u2, u3):
        v.append(np.where(group, _unit(np, g), own))
        g = _pcg(np, g)
    a = -0.155 * np.log(np.maximum(v[0] * v[1], 1e-7))
    a = np.where(kind >= 2, 0.13 + a * 0.9, a) * (1 + 0.05 * (u5 - 0.5))
    angle = tau * v[2] + P["time"] * 0.55 / (a + 0.12)
    rel = angle - pattern
    phase = P["arms"] * (rel - _spiral(np, P, a)) + _wobble(np, P, a, rel)
    phase = phase - tau * np.floor(phase / tau)
    s = bend * _smooth(np, 0.05, 0.2, a)
    bent = phase - s * np.sin(phase)
    bent = bent - 0.75 * s * np.sin(bent)
    t = angle + (bent - phase) / P["arms"]
    spread = np.where(kind == 2, 0.011, 0.0)
    high = np.where((kind == 1) | (kind == 4), 1.0, 0.25) * P["thick"]
    z = 0.022 * high * np.log(np.maximum(u6, 1e-5)) * np.where(np.mod(u5 * 64, 1) < 0.5, 1, -1)
    x, y = a * np.cos(t), a * np.sin(t)
    if P["bar"] > 0:
        k = P["bar"] * (1 - _smooth(np, 0.1, 0.3, a))
        ex, ey = (x * cp + y * sp) * (1 + 0.7 * k), (y * cp - x * sp) * (1 - 0.6 * k)
        x, y = ex * cp - ey * sp, ex * sp + ey * cp
    p = np.stack([x + spread * (u5 + u6 - 1), y + spread * (u6 - u5), z], 1)
    edge = 1 - _smooth(np, 0.85, 1.35, a)
    lum = np.select([kind == 1, kind == 2, kind == 3],
                    [0.4 + 0.5 * np.minimum((u2 * 0.5 + u5 * 0.5 + 1e-6) ** -0.7, 6),
                     1.3 * np.minimum((np.mod(u5 * 977, 1) + 1e-5) ** -0.6, 28),
                     P["nebula"] * 0.75 * (0.2 + 2.5 * u4 ** 3)], P["haze"] * 1.1) * edge
    return np.where(is_core[:, None], p_core, p), kind, np.where(is_core, lum_core, lum)


def _dust_at(np, P, x, y, z):
    a = np.hypot(x, y)
    rel = np.arctan2(y, x) - P["time"] * 1.1
    phase = P["arms"] * (rel - _spiral(np, P, a)) + _wobble(np, P, a, rel) + 0.75
    lane = 0.12 + 1.5 * np.exp(3.5 * P["strength"] * (np.cos(phase) - 1))
    qx, qy = a * np.cos(rel), a * np.sin(rel)
    curl = 1 - np.abs(2 * _vnoise(np, qx * 11 + 20, qy * 11 + 20, P["seed"] + 9) - 1)
    fine = 1 - np.abs(2 * _vnoise(np, qx * 31 + 60, qy * 31 + 60, P["seed"] + 10) - 1)
    return lane * (0.25 + 1.5 * curl * curl * (0.4 + fine)) * _smooth(np, 0.03, 0.14, a) * np.exp(-a * 1.9) * \
        np.exp(-np.abs(z) / 0.011)


def _dust_between(np, p, ids, P):
    out = np.zeros(len(p))
    if P["dust"] <= 0 or not len(p):
        return out
    d = np.array([P["ex"], P["ey"], P["ez"]]) - p
    dz = np.where(np.abs(d[:, 2]) > 1e-5, d[:, 2], 1e-5)
    a, b = (-0.05 - p[:, 2]) / dz, (0.05 - p[:, 2]) / dz
    full = np.sqrt((d * d).sum(1))
    t0 = np.maximum(0, np.minimum(a, b))
    t1 = np.minimum(np.minimum(1, np.maximum(a, b)), t0 + 1.6 / np.maximum(full, 1e-5))
    ok = t1 > t0
    p, d, t0, step, full = p[ok], d[ok], t0[ok], (t1 - t0)[ok] / DUST_STEPS, full[ok]
    shift = _unit(np, _pcg(np, ids[ok] + np.uint32(5)))
    total = 0.0
    for k in range(DUST_STEPS):
        q = p + d * (t0 + (k + shift) * step)[:, None]
        total = total + _dust_at(np, P, q[:, 0], q[:, 1], q[:, 2])
    out[ok] = total * step * full * P["dust"] * 70
    return out


def _view(np, p, P):
    d = p - np.array([P["ex"], P["ey"], P["ez"]])
    far = d @ np.array([P["fx"], P["fy"], P["fz"]])
    k = P["focal"] / np.maximum(far, 1e-6)
    return (P["w"] * 0.5 + d @ np.array([P["rx"], P["ry"], P["rz"]]) * k,
            P["h"] * 0.5 - d @ np.array([P["ux"], P["uy"], P["uz"]]) * k, far)


REDDEN = (0.75, 1.1, 1.6)


def _add(np, acc, w, h, x, y, light):
    ok = (x >= 0) & (y >= 0) & (x < w) & (y < h)
    i = (y[ok] * w + x[ok]).astype(np.int64)
    for c in range(3):
        acc[:, c] += np.bincount(i, light[ok, c], w * h)


def _render_cpu(np, P, tone, w, h, lw, lh, near, wide, step, end):
    redden = np.array(REDDEN)
    # stars
    acc = np.zeros((w * h, 3))
    ids = np.arange(P["n"], dtype=np.uint32) + np.uint32(GAS)
    far_ids, ids = ids[:FAR], ids[FAR:]
    g = _pcg(np, far_ids + _pcg(np, np.full(1, P["seed"] + 4242, np.uint32)))
    c = 2.0 * _unit(np, g) - 1
    g = _pcg(np, g)
    t = 2 * np.pi * _unit(np, g)
    g = _pcg(np, g)
    s = np.sqrt(np.maximum(0, 1 - c * c))
    eye = np.array([P["ex"], P["ey"], P["ez"]])
    mix = _unit(np, _pcg(np, g))[:, None]
    p = [eye + 100 * np.stack([s * np.cos(t), s * np.sin(t), c], 1)]
    light = [(tone[0] * (1 - mix) + tone[2] * mix) * (250 * (_unit(np, g)[:, None] + 1e-4) ** -0.5)]
    q, kind, lum = _stars(np, ids, P)
    x, y, far = _view(np, q, P)
    ok = (far >= 0.0005) & (x >= -9) & (y >= -9) & (x <= w + 9) & (y <= h + 9)
    q, kind, lum, far, ids = q[ok], kind[ok], lum[ok], far[ok], ids[ok]
    dim = np.exp(-_dust_between(np, q, ids, P)[:, None] * redden)
    p.append(q)
    light.append(tone[kind] * (lum * P["flux"] / np.maximum(far * far, 0.0004))[:, None] * dim)
    p, light = np.concatenate(p), np.concatenate(light)
    x, y, far = _view(np, p, P)
    ok = far >= 0.0005
    x, y, far, light = x[ok], y[ok], far[ok], light[ok]
    size = np.clip(0.0011 * P["focal"] / far - 0.6, 0, 6)
    big = size > 0.35
    bx, by = np.floor(x - 0.5), np.floor(y - 0.5)
    fx, fy = x - 0.5 - bx, y - 0.5 - by
    for ox in (0, 1):
        for oy in (0, 1):
            k = (fx if ox else 1 - fx) * (fy if oy else 1 - fy) * ~big
            _add(np, acc, w, h, bx + ox, by + oy, light * k[:, None])
    if big.any():
        px, py, sz, li = x[big] - 0.5, y[big] - 0.5, size[big], light[big]
        mx, my = np.floor(px + 0.5), np.floor(py + 0.5)
        reach = np.ceil(sz + 0.5)
        spots = [(i, j, np.exp(-((mx + i - px) ** 2 + (my + j - py) ** 2) / (0.35 * sz * sz + 0.2)) *
                  (reach >= max(abs(i), abs(j)))) for i in range(-7, 8) for j in range(-7, 8)]
        total = sum(k for _, _, k in spots)
        for i, j, k in spots:
            _add(np, acc, w, h, mx + i, my + j, li * (k / total)[:, None])
    power = light.max(1) if len(light) else np.zeros(0)
    hot = power > 9000
    if P["spikes"] > 0 and hot.any():
        mx, my, li = np.floor(x[hot]), np.floor(y[hot]), light[hot] * 0.05
        long = np.floor(np.minimum(60, P["spikes"] * 5 * np.log2(power[hot] / 9000) * h / 800 + 2))
        for k in range(1, int(long.max()) + 1):
            fade = np.where(k <= long, 1 - k / (long + 1), 0)[:, None] ** 2
            for ox, oy in ((k, 0), (-k, 0), (0, k), (0, -k)):
                _add(np, acc, w, h, mx + ox, my + oy, li * fade)
    # clouds
    gas = np.zeros((lw * lh, 3))
    ids = np.arange(GAS, dtype=np.uint32)
    q, kind, lum = _stars(np, ids, P)
    x, y, far = _view(np, q, P)
    ok = (far >= 0.01) & (lum > 0)
    q, kind, lum, x, y, far, ids = q[ok], kind[ok], lum[ok], x[ok] / LOW - 0.5, y[ok] / LOW - 0.5, far[ok], ids[ok]
    size = np.where(kind == 3, 0.007 + 0.012 * _unit(np, _pcg(np, ids + np.uint32(9))), 0.05) * P["focal"] / (far * LOW)
    r = np.clip(size, 1, REACH)
    ok = (x >= -r) & (y >= -r) & (x <= lw + r) & (y <= lh + r)
    q, kind, lum, x, y, far, ids, size, r = (v[ok] for v in (q, kind, lum, x, y, far, ids, size, r))
    if len(ids):
        color = np.where((kind == 3)[:, None], tone[3], (tone[1] + tone[2]) / 2)
        color = color * np.exp(-0.6 * _dust_between(np, q, ids, P)[:, None] * redden)
        color *= (lum * P["gasflux"] / (far * far) * np.minimum(1, REACH ** 2 / size ** 2) * _smooth(np, 0.02, 0.15, far)
                  * 1.273 / (r * r))[:, None]
        mx, my = np.floor(x + 0.5), np.floor(y + 0.5)
        top = int(math.ceil(r.max())) + 1
        for i in range(-top, top + 1):
            for j in range(-top, top + 1):
                k = np.maximum(0, 1 - ((mx + i - x) ** 2 + (my + j - y) ** 2) / (r * r))
                use = k > 0
                if use.any():
                    _add(np, gas, lw, lh, mx[use] + i, my[use] + j, color[use] * (k[use] ** 3)[:, None])
    # bloom, exposure, tone curve
    acc, gas = (acc / UNIT).reshape(h, w, 3), (gas / UNIT).reshape(lh, lw, 3)
    pad = np.zeros((lh * LOW, lw * LOW, 3))
    pad[:h, :w] = acc
    full = np.zeros((lh * LOW, lw * LOW))
    full[:h, :w] = 1
    small = pad.reshape(lh, LOW, lw, LOW, 3).sum((1, 3)) / full.reshape(lh, LOW, lw, LOW).sum((1, 3))[..., None] + gas

    def blur(v, sigma):
        r = math.ceil(2.5 * sigma)
        kernel = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
        kernel /= kernel.sum()
        for axis in (1, 0):
            grown = np.pad(v, [(r, r) if k == axis else (0, 0) for k in range(3)])
            n = v.shape[axis]
            v = sum(kernel[i] * np.take(grown, range(i, i + n), axis) for i in range(2 * r + 1))
        return v
    two = blur(small, near)
    big = blur(two, wide)
    level = (two.reshape(-1, 3) @ np.array([0.3, 0.5, 0.2]))[::step]
    meter = (level.sum() + 1e-6) / ((level * level).sum() + 1e-9)
    low = gas + end["bloom"] * (0.10 * two + 0.10 * big)
    px, py = (np.arange(w) + 0.5) / LOW - 0.5, (np.arange(h) + 0.5) / LOW - 0.5
    bx, by = np.floor(px).astype(int), np.floor(py).astype(int)
    fx, fy = (px - bx)[None, :, None], (py - by)[:, None, None]

    def at(oy, ox):
        return low[np.clip(by + oy, 0, lh - 1)][:, np.clip(bx + ox, 0, lw - 1)]
    c = acc + (at(0, 0) * (1 - fx) + at(0, 1) * fx) * (1 - fy) + (at(1, 0) * (1 - fx) + at(1, 1) * fx) * fy
    c *= end["exposure"] * (1.7 * meter if end["adapt"] else 1.0)
    if end["film"] > 0:
        dx, dy = ((np.arange(w) + 0.5) / w * 2 - 1)[None, :], ((np.arange(h) + 0.5) / h * 2 - 1)[:, None]
        c *= np.maximum(0, 1 - 0.38 * end["film"] * (dx * dx + dy * dy))[..., None]
    c = 1 - np.exp(-c / (1 + 0.18 * c.max(2, keepdims=True)))
    if end["film"] > 0:
        c += (end["film"] * 0.05 * (_unit(np, _pcg(np, np.arange(w * h, dtype=np.uint32) + np.uint32(11))) - 0.5)).reshape(h, w, 1)
    c = c + np.array([end["bg_r"], end["bg_g"], end["bg_b"]]) * (1 - c)
    px = np.concatenate([c, np.ones((h, w, 1))], 2).reshape(-1, 4)
    return _straight(np, np.clip(px * 255 + 0.5, 0, 255).astype(np.uint8))
