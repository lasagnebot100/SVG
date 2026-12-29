// p5.js: Kreise mit Pinsel, Schraffur und Aquarell
// Die Striche kommen von p5.brush. Diese Erweiterung zeichnet nur in der Betriebsart WEBGL, deshalb die Verschiebung
// des Nullpunkts nach links oben.
function setup() {
  createCanvas(900, 900, WEBGL);
  brush.load();
  background("#f7f3ea");
  translate(-width / 2, -height / 2);
  const farben = ["#1f5fbf", "#e4572e", "#2c7a3d", "#7a4fa3", "#d9a404"];
  const n = plotart.param("Kreise", 9, 1, 25);
  for (let i = 0; i < n; i++) {
    const x = random(180, 720), y = random(180, 720), r = random(50, 150), f = random(farben);
    brush.noFill(); brush.noHatch();
    if (random() < 0.5) { brush.fill(f, 70); brush.bleed(0.2); }
    else { brush.setHatch("HB", f, 1); brush.hatch(random(5, 11), random(0, 180)); }
    brush.set("2B", "#1f2226", 1.2);
    brush.circle(x, y, r, true);
  }
  noLoop();
}
