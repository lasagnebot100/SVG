/* plotart – Spielfiguren für p5.js: Figuren mit Physik, Gruppen, Tastatur, Ebenen aus Zeichen, Punktgrafik, Kamera.
   Eigener Code. Die Physik rechnet Matter.js (MIT, https://brm.io/matter-js/). Wird geladen, sobald eine Skizze
   createFigure(), createGroup(), createLevel() oder pixelArt() verwendet; gezeichnet wird nach draw() von selbst. */
(() => {
  const { Engine, Bodies, Body, Composite, Events, Vector } = Matter;
  const engine = Engine.create(), figures = [], STEP = 1000 / 60;
  let autoDraw = true, drawnByHand = false;
  const world = {
    gravity: 1,                    // 0 = Draufsicht ohne Schwerkraft
    physics: true,
    camera: { x: null, y: null, zoom: 1 },
    get figures() { return figures.slice(); },
    clear() { for (const f of figures.slice()) f.remove(); },
  };

  // ---------------------------------------------------------------- Tastatur
  const NAMES = { links: "arrowleft", left: "arrowleft", rechts: "arrowright", right: "arrowright", oben: "arrowup", up: "arrowup", unten: "arrowdown", down: "arrowdown", leertaste: " ", space: " ", enter: "enter" };
  const held = new Set(), fresh = new Set(), waiting = new Set(), code = (k) => NAMES[String(k).toLowerCase()] || String(k).toLowerCase();
  addEventListener("keydown", (e) => { const k = e.key.toLowerCase(); if (!e.repeat) waiting.add(k); held.add(k); if (k.startsWith("arrow") || k === " ") e.preventDefault(); });
  addEventListener("keyup", (e) => held.delete(e.key.toLowerCase()));
  addEventListener("blur", () => held.clear());
  const keys = { down: (...n) => n.some(k => held.has(code(k))), pressed: (...n) => n.some(k => fresh.has(code(k))) };

  // ---------------------------------------------------------------- Figur
  class Figure {
    constructor(x, y, w, h, options) {
      if (typeof h === "object") { options = h; h = undefined; }
      const o = Object.assign({ shape: h === undefined ? "circle" : "box", physics: "dynamic", bounce: 0.1, friction: 0.1, turns: true, density: 0.001, air: 0.01 }, options);
      Object.assign(this, { w, h: h ?? w, shape: o.shape, color: o.color ?? null, image: o.image ?? null, frames: o.frames ?? null, frameTime: o.frameTime ?? 8,
        visible: true, mirror: false, layer: o.layer ?? 0, label: o.label ?? "", data: {}, groups: new Set(), alive: true, touching: new Set(), draw: o.draw ?? null });
      const settings = { restitution: o.bounce, friction: o.friction, frictionAir: o.air, density: o.density, isStatic: o.physics === "static" || o.physics === "none", isSensor: o.physics === "none" || !!o.sensor,
        chamfer: null, slop: 0.02 };
      if (o.shape === "circle") this.body = Bodies.circle(x, y, w / 2, settings);
      else if (o.shape === "box") this.body = Bodies.rectangle(x, y, w, this.h, settings);
      else if (Array.isArray(o.shape)) this.body = Bodies.fromVertices(x, y, [o.shape.map(([a, b]) => ({ x: a, y: b }))], settings);
      else throw new Error(`createFigure(): shape ist "box", "circle" oder eine Liste von Punkten, nicht ${JSON.stringify(o.shape)}`);
      if (!this.body) throw new Error("createFigure(): Aus diesen Punkten entsteht keine Form (die Reihenfolge muss einen Umriss ergeben)");
      this.kind = o.physics;
      if (!o.turns) Body.setInertia(this.body, Infinity);
      this.body.figure = this; for (const p of this.body.parts) p.figure = this;
      Composite.add(engine.world, this.body); figures.push(this);
    }
    get x() { return this.body.position.x; } set x(v) { this.moveTo(v, this.y); }
    get y() { return this.body.position.y; } set y(v) { this.moveTo(this.x, v); }
    get angle() { return this.body.angle; } set angle(v) { Body.setAngle(this.body, v); }
    get vx() { return this.kind === "dynamic" ? this.body.velocity.x : this._vx || 0; } set vx(v) { this._speed(v, this.vy); }
    get vy() { return this.kind === "dynamic" ? this.body.velocity.y : this._vy || 0; } set vy(v) { this._speed(this.vx, v); }
    get speed() { return Math.hypot(this.vx, this.vy); }
    set turnSpeed(v) { Body.setAngularVelocity(this.body, v); } get turnSpeed() { return this.body.angularVelocity; }
    _speed(x, y) { if (this.kind === "dynamic") Body.setVelocity(this.body, { x, y }); else { this._vx = x; this._vy = y; } }   // feste Figuren gleiten
    moveTo(x, y) { Body.setPosition(this.body, { x, y }); return this; }
    moveTowards(x, y, speed) { const dx = x - this.x, dy = y - this.y, d = Math.hypot(dx, dy); this._speed(d > speed ? dx / d * speed : dx, d > speed ? dy / d * speed : dy); return this; }
    push(fx, fy) { Body.applyForce(this.body, this.body.position, { x: fx * this.body.mass * 0.001, y: fy * this.body.mass * 0.001 }); return this; }
    /** Berührt die Figur eine andere Figur oder eine aus der Gruppe? Liefert sie oder null. */
    touches(other) { for (const f of this.touching) if (f.alive && (f === other || (other instanceof Group && f.groups.has(other)))) return f; return null; }
    /** Steht die Figur auf etwas? (für Sprünge) */
    get onGround() {
      for (const p of engine.pairs.list) {
        if (!p.isActive || p.isSensor) continue;
        const a = p.bodyA.figure, b = p.bodyB.figure;
        if (a !== this && b !== this) continue;
        const other = a === this ? b : a, n = p.collision.normal;
        if (other && Math.abs(n.y) > 0.5 && p.collision.supports.slice(0, p.collision.supportCount ?? 2).some(s => s && s.y > this.y)) return true;
      }
      return false;
    }
    remove() { if (!this.alive) return; this.alive = false; Composite.remove(engine.world, this.body); figures.splice(figures.indexOf(this), 1); for (const g of this.groups) g.delete(this); }
    show() {
      push(); translate(this.x, this.y); rotate(this.angle); if (this.mirror) scale(-1, 1);
      const img = this.frames && this.frames.length ? this.frames[Math.floor(frameCount / this.frameTime) % this.frames.length] : this.image;
      if (this.draw) this.draw(this);
      else if (img) { imageMode(CENTER); image(img, 0, 0, this.w, this.h); }
      else {
        if (this.color) { fill(this.color); noStroke(); }
        rectMode(CENTER);
        if (this.shape === "circle") circle(0, 0, this.w);
        else if (this.shape === "box") rect(0, 0, this.w, this.h);
        else { rotate(-this.angle); beginShape(); for (const v of this.body.vertices) vertex(v.x - this.x, v.y - this.y); endShape(CLOSE); }
      }
      pop();
    }
  }

  class Group extends Set {
    add(f) { super.add(f); f.groups.add(this); return this; }
    /** Neue Figur in dieser Gruppe; Vorgaben aus createGroup({...}) gelten mit. */
    create(x, y, w, h, options) {
      if (typeof h === "object") { options = h; h = undefined; }
      const f = new Figure(x, y, w, h, { ...this.defaults, ...options }); this.add(f); return f;
    }
    get list() { return [...this]; }
    removeAll() { for (const f of this.list) f.remove(); }
  }

  // ---------------------------------------------------------------- Ebenen und Punktgrafik aus Zeichen
  /** createLevel(["....", "####"], { "#": (x, y, s) => wand.create(x, y, s, s) }, 40) */
  function createLevel(rows, tiles, size = 40, x0 = 0, y0 = 0) {
    rows.forEach((row, j) => [...row].forEach((c, i) => {
      const make = tiles[c];
      if (make) { const f = make(x0 + (i + 0.5) * size, y0 + (j + 0.5) * size, size); if (f instanceof Figure && f.kind === "static") f.tile = true; }
    }));
    return { width: Math.max(...rows.map(r => r.length)) * size, height: rows.length * size };
  }
  /** pixelArt(["..r..", ".rrr."], { r: "crimson" }, 8): Bild aus Zeichen, jedes Zeichen ein Farbfeld */
  function pixelArt(rows, colors, size = 8) {
    const w = Math.max(...rows.map(r => r.length)), g = createImage(w * size, rows.length * size);
    g.loadPixels();
    rows.forEach((row, j) => [...row].forEach((c, i) => {
      if (!(c in colors)) return;
      const col = color(colors[c]).levels;
      for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) g.pixels.set(col, 4 * ((j * size + y) * g.width + i * size + x));
    }));
    g.updatePixels();
    return g;
  }

  // ---------------------------------------------------------------- jedes Bild: rechnen, dann zeichnen
  Events.on(engine, "collisionStart", (e) => { for (const p of e.pairs) { const a = p.bodyA.figure, b = p.bodyB.figure; if (!a || !b) continue; a.touching.add(b); b.touching.add(a); a.onTouch?.(b); if (a.alive && b.alive) b.onTouch?.(a); } });
  Events.on(engine, "collisionEnd", (e) => { for (const p of e.pairs) { const a = p.bodyA.figure, b = p.bodyB.figure; if (a && b) { a.touching.delete(b); b.touching.delete(a); } } });
  function step() {
    fresh.clear(); for (const k of waiting) fresh.add(k); waiting.clear();
    if (!world.physics) return;
    engine.gravity.y = world.gravity;
    for (const f of figures) if (f.kind !== "dynamic" && (f._vx || f._vy)) {
      Body.setPosition(f.body, { x: f.x + (f._vx || 0), y: f.y + (f._vy || 0) }); Body.setVelocity(f.body, { x: f._vx || 0, y: f._vy || 0 });
    }
    Engine.update(engine, STEP);
  }
  function drawFigures() {
    drawnByHand = true;
    const c = world.camera; push();
    if (c.x !== null || c.y !== null || c.zoom !== 1) { translate(width / 2, height / 2); scale(c.zoom); translate(-(c.x ?? width / 2), -(c.y ?? height / 2)); }
    for (const f of [...figures].sort((a, b) => a.layer - b.layer)) if (f.visible) f.show();
    pop();
  }
  p5.prototype.registerMethod("pre", function () { if (this === window || this._isGlobal) { drawnByHand = false; step(); } });
  p5.prototype.registerMethod("post", function () { if (this._isGlobal && autoDraw && !drawnByHand && figures.length) drawFigures(); });

  Object.assign(window, {
    world, keys, Figure, drawFigures, createLevel, pixelArt,
    createFigure: (...a) => new Figure(...a),
    createGroup: (defaults = {}) => { const g = new Group(); g.defaults = defaults; return g; },
  });
})();
