// OpenSCAD: Zwei Zahnräder, die ineinandergreifen
// $t läuft von 0 bis 1: Kommt es im Code vor, rechnet das Studio eine Animation (Anzahl der Bilder oben im Editor).
zaehne = 14;           // [8:30]
zaehne_2 = 21;         // [8:40]
modul = 4;             // [2:8]
staerke = 8;           // [3:20]
speichen = 5;          // [3:8]

module zahnrad(n) {
  r = n * modul / 2;
  difference() {
    linear_extrude(height = staerke, convexity = 6) difference() {
      union() {
        circle(r = r - modul * 0.9, $fn = 90);
        for (i = [0:n - 1]) rotate(i * 360 / n)
          polygon([[r - modul * 1.2, -modul * 0.95], [r + modul * 0.85, -modul * 0.38], [r + modul * 0.85, modul * 0.38], [r - modul * 1.2, modul * 0.95]]);
      }
      circle(d = modul * 2, $fn = 40);
      for (i = [0:speichen - 1]) rotate(i * 360 / speichen) translate([r * 0.55, 0]) circle(r = r * 0.2, $fn = 40);
    }
  }
}

// eine Zahnteilung weiter sieht alles aus wie am Anfang: endlose Schleife
abstand = (zaehne + zaehne_2) * modul / 2;
color("#e4572e") rotate(360 / zaehne * $t) zahnrad(zaehne);
color("#2e86ab") translate([abstand, 0, 0]) rotate(180 + 180 / zaehne_2 - 360 / zaehne_2 * $t) zahnrad(zaehne_2);
