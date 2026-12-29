// TypeScript: Zyklischer Automat
// Jede Zelle hat eine Stufe. Sie steigt um eins, sobald genug Nachbarn schon auf der nächsten Stufe sind.
// Aus reinem Zufall wachsen so Wirbel. Klick streut an der Maus neuen Zufall ein.
type Farbe = readonly [number, number, number];

class Automat {
  zellen: Uint8Array;
  private naechste: Uint8Array;

  constructor(readonly spalten: number, readonly zeilen: number, readonly stufen: number) {
    this.zellen = Uint8Array.from({ length: spalten * zeilen }, () => floor(random(stufen)));
    this.naechste = new Uint8Array(this.zellen.length);
  }

  schritt(schwelle: number): void {
    const { spalten: w, zeilen: h, stufen, zellen, naechste } = this;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const ziel = (zellen[y * w + x] + 1) % stufen;
      let n = 0;
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++)
        if (zellen[((y + dy + h) % h) * w + (x + dx + w) % w] === ziel) n++;
      naechste[y * w + x] = n >= schwelle ? ziel : zellen[y * w + x];
    }
    [this.zellen, this.naechste] = [naechste, zellen];
  }

  streuen(mx: number, my: number, radius: number): void {
    for (let y = my - radius; y <= my + radius; y++) for (let x = mx - radius; x <= mx + radius; x++)
      if (x >= 0 && y >= 0 && x < this.spalten && y < this.zeilen) this.zellen[y * this.spalten + x] = floor(random(this.stufen));
  }
}

const PALETTEN: Record<string, Farbe[]> = {
  Glut: [[20, 16, 38], [122, 28, 70], [226, 74, 51], [250, 178, 72], [255, 244, 214]],
  Moos: [[18, 32, 36], [34, 78, 74], [106, 143, 108], [202, 205, 160], [246, 243, 236]],
  Tinte: [[246, 243, 236], [170, 188, 214], [31, 95, 191], [18, 30, 70], [120, 60, 130]],
};
let automat: Automat;
let bild: p5.Image;

function setup(): void {
  createCanvas(800, 800);
  noSmooth();
  automat = new Automat(200, 200, plotart.param("Stufen", 14, 3, 24));
  bild = createImage(200, 200);
}

function draw(): void {
  const palette = PALETTEN[plotart.param("Palette", "Glut", ["Glut", "Moos", "Tinte"])];
  if (mouseIsPressed) automat.streuen(floor(mouseX / 4), floor(mouseY / 4), 12);
  automat.schritt(plotart.param("Schwelle", 1, 1, 4));
  bild.loadPixels();
  automat.zellen.forEach((stufe, i) => {
    const f = (stufe / automat.stufen) * palette.length, a = palette[floor(f)], b = palette[(floor(f) + 1) % palette.length];
    for (let k = 0; k < 3; k++) bild.pixels[4 * i + k] = lerp(a[k], b[k], f % 1);
    bild.pixels[4 * i + 3] = 255;
  });
  bild.updatePixels();
  image(bild, 0, 0, width, height);
}
