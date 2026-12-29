// p5.js: Klangscheiben, jede Berührung ist ein Ton
// Ins Bild klicken schaltet den Ton ein. Die Kugeln fallen mit Matter.js, p5.sound spielt beim Aufprall eine
// Tonleiter: große Scheiben tief, kleine hoch.
const { Engine, Bodies, Composite, Events } = Matter;
let motor, kugeln = [], scheiben = [], stimme = null;
const LEITER = [0, 3, 5, 7, 10];

function setup() {
  createCanvas(800, 800);
  motor = Engine.create();
  const n = plotart.param("Scheiben", 11, 4, 24);
  for (let i = 0; i < n; i++) {
    const r = random(22, 70);
    const s = Bodies.circle(random(90, 710), random(220, 740), r, { isStatic: true, restitution: 1 });
    s.farbe = color(`hsl(${floor(map(r, 22, 70, 40, 220))}, 70%, 55%)`); s.glanz = 0; s.r = r;
    scheiben.push(s);
  }
  Composite.add(motor.world, scheiben);
  Events.on(motor, "collisionStart", (e) => {
    for (const paar of e.pairs) for (const s of [paar.bodyA, paar.bodyB]) if (s.farbe && s.glanz < 0.6) { s.glanz = 1; klingen(s.r); }
  });
}

function klingen(r) {
  if (!stimme) return;
  const stufe = floor(map(r, 70, 22, 0, 15));
  stimme.play(midiToFreq(45 + 12 * floor(stufe / 5) + LEITER[stufe % 5]), 0.25, 0, 0.12);
}

function mousePressed() {
  if (stimme) return;
  userStartAudio();
  stimme = new p5.PolySynth();
}

function draw() {
  background(22, 24, 34);
  if (frameCount % plotart.param("Abstand der Kugeln", 25, 5, 90) === 1) {
    const k = Bodies.circle(random(80, 720), -20, 9, { restitution: 0.85, friction: 0 });
    kugeln.push(k); Composite.add(motor.world, k);
  }
  Engine.update(motor, 1000 / 60);
  for (const s of scheiben) {
    noStroke(); fill(lerpColor(s.farbe, color(255), s.glanz * 0.7));
    circle(s.position.x, s.position.y, s.r * 2 * (1 + s.glanz * 0.08)); s.glanz *= 0.92;
  }
  fill(255);
  for (const k of kugeln) circle(k.position.x, k.position.y, 18);
  kugeln = kugeln.filter((k) => { const da = k.position.y < 850; if (!da) Composite.remove(motor.world, k); return da; });
  if (!stimme) { fill(255, 170); textAlign(CENTER); textSize(18); text("Klick: Ton einschalten", width / 2, 40); }
}
