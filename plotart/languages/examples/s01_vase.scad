// OpenSCAD: Gedrehte Vase für den 3D-Druck
// Jede Zahl oben ist ein Regler. „STL speichern“ (Bereich Export) liefert die Datei für den Slicer.
hoehe = 90;          // [30:200]
radius = 24;         // [12:60]
bauch = 0.35;        // [0:0.05:1]
rippen = 9;          // [3:24]
tiefe = 3;           // [0:0.5:10]
drehung = 70;        // [-180:5:180]
wand = 1.6;          // [0.8:0.2:4]
/* [Hidden] */
stufen = 36;

// Umriss mit Rippen als Vieleck
function umriss(r) = [for (a = [0:3:357]) let (q = r + tiefe * (0.5 + 0.5 * cos(a * rippen))) [q * cos(a), q * sin(a)]];
function dicke(z) = 1 + bauch * sin(180 * pow(z, 0.8)) - 0.15 * z;

module koerper(r, ab) {
  for (i = [ab:stufen - 1])
    translate([0, 0, i * hoehe / stufen]) rotate(drehung * i / stufen)
      linear_extrude(height = hoehe / stufen + 0.01, twist = -drehung / stufen, scale = dicke((i + 1) / stufen) / dicke(i / stufen))
        polygon(umriss(r) * dicke(i / stufen));
}

difference() {
  koerper(radius, 0);
  translate([0, 0, 0.02]) koerper(radius - wand, 1);
}
