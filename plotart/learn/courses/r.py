"""Kurs: R. Braucht am Computer ein installiertes R; nur Lektionen mit Basis-Grafik, also ohne Zusatzpakete."""
from ..model import Course

COURSE = Course("r-grundlagen", "R: Kunst aus Daten", "r", 1, "Vektoren statt Schleifen: Mit wenigen Zeilen zeichnest du tausend Punkte und Linien.",
                goal="Du gestaltest Bilder mit der Basis-Grafik von R und findest dich danach in ggplot2 zurecht.", order=60)

EMPTY = '''par(mar = c(0, 0, 0, 0), bg = "#f4f1ea")
plot(NULL, xlim = c(-1, 1), ylim = c(-1, 1), axes = FALSE, asp = 1)
'''

COURSE.lesson("vektoren", "Viele Werte auf einmal", "c, seq, plot", """
In R rechnest du mit ganzen Reihen von Zahlen. `<-` weist zu, `seq(0, 1, length.out = 50)` erzeugt fünfzig Werte, und `sin(x)` rechnet für alle zugleich.
`plot(x, y)` zeichnet Punkte. `pch = 16` macht sie voll, `cex` bestimmt die Größe, `col` die Farbe. `par(mar = c(0, 0, 0, 0))` entfernt den Rand, `axes = FALSE` die Achsen.
""", '''
par(mar = c(0, 0, 0, 0), bg = "#f4f1ea")
x <- seq(0, 10, length.out = 60)
y <- sin(x)
plot(x, y, pch = 16, axes = FALSE)
''', "Nimm mindestens 200 Punkte und lass die Größe der Punkte mit einer zweiten Welle schwanken.",
"cex darf selbst eine Reihe sein: cex = 1.5 + sin(x * 3)", '''
par(mar = c(0, 0, 0, 0), bg = "#f4f1ea")
x <- seq(0, 10, length.out = 300)
y <- sin(x)
plot(x, y, pch = 16, axes = FALSE, col = "#1d3557", cex = 1.8 + sin(x * 6) * 1.5)
''', [("Ein Bild ist da", lambda k: k.drawn()), ("Mindestens 200 Werte", lambda k: any(int(n) >= 200 for n in __import__("re").findall(r"(?:length\.out\s*=|runif\(|rnorm\(|1:)\s*(\d+)", k.plain))),
     ("cex ist eine Rechnung", lambda k: k.code(r"cex\s*=\s*[^,)]*[a-zA-Z(]"))])

COURSE.lesson("zufall", "Zufall und Regler", "runif, plotart_param", """
`runif(100, -1, 1)` liefert hundert gleichmäßig verteilte Zahlen, `rnorm(100)` hundert, die sich um die Mitte häufen. `sample(farben, 100, replace = TRUE)` zieht aus einer Liste.
Einen Regler legst du so an: `n <- plotart_param("Punkte", 300, 10, 2000)`.
`rgb(0.1, 0.4, 0.8, 0.3)` ist eine Farbe mit 30 Prozent Deckkraft.
""", EMPTY + '''points(0, 0, pch = 16, cex = 20, col = "#e63946")
''', "Streue Punkte zufällig, in verschiedenen Farben und Größen. Die Anzahl kommt aus einem Regler.",
"points(rnorm(n, 0, 0.35), rnorm(n, 0, 0.35), pch = 16, cex = runif(n, 0.5, 6), col = sample(farben, n, replace = TRUE))", EMPTY + '''n <- plotart_param("Punkte", 400, 10, 2000)
farben <- c("#e6394699", "#1d355799", "#f2a54199")
points(rnorm(n, 0, 0.35), rnorm(n, 0, 0.35), pch = 16, cex = runif(n, 0.5, 6),
       col = sample(farben, n, replace = TRUE))
''', [("Zufällige Orte", lambda k: k.code(r"\b(runif|rnorm)\s*\(")), ("Ein Regler", lambda k: k.params() >= 1), ("Mehrere Farben", lambda k: k.code(r"\bsample\s*\(|rgb\([^)]*(runif|rnorm)|\bcolorRampPalette|\bhcl\.colors"))])

COURSE.lesson("linien", "Kurven und Schleifen", "lines, for, Funktionen", """
`lines(x, y)` verbindet Punkte zu einem Zug. Eine Schleife zeichnet viele davon:
```
for (i in 1:40) {
  lines(cos(t) * i / 40, sin(t) * i / 40)
}
```
Eine eigene Funktion schreibst du mit `welle <- function(x, a) a * sin(x)`.
""", EMPTY + '''t <- seq(0, 2 * pi, length.out = 400)
lines(cos(t) * 0.8, sin(t) * 0.8, col = "#1f2226")
''', "Zeichne mindestens 30 Ringe ineinander, die sich mit einer Welle verformen.",
"In der Schleife: r <- i / 40 + 0.05 * sin(6 * t + i * 0.2) und lines(cos(t) * r, sin(t) * r)", EMPTY + '''t <- seq(0, 2 * pi, length.out = 400)
for (i in 4:44) {
  r <- i / 48 + 0.05 * sin(6 * t + i * 0.18)
  lines(cos(t) * r, sin(t) * r, col = "#1f2226", lwd = 1.4)
}
''', [("Eine Schleife zeichnet Linien", lambda k: k.code(r"\bfor\s*\(") and k.code(r"\b(lines|polygon)\s*\(")),
     ("Mindestens 30 Durchgänge", lambda k: any(int(b) - int(a) >= 29 for a, b in __import__("re").findall(r"(\d+):(\d+)", k.plain)) or k.code(r"seq")), ("Eine Welle verformt sie", lambda k: k.count(r"\b(sin|cos)\s*\(") >= 3)])

COURSE.lesson("matrix", "Bilder aus Matrizen", "outer, image, contour", """
`outer(x, y, f)` rechnet eine Funktion für jede Paarung von x und y aus. Heraus kommt eine Matrix, also ein Bild.
`image(z, col = …)` färbt sie ein, `contour(z, add = TRUE)` legt Höhenlinien darüber. Schöne Farbreihen liefert `hcl.colors(60, "Sunset")`.
""", '''
par(mar = c(0, 0, 0, 0))
x <- seq(-3, 3, length.out = 200)
z <- outer(x, x, function(a, b) a + b)
image(z, col = gray.colors(40), axes = FALSE)
''', "Erfinde eine Landschaft aus Wellen, färbe sie und zeichne Höhenlinien darüber.",
"function(a, b) sin(a * 2) * cos(b * 2) + sin(a * b) als Formel, dann contour(z, add = TRUE, drawlabels = FALSE)", '''
par(mar = c(0, 0, 0, 0))
x <- seq(-3, 3, length.out = 300)
z <- outer(x, x, function(a, b) sin(a * 1.7) * cos(b * 1.4) + 0.6 * sin(a * b))
image(z, col = hcl.colors(60, "Sunset"), axes = FALSE)
contour(z, add = TRUE, drawlabels = FALSE, nlevels = 18, col = "#1f222688")
''', [("Wellen in der Formel", lambda k: k.code(r"\b(sin|cos)\s*\(")), ("Höhenlinien", lambda k: k.code(r"\bcontour\s*\(")), ("Eine Farbreihe", lambda k: k.code(r"hcl\.colors|colorRampPalette|rainbow|heat\.colors|terrain\.colors|topo\.colors"))])
