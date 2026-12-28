// Zufall mit Seed, damit jede Variante wiederholbar ist (Math.random() kann das nicht)

/** Zufallszahlen 0 … 1 (mulberry32). */
export function createRandom(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Weiches 2D-Noise 0 … 1 aus zwei Oktaven. */
export function createNoise(seed) {
  const random = createRandom(seed);
  const table = Float32Array.from({ length: 65536 }, random);
  const at = (x, y) => table[((y & 255) << 8) | (x & 255)];
  const smooth = (t) => t * t * (3 - 2 * t);
  const layer = (x, y) => {
    const x0 = Math.floor(x), y0 = Math.floor(y), u = smooth(x - x0), v = smooth(y - y0);
    const top = at(x0, y0) * (1 - u) + at(x0 + 1, y0) * u;
    const bottom = at(x0, y0 + 1) * (1 - u) + at(x0 + 1, y0 + 1) * u;
    return top * (1 - v) + bottom * v;
  };
  return (x, y) => layer(x, y) * 0.72 + layer(x * 2.3 + 31, y * 2.3 + 17) * 0.28;
}
