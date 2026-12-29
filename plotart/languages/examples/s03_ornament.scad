// OpenSCAD: Flaches Ornament, zum Lasern oder Plotten
// Ohne linear_extrude bleibt die Form zweidimensional. „SVG speichern“ im Bereich Export, „Nach plotart“ für mehr.
strahlen = 12;        // [5:36]
ringe = 4;            // [1:7]
lochgroesse = 5;      // [1:0.5:9]
$fn = 48;             // [6:96]

difference() {
  union() {
    circle(r = 14 + ringe * 14);
    for (i = [0:strahlen - 1]) rotate((i + 0.5) * 360 / strahlen) translate([14 + ringe * 14, 0]) circle(r = 9);
  }
  circle(r = 9);
  for (k = [1:ringe], i = [0:strahlen - 1])
    rotate((i + (k % 2) / 2) * 360 / strahlen) translate([5 + k * 14, 0])
      scale([1, 0.45 + 0.17 * k]) circle(r = lochgroesse);
}
