// TypeScript: Faltenwurf aus Linien
// Zeichnet mit p5.js. interface und Typen beschreiben, was eine Falte ist; ein Tippfehler wie „falte.brite“
// fällt sofort auf. Wo sich die Linien drängen, wird der Stoff dunkel.
interface Falte {
  mitte: number;      // Lage quer zur Falte
  breite: number;
  hub: number;        // wie weit sie die Linien schiebt
  neigung: number;
}

const falten: Falte[] = [];

function setup(): void {
  createCanvas(900, 1200);
  const anzahl: number = plotart.param("Falten", 9, 1, 20);
  for (let i = 0; i < anzahl; i++) {
    falten.push({ mitte: random(-300, 1100), breite: random(40, 150), hub: random(-60, 60), neigung: random(0.25, 0.55) });
  }
  noLoop();
}

/** Verschiebung einer Linie an der Stelle (x, y) */
function schub(x: number, y: number): number {
  let summe = 26 * (noise(x * 0.002, y * 0.006) - 0.5);
  for (const f of falten) {
    const d = (x + (y - 600) * f.neigung - f.mitte) / f.breite;
    summe += f.hub * Math.exp(-d * d);
  }
  return summe;
}

function draw(): void {
  const linien: number = plotart.param("Linien", 150, 20, 300);
  const staerke: number = plotart.param("Falten-Stärke", 1, 0, 2);
  background("#f4f1ec");
  noFill();
  stroke(plotart.param("Farbe", "#1f4a4a"));
  strokeWeight(plotart.param("Strichstärke", 0.9, 0.2, 3, 0.1));
  for (let i = 0; i < linien; i++) {
    const x = map(i, 0, linien - 1, 200, 700);
    beginShape();
    for (let y = 130; y <= 1070; y += 6) vertex(x + staerke * schub(x, y), y);
    endShape();
  }
}
