// p5.js: Kleines Hüpfspiel mit Spielfiguren
// Ins Bild klicken, dann mit den Pfeiltasten laufen und springen. createFigure(), createLevel() und pixelArt()
// gehören zu den Spielfiguren von plotart, die Physik rechnet Matter.js.
let held, muenzen, wand, punkte = 0, start;

const PLAN = [
  "................................",
  "..........o.o...................",
  ".........#####........o.........",
  "....o...............#####....o..",
  "...###.......o.............####.",
  ".............##..............o..",
  ".......##............o.o........",
  "..................##########....",
  "..s....o..o.....................",
  "################..##############",
];
const FELD = 50;

function setup() {
  createCanvas(900, 500);
  const bild = pixelArt([
    "..rrrr..",
    ".rrrrrr.",
    ".rwkrwk.",
    ".rrrrrr.",
    "..rrrr..",
    ".bbbbbb.",
    "..b..b..",
    "..k..k.."], { r: "#e4572e", w: "white", k: "#1f2226", b: "#2e86ab" }, 5);
  wand = createGroup({ physics: "static", color: "#3d405b", friction: 0 });
  muenzen = createGroup({ physics: "none", color: "#f2b632" });
  createLevel(PLAN, {
    "#": (x, y, s) => wand.create(x, y, s, s),
    "o": (x, y, s) => muenzen.create(x, y, s * 0.45),
    "s": (x, y) => { start = [x, y]; held = createFigure(x, y, 34, 40, { image: bild, turns: false, friction: 0, bounce: 0 }); return held; },
  }, FELD);
  world.gravity = 1.6;
}

function draw() {
  background("#f4f1de");
  const tempo = plotart.param("Tempo", 5, 1, 12), sprung = plotart.param("Sprungkraft", 17, 8, 26);
  held.vx = keys.down("right", "d") ? tempo : keys.down("left", "a") ? -tempo : held.vx * 0.8;
  if (held.vx) held.mirror = held.vx < 0;
  if (keys.pressed("up", "space", "w") && held.onGround) held.vy = -sprung;
  const m = held.touches(muenzen);
  if (m) { m.remove(); punkte++; }
  if (held.y > 700) { held.moveTo(...start); held.vx = held.vy = 0; }
  world.camera.x = constrain(held.x, 450, PLAN[0].length * FELD - 450);
  drawFigures();
  fill("#3d405b"); noStroke(); textSize(22);
  text(muenzen.size ? `Münzen: ${punkte}` : "Alle Münzen gefunden!", 20, 34);
}
