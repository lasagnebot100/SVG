// Hydra: Rückkopplung, das Bild malt über sich selbst
// src(o0) liest das vorige Bild wieder ein, leicht vergrößert und verschoben. So entstehen Schlieren, wie wenn
// eine Kamera auf den eigenen Bildschirm schaut. Die Maus lenkt die Form.
setResolution(1280, 800)

src(o0)
  .scale(() => plotart.param("Sog", 1.012, 0.97, 1.05, 0.001))
  .modulate(noise(3, 0.15), () => plotart.param("Wirbel", 0.006, 0, 0.03, 0.001))
  .color(0.985, 0.975, 0.99)
  .layer(
    shape(() => plotart.param("Ecken", 4, 3, 9), 0.18, 0.01)
      .color(1, 0.55, 0.2).hue(() => time * 0.05)
      .rotate(() => time * 0.4)
      .scrollX(() => 0.28 * Math.sin(time * 0.7) + mouse.x * 0.0001)
      .scrollY(() => 0.22 * Math.cos(time * 0.9))
      .luma(0.1))
  .out(o0)
