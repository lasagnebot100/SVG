// Processing: Zellen mit der Bibliothek toxiclibs
// Fehlt die Bibliothek, bietet das Studio sie an. Mehr davon: Bereich „Bibliotheken“ rechts.
import toxi.geom.*;
import toxi.geom.mesh2d.*;
import toxi.processing.*;

Voronoi zellen = new Voronoi();
ToxiclibsSupport stift;

void setup() {
  size(700, 700);
  stift = new ToxiclibsSupport(this);
  colorMode(HSB, 360, 100, 100);
  for (int i = 0; i < 220; i++) {
    float w = random(TWO_PI), r = 300 * sqrt(random(1));
    zellen.addPoint(new Vec2D(width / 2 + r * cos(w), height / 2 + r * sin(w)));
  }
  background(42, 6, 97);
  noStroke();
  SutherlandHodgemanClipper schere = new SutherlandHodgemanClipper(new Rect(30, 30, 640, 640));
  for (Polygon2D p : zellen.getRegions()) {
    Polygon2D form = schere.clipPolygon(p);
    Vec2D m = form.getCentroid();
    fill((200 + m.distanceTo(new Vec2D(350, 350)) * 0.35) % 360, 62, 88);
    stift.polygon2D(form.offsetShape(-2.5));
  }
}
