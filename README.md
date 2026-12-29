# plotart – generative Kunst mit Python

Ein Werkzeug, um **generative und algorithmische Kunst in Python** zu erschaffen. Du schreibst Skizzen in einer Sprache **im Stil von p5.js/Processing** und siehst das Ergebnis sofort. Standbilder oder **Animationen**, Ausgabe als **PNG, SVG, MP4, GIF oder plotterfertige Linien**. Gemacht für den Computer, läuft aber auch im Browser und am iPad.

![Skizzen-Beispiele](examples/skizzen.jpg)

## Highlights

- **Skizzen-Sprache wie p5.js:** `size()`, `background()`, `fill()`, `circle()`, `begin_shape()`, `push()`/`pop()`, `translate()`, `rotate()`, `noise()`, `random()` …
- **Live-Studio im Browser:** Code-Editor mit Syntax-Hervorhebung und Autovervollständigung, Vorschau bei jeder Änderung, Fehler mit Zeilennummer, durchsuchbare API-Hilfe
- **Regler automatisch:** `n = param("Anzahl", 40, 1, 200)` erzeugt einen Schieberegler
- **Volle Python-Power:** numpy, scipy, Pillow und jede andere installierte Bibliothek; Rasterbilder per `image(array)`
- **Farbe ernst genommen:** Transparenz, HSB, Verläufe (linear/radial), Mischmodi (Multiply, Screen, …), 16 kuratierte Paletten
- **Werkzeugkasten für generative Kunst:** Voronoi, Poisson-Disc, Lloyd-Relaxation, Chaikin-Glättung, Schraffur, Vektoren
- **Animation wie in p5.js:** `setup()` und `draw()`, Zustand über Bilder hinweg, Spuren durch halbtransparenten Hintergrund, `t` für nahtlose Loops, Easing-Funktionen
- **Zeitleiste im Studio:** Abspielen, Spulen, Bild für Bild, Geschwindigkeit
- **Exporte:** Farb-SVG, PNG in jeder Auflösung (z. B. 300 dpi), **MP4, WebM, GIF, PNG-Sequenz**, **Plotter-SVG** (optimierte Linien, eine Ebene pro Farbe)
- **Desktop-Arbeitsweise:** Skizzen im Ordner `skizzen/`, Speichern mit Strg+S; bearbeitest du die Datei in VS Code o. Ä., aktualisiert sich das Studio automatisch
- **Blender-Anbindung:** Skizzen als Blender-Objekte (Flächen, Linien als Bänder oder 3D-Röhren, Text, Bilder), **Relief-Modus** für 3D-Skulpturen, Animationen auf der Zeitleiste, Add-on mit Reglern und automatischem Neuladen
- **Bilder & Daten:** Fotos laden und Pixel abfragen (Stippling, Schraffur …), CSV/JSON (auch mit Dezimalkomma), SVG-Import, **Text als Pfade** aus TrueType-Schriften
- **Pixel & Filter:** `pixels` als numpy-Array, 16 Filter (Weichzeichnen, Körnung, Dithering …), `filter()` auf die ganze Leinwand, `snapshot()` für Feedback-Effekte
- **Kuration:** Varianten-Raster, Favoriten mit Vorschaubild, Versionsverlauf, Serien-Export mit Kontaktbogen, Regler-Keyframes für Animationen
- **Editionen & Großformat:** Merkmale mit `feature()` und Seltenheiten wie bei Art Blocks/fxhash, Metadaten und Galerie-Seite; große Drucke auf mehreren A4-/A3-Blättern mit Schnittmarken
- **Ton & Interaktion:** `load_audio()` mit Pegel, Spektrum, Bass/Mitten/Höhen und Beat-Erkennung, Ton im Video; Maus, Tastatur und MIDI live im Studio, Aufnahme der Eingaben für den Export
- **3D in der Skizze:** `box()`, `sphere()`, `torus()`, `mesh()`, Kamera, Lichter, `orbit_control()`; Export als **glTF (.glb)/OBJ**, echte 3D-Objekte in Blender, **verdeckte Linien entfernen** für 3D-Plots
- **Live-Verbindung mit cables und TouchDesigner:** Bild, Regler, Werte, Linien und 3D-Körper laufen in Echtzeit hin und her; fertige Patches und ein fertiger Baustein sind dabei
- **Andere Programme:** Zeichnungen in Inkscape, Illustrator, Affinity oder Figma bearbeiten und zurückholen; Ableton Live und Max, Unity, Unreal und Godot, VS Code, Arduino, ESP32 und LED-Streifen anbinden
- **TouchDesigner & OSC:** Studio per OSC fernsteuern, `osc()`/`osc_send()` in Skizzen, Skizzen als Live-Textur in einem Script TOP
- **Hydra, OpenSCAD und openFrameworks im Studio:** Live-Visuals, 3D-Modelle mit Reglern und STL-Export, C++-Programme; dazu alle **Processing-Bibliotheken** per Klick und Ton, Physik und Spielfiguren für p5.js
- **TypeScript und Three.js im Studio:** Zeichnen mit Typprüfung und deutschen Fehlermeldungen, 3D-Szenen mit Reglern, die sich als Zeichnung für den Plotter, als 3D-Modell oder als Web-Seite speichern lassen; alles ohne Internet
- **p5.js, Processing, R und Kotlin im Studio:** Kotlin-Programme mit [gȧrt](https://github.com/igr/gart) und Skia; R-Skripte (ggplot2, aRtsy) am Computer über Rscript, im Browser über webR; p5.js-Sketches laufen direkt im Browser (Regler, Seed, PNG, Video); `.pde`-Sketches mit dem installierten Processing ausführen oder nach plotart-Python übertragen
- **Live & VJ:** Live-Coding ohne Neustart (der Zustand bleibt), Takt mit `bpm`/`beat`/`on_beat()` aus Tap-Tempo oder Ableton Link, Ausgabefenster für den Beamer, Video live per NDI oder Spout an OBS, Resolume und TouchDesigner
- **Einbetten in Websites und React:** Werk als iframe-Schnipsel oder als Komponente `<PlotartWerk>`, dazu ein Startprojekt mit React Three Fiber
- **Algorithmic-Art-Workflow:** Konzept als Docstring, Seed-Navigation ◀ ▶, jede Skizze als **eigenständige Web-Seite** teilen
- **p5.js/py5-kompatibel:** camelCase-Namen (`noFill()`, `strokeWeight()`, `createCanvas(…, WEBGL)`, `frameCount` …), shapely-Geometrie und Schraffur eingebaut
- **GPU-Shader:** GLSL-Fragment-Shader im Shadertoy-Stil als Bildebene oder Nachbearbeitung (`shader_image()`, `apply_shader()`), am Computer über moderngl, im Browser über WebGL2
- **GPU-Partikel:** Millionen Teilchen und beleuchtete 3D-Fraktale über WebGPU (`create_gpu_particles()`, `draw_fractal_cloud()`), ohne Grafikkarte mit weniger Teilchen am Prozessor
- **Welten, die sich selbst bauen:** eine Galaxie zum Durchfliegen, Hafenstädte für den Stiftplotter, Gelände mit echten Flussläufen, Planeten, Höhlen und Verliese
- **Zellautomaten:** 13 Regeln mit Namen und jede eigene als Text, fallender Sand mit zehn Stoffen, Schneekristalle, Sandhaufen, Körper in 3D
- **Algorithmen-Baukasten:**
  - Wachstum: Differential Growth, DLA, Space Colonization
  - Simulation: Verlet-Physik, Schwärme, zelluläre Automaten, Reaktion-Diffusion
  - Muster: Wave Function Collapse, Truchet, Delaunay, TSP-Kunst, Höhenlinien, Stromlinien, L-Systeme, Kreispackung
- **Mathe-Kunst:**
  - Kurven: Lissajous, Rosen, Harmonograph, Spirograph, Superformel, Fourier-Epizykel
  - Funktions-Plotter mit Formeln als Text, numerische Integration als Bild (Riemann, Trapez, Simpson)
  - Differentialgleichungen: RK4, Phasenporträts, seltsame Attraktoren
  - Fraktale: Mandelbrot, Julia, Newton, IFS, Fractal Flames; Domain Coloring komplexer Funktionen
- **Farbe & Material:** Aquarell, Marmorpapier, Domain Warping; Farben mischen wie Malfarbe (Blau + Gelb = Grün) oder gleichmäßig in OKLab
- **Lebende Systeme:** Particle Life, Urzellen (Primordial Particles) und Lenia, das stufenlose Game of Life
- **Ornament & Muster:** Spectre-Kachel, Penrose und Quasikristalle, islamische Sternmuster, alle 17 Wandmuster-Gruppen, Chladnische Klangfiguren
- **Wachstum & Physik:** Blitze und Lichtenberg-Figuren, Tinte in Wasser, weiche Körper aus Gelee
- **3D & organische Formen:** verschmelzende Kugeln (Metaballs), Flächen aus Formeln, wachsende gefaltete Körper, Blattspiralen im goldenen Winkel
- **Bewegung & Struktur:** Langtons Ameise und Turmiten, Tentakel und Ketten, Entmischung wie Öl in Wasser
- **Analog & Fläche:** Fotogramm mit Tiefenschärfe und Korn, Tuschestriche mit Druckkurve, Wellenlinien aus zwei Bildern, Rechteck-Parkett, Rasterwürmer, gleichmäßige Punkte auf 3D-Körpern, Bewegungskurven für Parameter
- **Textil, Gravur & Farbversatz:** Flechtwerk, Schottenkaro, Sashiko, Ziegelverbände, Guilloche, Kupferstich, Druckraster, Op-Art-Linse, Leiterplatte, isometrische Blöcke, ASCII, Formübergänge, RGB-Versatz
- **Landschaft, Glas & Plakat:** Pixellandschaften, Wander-, See-, Mond- und Wetterkarten, leuchtendes Glas, Plakate und Messgeräte
- **Polyeder, Kuppeln & Gitter:** Vielflächner aus Kurzschrift, geodätische Kuppeln, Minimalflächen, Körper ziehen, runden und zum Gitter machen
- **Kolonien, Inseln & kaputte Daten:** SmoothLife, Flechten, Perkolation, Skelette, JPEG-Glitch, Datamosh, Malerei aus Pixeln
- **Körper, Schrift & Farbharmonien:** Starrkörper mit Kollisionen, 3D-Tücher, wachsende Schrift, eingebaute Linienschrift, Farbharmonien, Anordnungen und weiche Übergänge
- **Glitch & Bild:** Pixel-Sortierung, Farbversatz, springende Streifen, Slit-Scan, Punktierung nach Secord
- **Arbeiten wie im Grafikprogramm:** Formen und Punkte direkt im Bild verschieben, Zahlen im Code mit der Maus ziehen, Ebenen ausblenden und mischen, zwei Bilder mit einem Schieber vergleichen, automatische Sicherungen, Projekte als eine Datei
- **Alltag im Studio:** Rückgängig für Regler und Seed, Verlauf der letzten Bilder, Skizzen-Übersicht mit Ordnern und Papierkorb, Regler-Vergleich als Raster, Fehlermeldungen auf Deutsch mit „Meinst du …?“
- **Bild wieder öffnen:** PNG und SVG enthalten Code, Seed und Regler; ins Studio ziehen genügt (abschaltbar)
- **Eigene Farbpaletten:** selbst zusammenstellen oder aus einem Foto holen
- **Webcam & Sensoren:** Kamerabild, Bewegung und Messwerte eines Arduino live in der Skizze
- **Kunstdruck:** Druckdateien für Labor, Druckerei und eigenen Drucker, mit Farbvorschau, 16 Bit, PDF/X, Passepartout, Nummerierung und Echtheitszertifikat
- **Kurse:** 13 Kurse mit 95 Übungen von „Ohne Code“ bis „Profi“ in acht Sprachen, dazu ein Plotter-Kurs; jede Übung wird auf Knopfdruck ein eigenes Projekt oder ein Plotter-Projekt
- **Fehlernummern:** Jede Meldung hat eine feste Nummer mit Erklärung und Lösung zum Nachschlagen
- **185 Beispiel-Skizzen** zum Lernen und Weiterbauen
- **Bausteine statt Code:** Formen, Bilder, Ton, 3D, Simulationen und Shader im Studio zusammenstecken; daraus entsteht eine normale plotart-Skizze
- **Reproduzierbar:** gleicher Seed + gleiche Regler = identisches Bild
- **Eigener Plotter-Bereich, dazu Laser und 3D-Druck:** Papier, Ränder, Stiftdurchgänge, Prüfung und maßstabsgetreue Vorschau; AxiDraw, iDraw und GRBL-Geräte direkt ansteuern (mit Simulation), Einstrich-Schriften, Dateien für Laser-Cutter, Schneideplotter und 3D-Drucker
- **Zusätzlich: 7 fertige Plotter-Generatoren** mit Reglern, ganz ohne Code

## Windows-App

Das Studio als eigenes Programm, ohne Python und ohne PowerShell: `plotart-setup.exe` von der [neuesten Version](https://github.com/lasagnebot100/SVG/releases/latest) laden und öffnen. Anleitung, Hinweise zur Windows-Warnung und Testliste: [docs/windows-app.md](docs/windows-app.md).

- **Deine Dateien:** Skizzen und Exporte liegen unter `Dokumente\plotart`. Der Skizzen-Ordner lässt sich in den Einstellungen unter „Updates und Ordner“ ändern.
- **Updates:** Gibt es eine neue Version, erscheint unten rechts ein gelber Knopf. Ein Klick lädt sie, danach startet plotart neu.
- **Projektdateien** (`.plotart`) öffnen sich per Doppelklick.
- **Einrichtung:** zeigt, welche Programme (Java, R, Processing, Blender, OpenSCAD …) für welche Funktion noch fehlen, prüft Fassungen und Grafikkarte und installiert Fehlendes über winget.
- **Weitere Python-Pakete:** Abschnitt „Python-Pakete“ mit Suche, Vorschlägen und den Paketen, die der offenen Skizze fehlen. Sie bleiben auch nach Updates.

## Schnellstart

Für macOS, Linux und alle, die mit dem Quelltext arbeiten:

```bash
git clone https://github.com/lasagnebot100/SVG.git && cd SVG
python3 -m plotart
```

Das **Studio** öffnet sich unter `http://localhost:8765` und beginnt mit der **Startseite**: lernen oder arbeiten. Oben stehen die Bereiche, der Rest bleibt beim Wechseln offen:

| Bereich | Wofür |
|---|---|
| **Start** | Weiterarbeiten, neu beginnen, letzte Werke. Abschaltbar unter Einstellungen › Allgemein. |
| **Kurse** | Schritt für Schritt lernen |
| **Arbeiten** | Code oder Bausteine links, Bild in der Mitte, Werkzeuge rechts |
| **Plotter** | Gerät, Papier und Stifte |
| **Zahnrad** (ganz links) | Einstellungen: Aussehen, Speichern, Tastenkürzel, Codebausteine, Verbindungen. Sie gelten für plotart, nicht für das offene Werk. |

- **Erklärzeile:** Ganz unten steht zu allem, worüber die Maus fährt, was es ist und was es macht, auch zu Funktionen im Code.
- **Nummern:** Jedes Beispiel und jedes gespeicherte Werk hat eine Nummer, die beim Umbenennen und Verschieben gleich bleibt. Die Suche findet sie. Gemerkt wird sie in `skizzen/.plotart/.nummern.json`.
- **Sprache wechseln:** Vor dem Wechsel sagt das Studio, ob sich das Werk übersetzen lässt (p5.js und Processing nach Python, p5.js nach TypeScript, OpenSCAD und Three.js als Modell).

So geht es los:

1. Oben **„Beispiele“** wählen (Taste B, mit Vorschaubildern) oder direkt im Editor losschreiben. Mit **Auto** aktualisiert sich das Bild bei jeder Änderung.
2. **Würfeln** unter dem Bild nimmt einen neuen Seed, der Würfel über den Reglern würfelt alle Regler.
3. **Exportieren** oben rechts öffnet alle Ausgaben: Bild, Animation, Plotter, 3D und mehr. **Strg/⌘ + S** speichert die Skizze.

Optional: `pip install -e ".[full]"` installiert Pillow, numpy, imageio-ffmpeg (für Videos), shapely, moderngl (für Shader) und wgpu (für GPU-Partikel) sowie den Befehl `plotart`.

### Unter Windows (PowerShell)

Python 3.11 bis 3.14 von [python.org](https://www.python.org/downloads/windows/) installieren. Danach jeden Befehl einzeln ausführen:

```powershell
git clone https://github.com/lasagnebot100/SVG.git
cd SVG
py -m pip install -e ".[full]"
plotart
```

- **`plotart` wird nicht gefunden?** Dann liegt der Scripts-Ordner von Python nicht im `PATH`. `py -m plotart` funktioniert immer.
- **`python3` öffnet den Microsoft Store?** Unter Windows heißt der Befehl `py` oder `python`.
- **Schriften:** `text_paths()` findet die Schriften aus `C:\Windows\Fonts` und die nur für den eigenen Benutzer installierten. `font="sans-bold"` wählt automatisch eine fette Schrift (unter Windows Arial Bold).

![Studio](examples/studio.jpg)

## Deine erste Skizze

```python
size(800, 800)                                  # Pixel – oder size("A3") in Millimeter
anzahl = param("Anzahl", 120, 10, 500)          # → Regler im Studio
pal = palette("risograph")                      # kuratierte Farbpalette

background(pal[0])
no_stroke()
blend_mode(MULTIPLY)                            # Farben mischen sich wie Druckfarbe
for i in range(anzahl):
    fill(color(random(pal[1:])).alpha(0.85))
    circle(random(width), random(height), random(10, 120))
```

Optional kannst du `setup()` und `draw()` definieren wie in p5.js; beide werden einmal aufgerufen.

## Bausteine statt Code

![Baustein-Ansicht im Studio](examples/bausteine.jpg)

Mit **Bausteine** (oben links neben „Code“) im Studio entsteht ein Bild aus verbundenen Bausteinen. Es gibt 107 Bausteine und zehn Beispiele zum Verändern: Skizzen 130–139.

**Bedienung**

- **Neuer Baustein:** „＋ Baustein“, Doppelklick auf die Fläche oder Tabulator. Die Suche findet auch Beschreibungen.
- **Verbinden:** vom Punkt am Rand zu einem anderen Punkt ziehen. Wer ins Leere zieht, bekommt passende Bausteine angeboten.
- **Trennen:** die Verbindung am Eingang wegziehen.
- **Auswählen:** anklicken, mit Umschalt mehrere oder einen Rahmen ziehen. Entf löscht, Strg + D verdoppelt, Strg + Z macht rückgängig.
- **Ansicht:** Mausrad zoomt, Ziehen verschiebt, ⤢ zeigt alles, „Ordnen“ räumt auf. Am iPad mit zwei Fingern.

**Was es gibt**

| Bereich | Bausteine |
|---|---|
| Zeichnen, Punkte, Linien, Werte, Mathe, Farbe | Raster, Kreise, Schraffur, Rauschen, Zeit, Formeln, Paletten … |
| Bilder | Bild oder SVG laden, Helligkeit abtasten, einfärben, 16 Filter, Pixel sortieren, Farbversatz, Bildstörung, Punktieren, Slit-Scan |
| Ton & Eingabe | Tondatei (Lautstärke, Bässe, Mitten, Höhen, Schlag), Frequenzband, Wellenform, Takt, Maus, MIDI |
| 3D | Szene mit Kamera und Licht, Grundkörper, Drehkörper, Gelände, Metakugeln, Formelflächen, Kopien an Punkten |
| Simulation | Schwarm, Schleimpilz, Tinte, Game of Life, Lenia, Teilchenleben, Reaktion-Diffusion, Koralle, Blitz, Tuch, weiche Körper, Klangsand |
| Shader | sechs Muster, acht Effekte, Nachleuchten, eigener GLSL-Code |

- **Eigene Dateien:** in „Bild laden“, „SVG laden“ und „Ton laden“ auf „＋ Datei hochladen …“ (Desktop-Version). Im Browser stehen die mitgelieferten Dateien bereit.
- **Zusatzpakete:** Bilder brauchen Pillow, die meisten Simulationen numpy, Shader moderngl. `pip install -e ".[full]"` installiert alles.

**So funktioniert es**

- Acht Arten von Verbindungen, jede mit eigener Farbe: Zahl, Farbe, Punkte, Linien & Formen, Ebene, Bild, Ton, Körper.
- Manche Eingänge von Simulationen gelten nur beim Start. Sie nehmen Regler an, aber keine Werte, die sich mit der Zeit ändern.
- Werte dürfen sich **je Punkt** ändern: „Rauschen“ an „Durchmesser“ gibt jedem Kreis eine eigene Größe. Offene Eingänge haben ein Eingabefeld.
- Der Baustein **„Regler“** erzeugt einen Schieberegler, **„Zeit“** oder „Bewegung“ beim Rauschen macht aus dem Bild eine Animation.
- **„Bild“** ist das Ziel: Ebene 1 liegt unten, die höchste Nummer oben.
- Die Bausteine werden in lesbaren Python-Code übersetzt. Ein Klick auf „Code“ zeigt ihn. Seed, Varianten, Favoriten und alle Exporte funktionieren wie gewohnt.
- Die Bausteine stecken als Kommentar am Ende der `.py`-Datei. Beim Öffnen erscheint wieder die Baustein-Ansicht. Wurde der Code von Hand geändert, fragt das Studio nach, bevor es ihn ersetzt.

Neu für alle Skizzen:

- `random_at(i)` liefert zu jeder Nummer eine feste Zufallszahl, die in jedem Bild einer Animation gleich bleibt.
- `with capture() as bild:` fängt Gezeichnetes als Bild ein, statt es auf die Leinwand zu setzen.
- `to_image(feld)` macht aus dem Feld einer Simulation ein Bild.
- `with scene3d():` öffnet eine 3D-Szene mit eigener Kamera und eigenem Licht.

Vorbild für das Konzept war [NodePainter](https://github.com/grifdail/NodePainter) von grifdail. Es ist kein Code daraus übernommen.

## Animation

![Animation](examples/animation.gif)

Sobald eine Skizze `draw()` definiert, wird sie zur Animation. `draw()` läuft dann für jedes Bild.

```python
size(800, 800)
animation(frames=180, fps=30)          # 6 Sekunden

def draw():
    background("#0f1020")              # jedes Bild frisch – ohne background() malt es weiter
    no_stroke()
    for i in range(12):
        a = TAU * (t + i / 12)         # t läuft von 0 bis 1 → nahtloser Loop
        fill(hsb(i * 30, 70, 100))
        circle(width / 2 + cos(a) * 250, height / 2 + sin(a) * 250, 60)
```

| Was | Wie |
|---|---|
| Länge & Tempo | `animation(frames=240, fps=30)` · `duration(8)` (Sekunden) · `frame_rate(24)` |
| Zeit | `t` (0 … 1 über die ganze Animation) · `frame_count` (1, 2, 3 …) · `time` (Sekunden) · `frames`, `fps` |
| Zustand | Variablen in `setup()` anlegen, in `draw()` verändern (mit `global` für einfache Werte) |
| Spuren | `background(0, 20)` – halbtransparent, ältere Bilder verblassen langsam |
| Wachsende Bilder | kein `background()` in `draw()` – jedes Bild malt auf das vorige weiter |
| Nahtlose Loops | alles nur von `t` abhängig machen · `loop_noise(x, y, t)` · `wave(t, cycles)` · `ping_pong(t)` |
| Easing | `ease_in()` · `ease_out()` · `ease_in_out()` · `ease_in_out_cubic()` · `ease_out_elastic()` |
| Standbild trotz `draw()` | `no_loop()` |

Wie in p5.js werden Transformationen vor jedem Bild zurückgesetzt, Farben und Stile bleiben erhalten.

**Im Studio:**
- Unter der Vorschau erscheint eine **Zeitleiste**: Abspielen und Anhalten mit der Leertaste, Spulen mit dem Regler, ← → für einzelne Bilder.
- **Rechts unter „Animation exportieren“** wählst du Format (MP4, WebM, GIF, PNG-Sequenz), Auflösung, Bildanzahl und fps.
- Der Export läuft im Hintergrund mit Fortschrittsbalken und landet im Ordner `output/`.

MP4 und WebM brauchen **ffmpeg**: entweder installieren (https://ffmpeg.org/download.html) oder `pip install imageio-ffmpeg`. GIF und PNG-Sequenz funktionieren auch ohne ffmpeg.

## Bilder & Daten

![Bilder, Daten, Pixel](examples/bilder_daten.jpg)

Dateien legst du in den Ordner `skizzen/daten/` (im Studio: Bereich **„Daten“**, „Datei hinzufügen“ oder einfach auf die Vorschau ziehen). Ein Klick auf eine Datei fügt den passenden Befehl in den Code ein. Für erste Versuche gibt es eingebaute Beispiele: `"beispiel:portrait"`, `"beispiel:kugeln"`, `"beispiel:verlauf"`, `"beispiel:schrift"`, `"beispiel:temperaturen.csv"`, `"beispiel:zufall.json"`, `"beispiel:gedicht.txt"`.

```python
img = load_image("foto.jpg")                  # aus skizzen/daten/
img.brightness(x, y)                          # 0 (schwarz) … 1 (weiß)
img.get(x, y)                                 # Farbe des Pixels
img.grid(40)                                  # mittlere Helligkeit pro Rasterzelle
image(img.filter(BLUR, 3), 0, 0, width, height)

punkte, flaechen = load_mesh("teil.stl", 300) # 3D-Modell, größte Seite 300; mesh(*load_mesh(…)) zeichnet es
rows = load_csv("messwerte.csv")              # Liste von Dicts, 12,5 → 12.5
svg = load_svg("logo.svg"); draw_svg(svg, 100, 100, w=300)
umrisse = text_paths("Hallo", 50, 200, 120, font="sans-bold")   # Buchstaben als Punktlisten
text_shape("Hallo", 50, 200, 120)             # Text als echte Form (Plotter, Blender)
```

| Funktion | Zweck |
|---|---|
| `load_image(pfad)` | Bild laden → `.width`, `.height`, `.get()`, `.brightness()`, `.sample(u, v)`, `.grid()`, `.pixels`, `.resize()`, `.crop()`, `.cover(w, h)`, `.contain(w, h)`, `.rotate()`, `.recolor(farben)`, `.filter()`, `.dither()` |
| `load_csv` · `load_json` · `load_text` · `load_lines` | Daten laden (CSV erkennt `;`, `,`, Tab und Dezimalkomma) |
| `load_mesh(pfad, größe)` | 3D-Modelle aus STL, OBJ oder OFF; `max_edge=` teilt lange Kanten für Schraffuren und Verformungen, `.colors` enthält die Farben |
| `load_svg` · `draw_svg` | SVG-Grafiken als Punktlisten importieren und zeichnen |
| `text_paths` · `text_shape` | Text als Umrisse (TrueType-Schriften des Systems oder eigene `.ttf` aus `daten/`; `"sans"` bzw. `"sans-bold"` wählt eine passende Schrift des jeweiligen Systems) |

## Pixel & Filter

| Funktion | Zweck |
|---|---|
| `create_image(w, h)` | Leeres Bild für Pixel-Algorithmen |
| `img.pixels` / `img.set_pixels(arr)` | Pixel als numpy-Array H × W × 4 (0 … 1) lesen und schreiben |
| `img.filter(art, stärke)` | `BLUR`, `SHARPEN`, `EDGES`, `EMBOSS`, `GRAY`, `INVERT`, `POSTERIZE`, `THRESHOLD`, `CONTRAST`, `BRIGHTNESS`, `SATURATION`, `PIXELATE`, `GRAIN`, `DITHER`, `SEPIA`, `LEVELS` |
| `filter(art, stärke)` | Filter auf die ganze Leinwand (wie in p5) |
| `snapshot()` | Bisher Gezeichnetes als Bild – im nächsten Animationsbild wieder zeichnen = Feedback-Effekte (Beispiel 22) |
| `with capture() as bild:` | Gezeichnetes als Bild einfangen, z. B. für `pixel_sort(bild)` (Beispiel 135) |
| `to_image(feld)` | Zahlenfeld oder RGB-Array → Bild mit allen Bild-Methoden (Beispiel 138) |

`filter(funktion, liste)` funktioniert weiterhin wie Pythons eingebautes `filter`.

## Kuration & Serien

- **Varianten** (Taste V): Das Studio rendert 9, 16 oder 25 Seeds als Vorschau. Mit „Regler auch würfeln“ werden auch die Regler zufällig gewählt. Ein Klick übernimmt die Variante.
- **Favoriten** (Taste F): Seed, Regler und Keyframes werden mit Vorschaubild und Notiz gespeichert. Bei gespeicherten Skizzen landen sie in `skizzen/.plotart/<name>.json`, wandern also mit der Datei mit.
- **Frühere Fassungen** (im Datei-Menü): Jedes Speichern archiviert die vorige Fassung (die letzten 50) in `skizzen/.plotart/verlauf/`. Ältere Fassungen lassen sich mit einem Klick laden.
- **Serie** (unter „Exportieren“): Viele Seeds auf einmal als PNG, SVG und/oder Plotter-SVG, mit **Kontaktbogen** und `serie.json`. Per Kommandozeile: `python3 -m plotart sketch 06 -n 24 --sheet --png`.
- **◆ Regler-Keyframes** (Animationen): Bild wählen, Regler einstellen, ◆ klicken – zwischen den Keyframes wird weich übergeblendet. Das wirkt für alle `param()`, die in `draw()` abgefragt werden; es gilt auch für Video- und Blender-Export.

## Editionen & Großformat

Eine Skizze als **Edition** wie bei Art Blocks oder fxhash: Jeder Seed ist ein eigenes Werk mit eigenen Merkmalen.

```python
palette_name = feature("Palette", random_choice(["nacht", "bauhaus", "risograph"], [6, 3, 1]))
goldrand = feature("Goldrand", random_choice([True, False], [1, 19]))   # selten: 5 %
```

- **`feature(name, wert)`** hält ein Merkmal fest und gibt den Wert unverändert zurück.
- **Merkmale im Studio:** Unter den Reglern stehen die Merkmale des aktuellen Seeds.
  - **Seltenheit prüfen** wertet 50, 100 oder 250 Seeds aus und zeigt die Anteile als Balken.
  - Ein Klick auf einen Wert springt zum ersten Seed mit diesem Wert.
- **Serien-Export als Edition:** Hat die Skizze Merkmale, schreibt der Serien-Export zusätzlich:
  - `metadata/<seed>.json` je Werk im üblichen Galerie-/NFT-Format (Name, Beschreibung, Bild, `attributes`, Seltenheitsrang),
  - `edition.json` mit allen Merkmalen und Anteilen,
  - `galerie.html`: eine eigenständige Galerie-Seite mit Filtern je Merkmal, Sortierung nach Seltenheit und Detailansicht – direkt auf eine Website hochladbar.
  - Titel und Beschreibung kommen aus dem Konzept (Docstring); Künstler/in ist ein eigenes Feld bzw. `--artist`.
- **Großformat** (unter „Exportieren“): verteilt ein Werk auf mehrere A4-, A3- oder Letter-Blätter.
  - Hoch- oder Querformat wird automatisch gewählt, alle Blätter sind gleich groß.
  - Je Blatt Schnittmarken, blaue Klebe-Markierungen (Überlappung) und eine Beschriftung.
  - Ausgabe: PNG je Blatt, `alle_blaetter.pdf`, SVG je Kachel in Millimetern (auch für den Plotter) und `uebersicht.png` zum Zusammensetzen.
  - Skizzen in mm werden 1 : 1 gedruckt; bei Pixeln oder zum Vergrößern die Druckbreite in mm angeben.

```bash
python3 -m plotart sketch 62 -n 50 --sheet --png --artist "Name"     # Edition mit Galerie
python3 -m plotart sketch 63 --tiles A4                               # Plakat A2 auf A4-Blättern
python3 -m plotart sketch 44 --tiles A3 --print-width 1000 --dpi 300  # 1 m breit auf A3
```

- **Beispiele:** 62 (Edition: Fenster ins Raster), 63 (Höhenlinien-Plakat in A2).

## Ton & Interaktion

**Audio-reaktiv** – Beispiel 29:

```python
ton = load_audio("musik.mp3")          # aus skizzen/daten/; eingebaut: "beispiel:beat.wav"
def draw():
    background(0, 40)
    circle(width / 2, height / 2, 100 + 400 * ton.bass())
    if ton.beat():
        fill("#ff2e88")
    for i, v in enumerate(ton.spectrum(32)):
        rect(i * 25, height, 20, -v * 300)
```

- Werte von 0 bis 1:
  - `level()`, `spectrum(n)`, `bass()`, `mid()`, `treble()`, `energy(lo, hi)`
  - `waveform(n)` für Oszilloskop-Linien
  - `beat()`, `since_beat()`, `beats()`
- **Länge und Ton:** Die Animation dauert so lang wie der Ton. Im Studio läuft er synchron mit (🔊). MP4/WebM-Exporte enthalten die Tonspur.
- **Formate:** WAV geht direkt, MP3/OGG/FLAC über ffmpeg.

**Maus, Tastatur, MIDI** – **Interaktiv** (Taste I) in der Zeitleiste:
- **Variablen** wie in p5: `mouse_x`, `mouse_y`, `pmouse_x`, `mouse_is_pressed`, `key`, `key_is_pressed`.
- **Ereignisse:** `mouse_pressed()`, `mouse_dragged()`, `mouse_wheel(delta)`, `key_pressed()` und weitere.
- **Aufnahme** (roter Punkt): Nimmt die Eingaben Bild für Bild auf. Vorschau und Video-Export spielen sie exakt ab.
- **MIDI-Learn** (Klavier-Symbol über den Reglern): Regler anklicken, am Controller drehen (Chrome, Edge, Firefox). Mit `midi(cc)` liest die Skizze Controller direkt.
- **Live-Regler:** Im Interaktiv-Modus wirken Regler sofort, wenn `param()` in `draw()` steht.

## Webcam & Sensoren

Im Studio rechts **„Eingänge“** öffnen, Kamera oder Board einschalten, dann unter dem Bild **„Interaktiv“** (Taste I).

```python
def draw():
    image(webcam(), 0, 0, width, height)          # ohne Kamera: ein Beispielbild
    x, y, menge = webcam_motion()                 # Ort und Stärke der Bewegung (menge 0–1)
    circle(x, y, 20 + 200 * menge)
    helligkeit = sensor("licht", default=0.5, low=0, high=1023)   # auf 0–1 umgerechnet
```

- **Kamera:** Das Bild bleibt auf deinem Gerät. `webcam_on()` sagt, ob gerade ein Bild ankommt.
- **Board:** Jedes Board, das Zeilen wie `licht:512, drehung:0.4` sendet (Arduino, ESP32, Raspberry Pi Pico). Verbinden geht in Chrome und Edge. Ohne Board gibt es dort Testwerte.
- **Aufnehmen:** „Leinwand aufnehmen“ speichert als Video, was gerade zu sehen ist.
- **Grenzen:** Exporte und die Kommandozeile kennen keine laufende Kamera; dort gelten Beispielbild und Ersatzwerte (`default`).
- **Anleitung mit Schaltung und Programm:** [docs/sensoren.md](docs/sensoren.md) · **Beispiele:** 163–166

## 3D

```python
lights()
translate(width / 2, height / 2)
rotate_x(0.5); rotate_y(t * TAU)
fill("#1f5fbf"); box(200)
```

- **Formen:**
  - `box`, `sphere`, `ellipsoid`, `cylinder`, `cone`, `torus`, `plane`
  - `mesh(punkte, flächen)`, `line3d`, `polyline3d`
- **Kamera und Licht:**
  - `camera()`, `perspective()`, `ortho()`, `orbit_control()`
  - `lights()`, `ambient_light()`, `directional_light()`, `point_light()`
  - `with scene3d():` für mehrere Szenen mit eigener Kamera und eigenem Licht (Beispiel 137)
- **Ebene z = 0** entspricht genau der 2D-Leinwand. 2D und 3D lassen sich mischen.
- **Exporte:**
  - Im Studio unter **„Exportieren › 3D-Modell“**: `.glb` oder `.obj`.
  - **Plotter** mit „Verdeckte Linien entfernen“: saubere Strichzeichnungen von 3D-Szenen.
  - **Blender:** baut echte Meshes.

## Algorithmen-Baukasten

![Algorithmen-Baukasten: Beispiele 36–50](examples/algorithmen.jpg)

Bewährte Verfahren der generativen Kunst als fertige Bausteine. Sie geben Punkte und Linien zurück, die du frei gestaltest: Farbe, Strichstärke, Animation, Plotter.

| Bereich | Funktion | Was entsteht |
|---|---|---|
| **Wachstum** | `DifferentialGrowth(punkte)` · `.step()` · `.points` | Linie, die sich wie Koralle oder Gehirn faltet |
| | `DLA(seeds)` · `.grow(n)` · `.segments` | Korallen, Eisblumen, Blitze |
| | `SpaceColonization(lichter, wurzeln)` · `.grow()` · `.branches` | Bäume, Adern, Wurzeln (mit Astdicke) |
| **Simulation** | `Physics()` · `.add()` · `.spring()` · `.rope()` · `.cloth()` · `.attract()` | Seile, Stoff, Netze, die reißen können |
| | `Flock(n, w, h)` · `.step()` · `.boids` | Schwärme (Boids) |
| | `elementary_ca(regel)` · `Life(spalten, zeilen, regel="B3/S23")` | Zellautomaten, Game of Life und Verwandte |
| | `reaction_diffusion(…, feed, kill)` | Turing-Muster (braucht numpy) |
| | `Physarum(spalten, zeilen, agents)` · `.food(x, y)` · `.field()` | Schleimpilz: Adernetze aus Duftspuren, Futterstellen (braucht numpy) |
| **Muster** | `wave_function_collapse(spalten, zeilen, "rohre")` · `tile_paths()` | lückenlose Kachelmuster (Sätze „rohre“, „platine“ oder eigene) |
| | `truchet()` · `join_paths()` | Truchet-Kacheln, zu langen Linien verbunden |
| | `delaunay(punkte)` · `delaunay_edges()` | Dreiecksnetze, Low-Poly |
| | `tsp_path(punkte)` | ein Bild aus einer einzigen Linie |
| | `contours(fn, stufen, w, h)` · `contour_lines(feld, höhen)` | Höhenlinien wie auf der Wanderkarte |
| | `streamlines(richtung, w, h, abstand)` | gleichmäßig verteilte Stromlinien |
| | `lsystem(axiom, regeln, n)` · `turtle(text)` | Pflanzen, Fraktale (auch zufällige Regeln) |
| | `circle_packing(w, h, min_r, max_r, inside=…)` | dichte Kreispackungen, auch in Formen |

- **Deterministisch:** Alle Funktionen nutzen den Seed der Skizze.
- **Animierbar:** Die Klassen (`DifferentialGrowth`, `DLA`, `Flock`, `Physics`, `Life`, `Physarum` …) rechnen Schritt für Schritt in `draw()`.
- **Schnell:** numpy beschleunigt einige Verfahren, wenn es installiert ist. Ohne numpy laufen sie in reinem Python.
- **Beispiele:** Skizzen 36–50 und 64.

## Mathe-Kunst

Mathematik als Bild: Kurven, Flächen, Bahnen und Fraktale. Kurven und Bahnen sind Punktlisten (gut für den Plotter), Fraktale und Domain Coloring sind Pixelfelder für `image()`.

| Bereich | Funktion | Was entsteht |
|---|---|---|
| **Kurven** | `lissajous(a, b)` · `rose(n, d)` · `spirograph(R, r, d)` · `superformula(m, n1, n2, n3)` | klassische Kurven als Punktliste |
| | `harmonograph()` | gedämpfte Pendel, verschlungene Spiralen (Seed-abhängig) |
| | `Epicycles(punkte, terms)` · `.circles(t)` · `.path(t)` · `fourier_approx()` | eine Zeichnung aus rotierenden Kreisen (Fourier) |
| **Funktionen** | `Graph(x0, x1, y0, y1, links, oben, w, h)` · `.curve(f)` · `.axes()` · `.labels()` · `.area()` | Koordinatensystem, Funktionsgraphen mit Polstellen |
| | `formula("sin(x)^2")` · `formula("z^3 - 1", "z")` | Formel als Text, z. B. aus einem Regler |
| | `riemann(f, a, b, n, "simpson")` · `integrate(f, a, b)` | Streifen, Trapeze, Parabeln und Fehlerflächen |
| **Dynamik** | `rk4(f, y0, t0, t1, dt)` · `phase_portrait(f, …)` | Lösungen und Bahnen von Differentialgleichungen |
| | `attractor("lorenz")` · `fit_points()` · `density()` | Lorenz, Rössler, Aizawa, Clifford, De Jong … |
| **Fraktale** | `mandelbrot()` · `julia()` · `colorize(feld, farben, cycles)` | Fluchtzeit-Fraktale mit Farbbändern |
| | `newton_fractal(w, h, roots)` | Einzugsgebiete der Nullstellen |
| | `ifs("farn")` · `fractal_flame()` | Chaos-Spiel und Fractal Flames |
| **Komplex** | `domain_coloring(f, w, h, …, style)` | Farbton = Winkel, Helligkeit = Betrag |

- **Mit und ohne numpy:** Die Pixel-Funktionen nutzen numpy, wenn es installiert ist; sonst rechnen sie in reinem Python.
- **Auch auf der GPU:** Beispiel 59 rechnet die Julia-Menge als Shader in Echtzeit.
- **Beispiele:** Skizzen 51–59.

## Farbe & Material

Bilder, die nach Papier, Tinte und Pigment aussehen. Aquarell und Marmorpapier sind reine Umrisse und bleiben im SVG scharf; Domain Warping ist ein Pixelfeld für `image()`.

| Funktion | Was entsteht |
|---|---|
| `watercolor((x, y, r), layers, spread)` | Aquarellfleck: Liste leicht verschiedener Polygone, fast durchsichtig zeichnen; statt des Kreises geht jede Punktliste |
| `Marbling()` · `.drop()` · `.drops()` · `.rings()` | Farbtropfen, die einander flächentreu verdrängen |
| `.line()` · `.comb(winkel, abstand, zug)` · `.swirl()` · `.shapes` | Striche, Kämme und Wirbel; `.shapes` liefert (Farbe, Punkte) in Malreihenfolge |
| `domain_warp(w, h, scale, strength, levels, t=…)` | verzerrtes Noise für `colorize()`; `t` von 0 bis 1 ergibt eine nahtlose Schleife |
| `lerp_color(a, b, t, mode)` · `color_ramp(farben, t, mode)` · `colorize(…, mode=…)` | Mischung in `"rgb"` (wie bisher), `"oklab"` oder `"pigment"` |
| `mix_paint(farben, anteile)` | beliebig viele Farben wie im Malkasten mischen |

```python
m = Marbling()
m.drops(80, width, height, 40, palette("ozean"))
m.comb(90, 50, 80)
no_stroke()
for farbe, punkte in m.shapes:
    fill(farbe)
    polygon(punkte)
```

- **Aquarell zeichnen:** `fill(color("#1f5fbf").alpha(0.04))`, dann `for p in watercolor((400, 400, 150)): polygon(p)`.
- **Pigment** ist eine Näherung nach Kubelka und Munk mit 16 Wellenlängen-Bändern, keine Messung echter Farben.
- **Quellen:** [Aquarell, Tyler Hobbs](https://www.tylerxhobbs.com/words/a-guide-to-simulating-watercolor-paint-with-generative-art) · [Marmorieren, Aubrey Jaffer](https://people.csail.mit.edu/jaffer/Marbling/Mathematics) · [Domain Warping, Inigo Quilez](https://iquilezles.org/articles/warp)
- **Beispiele:** Skizzen 65–68.

## Lebende Systeme

Einfache Regeln, aus denen sich Zellen, Schwärme und Wesen bilden. Alle drei brauchen numpy (`pip install numpy`).

| Funktion | Was entsteht |
|---|---|
| `ParticleLife(n, w, h, kinds, radius)` | Teilchenarten ziehen einander an oder stoßen sich ab; `.matrix` enthält das Regelwerk |
| `PrimordialParticles(w, h, radius, density)` | eine einzige Drehregel, daraus Sporen und Zellen; `.neighbors` eignet sich zum Einfärben |
| `Lenia(spalten, zeilen, style)` | stufenloses Game of Life: `"wesen"`, `"zellen"`, `"labyrinth"`, `"koralle"`; `.paint(x, y)` setzt Leben |

```python
animation(frames=300)
leben = ParticleLife(1500, width, height, kinds=5)
pal = palette("ozean")

def draw():
    leben.step()
    background(pal[0])
    no_stroke()
    for x, y, art in leben:
        fill(pal[1 + art % 4])
        circle(x, y, 5)
```

- **Neues Regelwerk:** im Studio **Würfeln** drücken, der Seed bestimmt die Matrix.
- **Quellen:** [Particle Life](https://nerlfield.github.io/posts/particle-life/) · [Primordial Particle System, Schmickl u. a. 2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC5346932) · [Lenia, Bert Wang-Chak Chan](https://arxiv.org/abs/1812.05433)
- **Beispiele:** Skizzen 69–71.

## Ornament & Muster

Geometrische Muster als reine Vektoren, ohne Zusatzpakete.

| Funktion | Was entsteht |
|---|---|
| `tiling(name, w, h, size)` | Parkettierung als Liste von Vielecken mit `.kind` und `.center`: `"quadrate"`, `"dreiecke"`, `"sechsecke"`, `"4.8.8"`, `"3.6.3.6"`, `"3.12.12"`, `"4.6.12"`, `"3.4.6.4"`, `"spectre"`, `"penrose"` |
| `star_pattern(kacheln, winkel)` | islamisches Sternmuster auf jeder Parkettierung aus konvexen Vielecken |
| `wallpaper(motiv, gruppe, size)` | wiederholt eine eigene Zeichenfunktion in einer der 17 Symmetriegruppen (`"p1"` bis `"p6m"`) |
| `chladni(spalten, zeilen, (n, m))` | Schwingungsfeld einer Platte; die ruhigen Linien liefert `contour_lines(feld, 0)` |
| `ChladniSand(n, w, h, (n, m))` | Sandkörner, die sich auf den ruhigen Linien sammeln; `.play((4, 7))` wechselt den Ton |

```python
no_fill()
for stern in star_pattern(tiling("4.8.8", width, height, 60), 65):
    polygon(stern)
```

- **Quasikristalle:** `tiling("penrose", w, h, 40, symmetry=8)`; 5 ergibt das Penrose-Muster, möglich ist 4 bis 15.
- **Eigene Transformation:** `apply_matrix(a, b, c, d, e, f)` wie in p5.js.
- **Quellen:** [Sternmuster, Craig S. Kaplan](https://cs.uwaterloo.ca/~csk/other/starpatterns/) · [Spectre, Smith u. a. 2023](https://arxiv.org/abs/2305.17743) · [Chladni-Figuren](https://barbegenerativediary.com/en/tutorials/how-to-create-a-chladni-figure-with-processing/)
- **Beispiele:** Skizzen 72–75.

## Wachstum & Physik

| Funktion | Was entsteht |
|---|---|
| `Lightning(w, h, start, eta, cell, pull, inside)` · `.grow(n, until)` | Blitz oder Lichtenberg-Figur; `.branches` liefert Linien mit Zweigstärke, `.main` den Hauptkanal (braucht numpy) |
| `Fluid(spalten, zeilen, swirl, fade, buoyancy)` | Flüssigkeit: `.push()` bewegt, `.drop()` färbt, `.paint()` macht beides, `.image(papier)` liefert das Bild (braucht numpy) |
| `SoftBodies(w, h, gravity)` · `.blob()` · `.shape()` · `.pull()` | weiche Körper, die sich quetschen und stapeln (ohne Zusatzpakete) |

```python
animation(frames=300)
wasser = Fluid(150, 150)

def draw():
    wasser.paint(75, 140, sin(frame_count / 9), -1, "#e63a2e", radius=6)
    wasser.step()
    image(wasser.image("#f4efe6"), 0, 0, width, height)
```

- **Blitz formen:** `eta=1` wächst buschig, `eta=6` fast als einzelne Linie; `pull=(0, 1.5)` zieht nach unten.
- **Rauch:** `Fluid(…, buoyancy=0.05)` lässt die Farbe aufsteigen.
- **Quellen:** [Laplacian Growth, Kim u. a. 2007](https://gamma.cs.unc.edu/FRAC/laplacian_large.pdf) · [Stable Fluids, Jos Stam](https://pages.cs.wisc.edu/~chaol/data/cs777/stam-stable_fluids.pdf) · [Soft Body mit Druckmodell, Maciej Matyka](https://arxiv.org/abs/physics/0407003)
- **Beispiele:** Skizzen 79–81.

## 3D & organische Formen

| Funktion | Was entsteht |
|---|---|
| `metaballs([(x, y, z, r), …], cell, blend)` | Kugeln, die bei Berührung verschmelzen; Ergebnis für `mesh()` (braucht numpy) |
| `isosurface(f, size, detail, level)` | Fläche aus einer Formel, z. B. Gyroid oder verformte Kugel (braucht numpy) |
| `SurfaceGrowth(radius, spacing, style)` · `.grow(n)` · `.step()` | Haut, die wächst und sich faltet (`"falten"`) oder Knospen treibt (`"knospen"`); `.mesh`, `.height` (braucht numpy) |
| `lathe(profil, size)` | Drehkörper wie von der Töpferscheibe, z. B. Vase oder Zapfen |
| `phyllotaxis(n, abstand)` | Blattspirale der Sonnenblume, Liste von (x, y) |
| `phyllotaxis3d(n, size, profil)` | dieselbe Regel auf Kugel, Kegel, Säule, Zapfen, samt Ausrichtung der Stacheln |
| `mesh(punkte, flächen, True, farben)` | neu: eine Farbe je Fläche |

```python
size(800, 800)
no_stroke()
lights()
translate(400, 400)
punkte, flaechen = metaballs([(-60, 0, 0, 90), (70, 30, 0, 70), (20, -90, 40, 60)], cell=10)
fill("#e4572e")
mesh(punkte, flaechen, True)
```

- **Feinheit:** `cell` (Metaballs) und `spacing` (Wachstum) bestimmen, wie fein und wie langsam gerechnet wird.
- **3D-Export:** Alle Körper sind normale Meshes und gehen auch als glTF, OBJ oder nach Blender.
- **Quellen:** [Surface Nets, Mikola Lysenko](https://0fps.net/2012/07/12/smooth-voxel-terrain-part-2/) · [Cellular Forms, Andy Lomas](https://research.gold.ac.uk/id/eprint/24732) (Vorbild, nicht nachgebaut) · [Phyllotaxis, The Algorithmic Beauty of Plants](https://www.algorithmicbotany.org/papers/abop/abop-ch4.pdf)
- **Beispiele:** Skizzen 82–85.

## Polyeder, Kuppeln & Gitter

Alles hier liefert `(punkte, flächen)` für `mesh()` und lässt sich beliebig hintereinanderschalten: erst bauen, dann ziehen, runden, zum Gitter aufbrechen.

| Funktion | Was entsteht |
|---|---|
| `polyhedron(name, size)` | die fünf platonischen Körper |
| `conway("tI", size)` | Vielflächner aus John Conways Kurzschrift: `"tI"` Fußball, `"wD"` Wirbel, `"k5tI"` Pyramiden nur auf den Fünfecken; eigene Körper über `start=` |
| `geodesic(teilung, size, dome)` | geodätische Kugel oder Kuppel |
| `minimal_surface(name, size, detail)` | Enneper, Katenoid und Helikoid (mit Übergang `morph`), Bour, Scherk; Gyroid, Schwarz P und D (brauchen numpy) |
| `extrude_faces(körper, höhe, scale, twist)` | zieht Flächen heraus, eine Höhe für alle oder je Fläche |
| `subdivide_mesh(körper, schritte, smooth)` | unterteilt und rundet nach Catmull-Clark |
| `smooth_mesh(körper, schritte)` | glättet, ohne merklich zu schrumpfen |
| `lattice(körper, width, depth)` | Gitter aus Stegen mit echten Öffnungen, gut für GLB-Export und 3D-Druck |
| `mesh_edges(körper)` | jede Kante einmal, für Drahtmodelle mit `line3d()` |

```python
size(800, 800)
no_stroke()
lights()
translate(width / 2, height / 2)
rotate_x(-0.5)
körper = extrude_faces(conway("cD", 150), 70, 0.6, 0.3)     # aus jeder Fläche ein Arm
fill("#e8a35c")
mesh(*lattice(subdivide_mesh(körper), 0.4, 6), True)        # runden und zum Gitter machen
```

- **Quellen:** [Conway-Notation, George W. Hart](https://www.georgehart.com/virtual-polyhedra/conway_notation.html) · [Catmull & Clark 1978](https://doi.org/10.1016/0010-4485(78)90110-0) · [Glätten ohne Schrumpfen, Gabriel Taubin 1995](https://doi.org/10.1145/218380.218473)
- **Beispiele:** Skizzen 146–149.

## Bewegung & Struktur

| Funktion | Was entsteht |
|---|---|
| `Turmite(spalten, zeilen, "RL", ants)` · `.step(n)` · `.field()` | Langtons Ameise; ein Buchstabe je Farbe oder eine ganze Tabelle mit Zuständen |
| `Chain(x, y, glieder, länge, bend)` | Kette: `.reach(x, y)` greift mit festem Fuß (Tentakel), `.follow(x, y)` zieht den Rest nach (Schlange), `.outline()` liefert den Umriss |
| `PhaseSeparation(spalten, zeilen, mix, width, stop)` | Entmischung: Labyrinthe oder Tropfen, nahtlos kachelbar (braucht numpy) |

```python
animation(frames=300)
schlange = Chain(400, 400, 40, 12, bend=30)

def draw():
    background("#10243a")
    schlange.follow(400 + 250 * cos(frame_count / 20), 400 + 200 * sin(frame_count / 13))
    fill("#ffb703")
    polygon(schlange.outline(30, 2))
```

- **Regeln zum Ausprobieren:** `"RLLR"` wird symmetrisch, `"LLRR"` ein Gehirn, `"RRLLLRLLLRRR"` wächst zu Keilen.
- **Quellen:** [Turmite, Wikipedia](https://en.wikipedia.org/wiki/Turmite) · [FABRIK, Aristidou und Lasenby 2011](https://www.andreasaristidou.com/FABRIK) · [Cahn-Hilliard-Gleichung, Wikipedia](https://en.wikipedia.org/wiki/Cahn%E2%80%93Hilliard_equation)
- **Beispiele:** Skizzen 86–88.

## Analog & Fläche

| Funktion | Was entsteht |
|---|---|
| `Photogram(w, h, focus, aperture)` · `.expose(linien, x, y, scale, rotate, lift, light)` · `.image(dunkel, hell)` | 3D-Linien belichten Fotopapier: Tiefenschärfe, Lichthof, Mehrfachbelichtung, Korn, Staub (braucht numpy) |
| `surface_lines(f, u, v, lines)` | Liniengitter jeder Fläche f(u, v), auch für `polyline3d()` |
| `InkPaper(w, h, pool, dry)` · `.line(punkte, breite, passes)` · `.image(papier, tinte)` | Tuschestriche, bei denen sich die Tinte an den Enden sammelt und die Mitte austrocknet (braucht numpy) |
| `wave_lines(amplitude, frequency, …)` | Wellenlinien: ein Bild steuert die Höhe, ein zweites die Dichte |
| `motion_curve(punkte, t)` | weiche Bewegung durch Stützpunkte, z. B. für Fraktal-Parameter |
| `colorize(…, shift=t)` | neu: Die Palette wandert nahtlos durch das Bild |
| `rect_tiling(spalten, zeilen, max_area)` | lückenloses Parkett aus zufälligen Rechtecken |
| `grid_worms(spalten, zeilen, length, style)` | Würmer, die ein Raster füllen, ohne einander zu berühren |
| `surface_points(f, n, size)` | gleichmäßig verteilte Punkte samt Normale auf einem Körper (braucht numpy) |

```python
animation(frames=240)

def draw():
    c = motion_curve([(-0.8, 0.156), (-0.7, 0.27), (-0.75, 0.11)], t)
    bild = colorize(julia(300, 300, c), palette("ozean"), cycles=4, shift=t)
    image(bild, 0, 0, width, height)
```

- **Vorbilder** (Technik selbst nachgebaut, kein fremder Code): „Photogram“ und „Implied circles“ von adventurecapitalist sowie die Wellenlinien von exsstas (alle r/generative) · [p5-experiments, Maksim Vasilyev](https://github.com/vasilyev-maksim/p5-experiments) · [ts-surface-elements, Ane Johanson](https://github.com/a-johanson/ts-surface-elements)
- **Beispiele:** Skizzen 89–99.

## Textil, Gravur & Farbversatz

| Funktion | Was entsteht |
|---|---|
| `weave(spalten, zeilen, bindung)` | Gewebe: welcher Faden an jeder Kreuzung oben liegt (Leinwand, Köper, Fischgrat, Korb, Atlas oder eigene Vorlage) |
| `thread_colors([(farbe, fäden), …], n)` | Farbfolge für Kette und Schuss, gespiegelt wie beim Schottenkaro |
| `sashiko(muster, w, h, size)` · `dashes(linie, strich, lücke)` | japanische Stickmuster als Linien; jede Linie als Stiche |
| `brick_layout(w, h, long, short, verband)` | Läufer-, Fischgrat- und Korbverband |
| `guilloche(innen, außen, waves, lines)` | verflochtene Rosetten wie auf Banknoten |
| `engrave(ton, w, h, spacing, angle, bend)` | Kupferstich: Linien, die im Schatten anschwellen und einer Form folgen |
| `halftone(ton, w, h, spacing, angle)` | gedrehtes Druckraster, je Farbe ein Winkel |
| `bulge(x, y, cx, cy, r, stärke)` | Linse oder Trichter für Op-Art |
| `morph_shapes(a, b, t)` | Form zwischen zwei Formen |
| `ascii_art(ton, spalten, zeilen, chars)` | Bild aus Schriftzeichen |
| `circuit_board(spalten, zeilen, chips, traces)` | Leiterplatte, deren Bahnen einander nie berühren |
| `iso_box(x, y, z, w, d, h, size)` · `iso_point()` | isometrische Quader und Punkte |
| `rgb_split(motiv, dx, dy)` | zeichnet ein Motiv versetzt in Rot, Grün und Blau |

```python
size(800, 800)
background("#000000")

def motiv(farbe):
    no_fill()
    stroke(farbe)
    for linie in guilloche(120, 340, 9, 20):
        polyline([(400 + x, 400 + y) for x, y in linie])

rgb_split(motiv, 6)
```

- **Ton:** `engrave()`, `halftone()` und `ascii_art()` nehmen eine Funktion `(x, y)` mit Werten 0 … 1, ein 2D-Feld oder ein Bild. 1 ist volle Deckung.
- **Vorbilder** (Technik selbst nachgebaut, kein fremder Code, keine Werke kopiert): [linjal.app/patterns](https://linjal.app/patterns) · [Adam Fuhrer](https://adamfuhrer.com/)
- **Beispiele:** Skizzen 100–117.

## Landschaft, Glas & Plakat

| Funktion | Was entsteht |
|---|---|
| `dither_colors(feld, farben)` | wenige Farben im Punktmuster alter Pixelgrafik, für `image(…, smooth=False)` |
| `hillshade(feld, height, azimuth)` | Schummerung eines Höhenfelds wie auf Wanderkarten |
| `glass_lights(w, h, [(x, y, r), …], form)` | dunkles Glas, dessen Ränder in Farben aufleuchten: Kugel, Stern, Herz, Tropfen (braucht numpy) |

```python
size(800, 800)
feld = [[noise(x * 0.02, y * 0.02) for x in range(200)] for y in range(200)]
image(colorize(hillshade(feld, 40), ["#1d2b3a", "#f4e9d0"]), 0, 0, width, height)
```

- **Vorbild** (Technik selbst nachgebaut, kein fremder Code): [linjal.app/patterns](https://linjal.app/patterns) · Schummerung nach [Horn 1981](https://doi.org/10.1109/PROC.1981.11918)
- **Beispiele:** Skizzen 140–145.

## Glitch & Bild

Bilder absichtlich stören oder in Punkte verwandeln. Eingabe ist ein Bild aus `load_image()`, `snapshot()` oder `colorize()`, Ergebnis ein neues Bild. Braucht numpy und Pillow.

| Funktion | Was entsteht |
|---|---|
| `pixel_sort(bild, key, intervals, angle=90)` | sortierte Abschnitte nach Helligkeit, Farbton, Sättigung oder Kanal; Abschnitte: `"threshold"`, `"edges"`, `"random"`, `"waves"`, `"all"` |
| `channel_shift(bild, dx, dy)` | Rot und Blau rutschen auseinander |
| `slice_shift(bild, amount, slices, chance, blocks)` | Streifen und Blöcke springen zur Seite |
| `SlitScan(depth, axis)` · `.push(bild)` · `.image()` | jede Zeile oder Spalte zeigt einen anderen Moment |
| `stipple(bild, n, w, h)` | n Punkte `(x, y, radius)`, dicht im Dunklen; als SVG und für den Plotter geeignet |

```python
foto = load_image("beispiel:portrait").resize(800)
image(channel_shift(pixel_sort(foto, angle=90), 8), 0, 0, width, height)
```

- **Quellen:** [Pixel-Sortierung, satyarth/pixelsort](https://github.com/satyarth/pixelsort) · [Weighted Voronoi Stippling, Adrian Secord 2002](https://www.cs.ubc.ca/labs/imager/tr/2002/secord2002b/secord.2002b.pdf)
- **Beispiele:** Skizzen 76–78.

## Kolonien, Inseln & kaputte Daten

| Funktion | Was entsteht |
|---|---|
| `SmoothLife(cols, rows, stil)` · `.step()` · `.field()` | Game of Life ohne Kästchen: `"gleiter"`, `"waben"`, `"labyrinth"` (braucht numpy) |
| `EdenGrowth(cols, rows, keime, mutation)` · `.step(n)` · `.traits()` · `.ages()` | Kolonien wie Flechten; jede Zelle erbt ein Merkmal, z. B. den Farbton |
| `percolation(cols, rows, p)` | Inseln aus zufällig offenen Feldern und die Brücke, die alles verbindet |
| `skeleton(form, spacing, prune)` | Mittellinie einer Form samt Abstand zum Rand, auch mit Löchern |
| `jpeg_glitch(bild, schäden, qualität)` | beschädigt wirklich die Bytes einer JPEG-Datei (numpy, Pillow) |
| `data_glitch(bild, menge, crush)` | behandelt das Bild als rohe Bytes (numpy, Pillow) |
| `Datamosh(block, reach, leak)` · `.push(bild)` · `.key()` | das alte Bild fließt mit der Bewegung des neuen (numpy, Pillow) |
| `noise_smear(bild, länge, scale)` | Malerei aus Pixeln, die entlang eines Noise-Feldes verwischt werden (numpy, Pillow) |

```python
size(800, 800)
kolonie = EdenGrowth(200, 200, 6, 0.03)
kolonie.step(30000)
image(colorize(kolonie.traits(), palette("herbst")), 0, 0, width, height)
```

Neue Papierformate für kleine Plots: `size("Postkarte")`, `size("Visitenkarte")`, `size("Quadrat 15")`.

- **Quellen:** [SmoothLife, Stephan Rafler 2011](https://arxiv.org/abs/1111.1567) · [Perkolationsschwelle](https://en.wikipedia.org/wiki/Percolation_threshold) · [Skelett aus Voronoi-Kanten, Ogniewicz & Kübler 1995](https://doi.org/10.1016/0031-3203(94)00105-U) · [Line Integral Convolution, Cabral & Leedom 1993](https://doi.org/10.1145/166117.166151)
- **Beispiele:** Skizzen 150–156.

## Körper, Schrift & Farbharmonien

Was in Processing die Bibliotheken Box2D, toxiclibs, Geomerative, HYPE und Ani leisten. Alles in reinem Python. Der Spickzettel **[Von Processing zu plotart](docs/von-processing.md)** nennt zu jeder Funktion das Gegenstück.

| Funktion | Was sie macht |
|---|---|
| `RigidWorld(gravity, bounds)` · `.box()` · `.circle()` · `.polygon()` · `.wall()` · `.pin()` · `.step()` | starre Körper, die fallen, kippen, stapeln und zusammenstoßen |
| `Physics3D(gravity)` · `.cloth()` · `.sphere()` · `.wind()` · `.step()` · `.mesh()` | Tücher und Federnetze im Raum |
| `line_text(text, x, y, größe, align)` | eingebaute Schrift aus einzelnen Strichen, ohne Schriftdatei, für Plotter und Gravur |
| `text_points(text, x, y, größe, abstand)` | Text als gleichmäßige Punkte mit Richtung |
| `tendrils(punkte, länge, curl, stufen)` | eingerollte Ranken, z. B. für wachsende Schrift |
| `path_length()` · `path_at()` · `path_part()` · `path_points()` | Linien messen, abfahren, teilen, gleichmäßig abtasten |
| `harmony(farbe, art, anzahl)` · `vary_color()` · `sort_colors()` | passende Farben, zufällige Spielarten, sortierte Paletten |
| `arrange(n, art, x, y, größe)` | Raster, Waben, Kreis, Ringe, Spirale, Sonnenblume, Welle, Herz oder eigene Form |
| `keyframes(t, bilder, ease)` · `stagger(t, i, n)` · `oscillate(t, von, bis)` | Werte über die Zeit: Schlüsselbilder, versetzter Start, Schwingung |
| `convex_hull(punkte)` | das Gummiband um alle Punkte |

```python
size(800, 800)
animation(frames=200)
welt = RigidWorld(bounds=(0, 0, width, height))
farben = harmony("#d1495b", "triade", 6)
for i in range(40):
    welt.box(random(100, 700), -i * 50, random(30, 90), 40, random(PI)).data = farben[i % 6]

def draw():
    background("#faf6ee")
    no_stroke()
    for k in welt.step().bodies:
        fill(k.data)
        polygon(k.points)
```

- **Quellen:** [Sequential Impulses, Erin Catto 2006](https://box2d.org/files/ErinCatto_SequentialImpulses_GDC2006.pdf) · [Advanced Character Physics, Thomas Jakobsen 2001](https://gamedeveloper.com/programming/advanced-character-physics) · [OKLab, Björn Ottosson](https://bottosson.github.io/posts/oklab/) · [Geomerative](https://github.com/rikrd/geomerative) · [HYPE](https://github.com/hype/HYPE_Processing)
- **Beispiele:** Skizzen 157–162.

## Galaxien, Städte & Welten

| Funktion | Was entsteht |
|---|---|
| `create_galaxy(n, arms, …)` · `draw_galaxy(g)` | Spiralgalaxie mit Millionen Sternen, Staub und Nebeln; am Prozessor weniger Sterne (braucht numpy) |
| `galaxy_control(g)` | hindurchfliegen mit Maus und Tastatur, Doppelklick fliegt zu einem Stern |
| `g.camera(abstand, neigung, winkel)` · `g.turn(dt)` · `g.stars(n, w, h)` | Kamera, Zeit, einzelne Sterne als Punkte für den Plotter |
| `City(größe, stil, height, harbour, traffic=…)` · `.view(w, h, angle, pitch, zoom)` | Stadt mit Häusern, Türmen, Kränen, Schiffen, Autos und Straßenbäumen; `zoom` ab 2.3 füllt das Blatt; Stile `"raster"`, `"gewachsen"`, `"stern"` |
| `Terrain(cols, rows, art)` · `.image()` · `.rivers()` · `.height` | Gelände, in das Regen Täler schneidet: `"gebirge"`, `"insel"`, `"inseln"`, `"huegel"`, `"schlucht"` (numpy) |
| `planet_image(größe, art, seed=…)` | Planet mit Wolken, Lufthülle und Ringen: `"erde"`, `"wueste"`, `"eis"`, `"lava"`, `"gas"`, `"fremd"` (numpy) |
| `caves(cols, rows)` · `dungeon(cols, rows)` | Höhlen und Verliese, in denen jeder Raum erreichbar ist |
| `cell_outline(raster, zelle)` | Umriss gefüllter Zellen als saubere Linienzüge |

```python
size("A3", landscape=True)
no_fill()
stadt = City(30, "gewachsen", harbour=0.35)
for teil in stadt.view(width, height, angle=0.7):
    fill("white") if teil.closed else no_fill()      # weiße Flächen verdecken, was dahinter liegt
    stroke("#d1495b" if teil.kind == "dach" else "#22333b")
    begin_shape()
    for x, y in teil.points:
        vertex(x, y)
    end_shape(CLOSE) if teil.closed else end_shape()
```

- **Galaxie steuern** (im Live-Modus): ziehen = umkreisen, Mausrad = näher, W A S D = fliegen, Leertaste und C = hoch und runter, Q und E = rollen, Umschalttaste = schneller, X = Stern loslassen.
- **Stadt plotten:** `plotart sketch 272 --plotter --hidden-lines` entfernt verdeckte Linien und legt für jede Stiftfarbe eine Ebene an. Der Regler „Ausschnitt“ wechselt zwischen ganzer Insel und blattfüllender Ansicht.
- **Gehaltene Tasten** in eigenen Skizzen: `if key_is_down("w"):`
- **Vorbilder:** [Galaxcelerate](https://chrisbenjaminsen.com/labs/galaxcelerate) und [Plotropolis](https://plotropolis.app). Nur die Idee stammt von dort, Code und Gestaltung sind eigenständig.
- **Quellen:** [Dichtewellen, Lin & Shu 1964](https://doi.org/10.1086/147955) · [Binäre Raumteilung, Fuchs, Kedem & Naylor 1980](https://doi.org/10.1145/965105.807481) · [Flusserosion, Braun & Willett 2013](https://doi.org/10.1016/j.geomorph.2012.10.008) · [Gelände aus Hebung und Erosion, Cordonnier et al. 2016](https://doi.org/10.1111/cgf.12820) · [Priority-Flood, Barnes et al. 2014](https://doi.org/10.1016/j.cageo.2013.04.024)
- **Beispiele:** Skizzen 270–279.

## Zellautomaten

| Funktion | Was entsteht |
|---|---|
| `Automaton(cols, rows, regel)` · `.step()` · `.field()` · `.paint(x, y)` | 13 Regeln mit Namen (`automaton_rules()`), z. B. `"spiralen"`, `"kaefer"`, `"waldbrand"`, `"chemie"` |
| `FallingSand(cols, rows)` · `.paint(x, y, r, stoff)` · `.rect()` · `.image()` | Sand rieselt, Wasser fließt, Holz brennt, Pflanzen wachsen, Lava erstarrt |
| `Snowflake(größe, vapor, add)` · `.crystals(größe)` | Schneekristalle; `vapor` ist die Feuchte rundherum, `add` der Nachschub je Schritt |
| `sandpile(n, körner)` | Sandhaufen, der bei vier Körnern umkippt, mit überraschend feinem Muster |
| `Automaton3D(n, regel)` · `.mesh(größe)` | Korallen, Kristalle und Tempel im Raum, gezeichnet mit `mesh(*a.mesh(300))` |
| `voxel_mesh(würfel, größe, farben)` | Oberfläche eigener Würfelfelder |

```python
size(800, 800)
animation(frames=400)
a = Automaton(200, 200, "spiralen")            # oder eine eigene Regel: "B2/S/C3"

def draw():
    a.step()
    image(colorize(a.field(), palette("sonnenuntergang")), 0, 0, width, height, smooth=False)
```

- **Eigene Regeln als Text:**
  - `B2/S345/C4`: Geburt bei 2 Nachbarn, Überleben bei 3 bis 5, vier Zustände
  - `R3/T5/C8/M`: Zustände im Kreis, Reichweite 3, Schwelle 5, acht Zustände
  - `R5/B34-45/S34-58`: großer Umkreis mit Bereichen
- **Quellen:** [Regelsammlung von Mirek Wójtowicz](http://www.mirekw.com/ca/ca_rules.html) · [Larger than Life, Evans 2001](https://doi.org/10.46298/dmtcs.2296) · [Schneekristalle, Reiter 2005](https://doi.org/10.1016/j.chaos.2004.06.071) · [Sandhaufen, Bak, Tang & Wiesenfeld 1987](https://doi.org/10.1103/PhysRevLett.59.381)
- **Beispiele:** Skizzen 280–284.

## Shader (GPU)

Ein Fragment-Shader rechnet **jedes Pixel gleichzeitig auf der Grafikkarte**. Damit sind Effekte in Echtzeit möglich, die Form für Form zu langsam wären: fließende Farbfelder, Fraktale, Verzerrungen, Rückkopplung.

```python
sh = create_shader("""
uniform float zoom;
void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = fragCoord / iResolution.xy;
    fragColor = vec4(uv, 0.5 + 0.5 * sin(iTime * zoom), 1.0);
}""")

def draw():
    shader_image(sh, zoom=param("Zoom", 2.0, 0.1, 10.0))   # Regler → Uniform
    fill(255); circle(width / 2, height / 2, 100)          # normal darüber zeichnen
```

- **Schreibweise wie auf [Shadertoy](https://www.shadertoy.com/):**
  - `mainImage()` mit den Uniforms `iResolution`, `iTime`, `iFrame`, `iMouse` und `iChannel0`–`iChannel3`.
  - Viele Shadertoy-Shader laufen ohne Änderung.
  - Wer will, schreibt ein eigenes `void main()`.
- **Funktionen:**
  - `shader_image(sh, x, y, w, h, **uniforms)` zeichnet den Shader als Bild.
  - `apply_shader(sh)` bearbeitet die ganze Leinwand nach; das bisher Gezeichnete ist `iChannel0`.
  - Bilder gehen als `iChannel0=img` hinein.
- **Uniforms:** Zahlen, Vektoren und Farben (`"#ff0080"` wird zu `vec3`) als Schlüsselwörter. Mit `param()` in `draw()` sind sie Regler und mit ◆ keyframe-fähig.
- **Wo es läuft:**
  - **am Computer** über moderngl (`pip install moderngl`, Linux ohne Bildschirm: Pakete `libegl1` und `libgl1-mesa-dri`),
  - **im Browser-Studio und in geteilten Web-Seiten** über WebGL2, ohne Installation.
- **Fehler** im Shader erscheinen mit Zeilennummer im Shader-Text.
- **Ergebnis:** ein normales Bild, also SVG, PNG, Video und Blender wie gewohnt. Der Plotter überspringt es, denn es enthält keine Linien.
- **Neue Skizze mit Shader:** Datei-Menü (Strg/⌘ + O) › „Neuer Shader (GPU)“.

## GPU-Partikel (WebGPU)

Die Grafikkarte bewegt und zeichnet **Millionen Teilchen gleichzeitig**. Dafür nutzt plotart WebGPU, den Nachfolger von WebGL.

```python
size(800, 800)
animation(frames=300, fps=30)
teilchen = create_gpu_particles(1_000_000, start="ring", life=200)
teilchen.curl(0.1, scale=200)                    # Strömung mit Wirbeln
teilchen.attract(400, 400, 0.05, radius=150)     # Anziehung zur Mitte

def draw():
    teilchen.step(2)
    draw_gpu_particles(teilchen, palette("ozean"), background="#05070d", trail=0.9)
```

- **Start:** `"zufall"`, `"kreis"`, `"ring"`, `"mitte"`, eine Punktliste oder ein Bild (die Teilchen behalten dessen Farben).
- **Eigene Kräfte:** `wgsl="fn force(pos: vec2f, vel: vec2f, time: f32, id: u32) -> vec2f { … }"`, siehe Beispiel 124.
- **3D-Fraktale:** `draw_fractal_cloud(form, to=zweite_form, morph=0.5)` setzt ein Fraktal aus beleuchteten Punkten zusammen. Die Idee stammt aus „Point Cloud Fractals“ von Acerola und der [WebGPU-Fassung von ipechman](https://github.com/ipechman/Particles-WebGPU); der Code hier ist neu geschrieben.
- **Wo es läuft:**
  - **am Computer** über [wgpu](https://github.com/pygfx/wgpu-py) (`pip install wgpu`; Windows, macOS, Linux),
  - **im Browser-Studio und in geteilten Web-Seiten**, wenn der Browser WebGPU kann ([Übersicht](https://caniuse.com/webgpu)),
  - **sonst am Prozessor** mit höchstens 150.000 Teilchen. Ein Hinweis erscheint in der Ausgabe, das Bild sieht ähnlich aus.
- **Nachsehen, was rechnet:** `print(gpu_info())`. Die Umgebungsvariable `PLOTART_GPU=cpu` erzwingt den Prozessor.
- **Gleicher Seed, gleiches Bild:** gilt auf demselben Gerät. Zwischen verschiedenen Grafikkarten können sich nach vielen Schritten kleine Unterschiede aufbauen.
- **Ergebnis:** ein Bild (PNG, SVG mit eingebettetem Bild, Video). Der Plotter überspringt es. Riesige Exporte rechnen mit höchstens 8 Millionen Bildpunkten und werden dann vergrößert.

## Kunstdruck

Hochwertige Drucke für das **Fine-Art-Labor**, die **Druckerei** oder den **eigenen Drucker**. plotart rechnet das Bild dafür in voller Druckgröße neu, statt ein kleines Bild zu vergrößern.

**Im Studio:** „Exportieren“ › **Kunstdruck …**

1. Oben wählen, wohin der Druck geht. Dateiart, Farben und Rand stellen sich passend ein.
2. Papier, Rand und auf Wunsch Passepartout wählen. Links ist das fertige Blatt zu sehen.
3. **Druck** und **Mit Papierton** zeigen, wie die Farben auf dem Papier wirken, **Farbwarnung** markiert Farben, die sich im Druck sichtbar ändern.
4. Die Hinweise unter **Prüfung** lesen, dann **Druckdateien erstellen**.

| Ziel | Datei | Warum |
|---|---|---|
| **Fine-Art-Labor** | TIFF mit 16 Bit in Adobe RGB, 300 dpi, mit Papierrand | Labore wollen RGB in Endgröße und wandeln selbst um ([Image Science](https://imagescience.com.au/services/fine-art-printing/how-to-prepare-files), [Brooklyn Editions](https://www.brooklyneditions.com/resources/file-prep)); 16 Bit halten Verläufe glatt |
| **Druckerei** | PDF/X-4 oder PDF/X-1a in Druckfarben (CMYK), 3 mm Beschnitt, höchstens 300 % Farbauftrag | so verlangen es etwa [druck.at](https://cdn.druck.at/sites/default/files/Infoblatt_Druckdatenerstellung.pdf) und [Flyeralarm](https://www.flyeralarm.com/blog/wp-content/uploads/Flyeralarm_Checkliste_Druckdatenerstellung-1.pdf) |
| **Eigener Drucker** | PDF in RGB | der Druckertreiber rechnet selbst um |

- **Scharf in jeder Größe:** Linien, Flächen und Verläufe bleiben im PDF Vektoren, wo es geht. Sonst wird das Bild in Druckauflösung gerechnet; der Grund steht in der Prüfung.
- **Farbprofile:** Zwei freie Profile liegen bei (FOGRA39 für gestrichenes, FOGRA47 für ungestrichenes Papier). Die aktuellen Standards [PSO Coated v3](https://registry.color.org/profile-registry/PSOcoated_v3) und [PSO Uncoated v3](https://registry.color.org/profile-registry/PSOuncoated_v3_FOGRA52) darf plotart nicht mitliefern, das Fenster holt sie auf Knopfdruck von der ICC-Seite. Eigene Profile, etwa vom Papierhersteller, lassen sich dazuladen. Alle liegen im Skizzen-Ordner unter `.plotart/profile`.
- **Edition:** Nummer (z. B. 3/25), Künstlerexemplare und Feld für die Unterschrift unter dem Bild, dazu auf Wunsch ein **Echtheitszertifikat** je Exemplar und ein **Verzeichnis der Auflage** für Excel. Beide tragen denselben Prüfcode aus Skizze, Seed und Reglern.
- **Probedruck:** ein A4-Blatt mit einem Ausschnitt in Originalgröße, mehreren Helligkeiten und Farbfeldern, bevor das große Blatt in Auftrag geht.
- **Nichts wird verschickt:** plotart speichert nur Dateien. Hochladen und bestellen machst du selbst.

**Auf der Kommandozeile:**

```bash
python3 -m plotart druck 240 --papier "30 × 40 cm" --rand 40                    # TIFF fürs Labor
python3 -m plotart druck 241 --ziel druckerei --format x4 --profil fogra39      # PDF für die Druckerei
python3 -m plotart druck 243 --exemplar 1/25 --name "Name" --beschriftung bleistift --zertifikat alle --verzeichnis
python3 -m plotart druck --profil-holen fogra51                                 # aktuelles Profil laden
```

**Grenzen:**

- Die Druckvorschau ist nur so genau wie der Bildschirm. Ein kalibrierter Bildschirm und ein Probedruck geben Sicherheit.
- Die PDF/X-Dateien wurden mit freier Software geprüft, nicht mit einem Druckerei-Prüfprogramm wie Adobe Preflight. Beim ersten Auftrag den Datencheck der Druckerei mitbestellen.
- Der Kunstdruck braucht Pillow und numpy (`pip install -e ".[full]"`) und läuft in der Desktop-Version, nicht in der Web-App.

**Beispiele:** 240–243.

## Plotten, Laser & 3D-Druck

> Die Geräte-Ansteuerung ist bisher **nur an simulierten Steuerungen getestet**, noch nicht an echten Geräten.

**Im Studio: der Bereich „Plotter“.** Links liegt das Blatt so, wie es gezeichnet wird, auf Wunsch in echter Größe. Rechts führen sechs Schritte vom Werk zum fertigen Blatt:

| Schritt | Was du dort einstellst |
|---|---|
| **Werk** | das offene Werk, eine SVG-Datei aus einem anderen Programm oder ein Testblatt (Maßstab, Stiftbreite, Tempo, Stifthöhe). Fotos und Shader lassen sich in Schraffur übersetzen, das ist immer eine **Annäherung**. |
| **Blatt** | Papier, Ausrichtung, Rand, Größe und Lage. Was über den Rand ragt, wird abgeschnitten und gemeldet. |
| **Stifte** | ein Durchgang je Farbe oder je Ebene, Reihenfolge, Name, Tempo und Stifthöhe je Stift, mehrere Farben mit einem Stift, Stift-Sets, Passkreuze |
| **Linien** | Flächen füllen, Einstrich-Schrift, verdeckte Linien, kürzere Wege, doppelte Linien, Vereinfachen. Die ersparte Leerfahrt steht darunter. |
| **Gerät** | Plotter oder Laser, Anschluss, Lage am Gerät, Stifthöhe einstellen, Umriss abfahren |
| **Prüfen** | was am Papier anders wird: Flächen ohne Füllung, zu dünne Linien, winzige Striche, zu viel Tinte, Linien außerhalb; dazu Dauer und Strecke |

- **Als Datei:** SVG in Millimetern (eine Ebene je Stift), eine SVG je Stift, G-Code oder die Simulation als Web-Seite.
- **Vorlagen** merken sich Papier, Stifte, Linien und Gerät unter einem Namen.
- **Aufräumen ändert das Bild nicht sichtbar:** Linien weichen höchstens 0,02 mm ab, nur gleiche Linien desselben Stifts entfallen, die Reihenfolge der Stifte bleibt. „Genau wie im Werk“ behält auch die Reihenfolge der Linien.
- **Zeichnen …** startet erst nach deiner Bestätigung, beim Laser tippst du „laser“. **Stoppen** geht immer, auch wenn ein anderer Bereich offen ist.
- Ohne Gerät gibt es den **Probelauf**. Für echte Geräte einmalig `pip install pyserial` ausführen.
- Dateien für **Laser, Schneideplotter und 3D-Druck** speicherst du unter „Exportieren“.

**Auf der Kommandozeile** geht alles ebenso:

**Direkt plotten** (AxiDraw, iDraw, Geräte mit GRBL 1.1):

```bash
python3 -m plotart plot --geraete                                # alle Geräte anzeigen
python3 -m plotart plot 181 --vorschau plot.html                 # Simulation Strich für Strich, mit Zeiten
python3 -m plotart plot 181 --anschluss simulation               # Probelauf ohne Gerät
python3 -m plotart plot 03 --papier A3 --rand 20 --svg blatt.svg # auf A3 mit Rand, als SVG in Millimetern
python3 -m plotart plot zeichnung.svg --papier A4                # eine fremde SVG-Datei aufs Blatt bringen
python3 -m plotart plot --testblatt breite --anschluss COM3      # Testblatt: massstab, breite, tempo, hoehe
python3 -m plotart plot 181 --geraet axidraw-a4 --anschluss COM3 # wirklich zeichnen
python3 -m plotart plot 06 --geraet axidraw-a3 --fuellung schraffur --stiftfarben 4
python3 -m plotart plot 183 --geraet grbl-laser --schneiden 80 5 2 --ritzen 15 40 --gravieren 25 60
```

- **Start nur durch dich:** Du bestätigst jeden Lauf im Terminal mit „start“, beim Laser mit „laser“.
- **Während der Arbeit:** `p` = Pause, `w` = weiter, `s` oder Strg+C = sofort stoppen, jeweils mit Enter. Bei mehreren Farben wartet das Gerät auf den Stiftwechsel.
- **Prüfung vorab:** Was nicht auf die Arbeitsfläche passt, wird abgelehnt. `--rahmen` fährt nur den Umriss ab, Stift oben bzw. Laser aus.
- **Einstellungen:** Arbeitsfläche, Tempo, Stifthöhe, Lage, G-Code-Datei: `python3 -m plotart plot --help`. Direkt plotten braucht `pip install pyserial`.
- **Selbst gebauter Plotter:** [docs/plotter-selbstbau.md](docs/plotter-selbstbau.md)

**Für den Stift:**

```python
stroke_text("Grüße aus Wien", 20, 40, 10, "schreibschrift")        # Einstrich-Schrift, eine Linie je Strich
fill_lines(circle_shape(100, 100, 60), "spirale", 1.5)             # schraffur, kreuz, spirale, konturen, punkte
```

| Funktion | Was |
|---|---|
| `stroke_text(s, x, y, size, font, align)` | Text in einer Einstrich-Schrift, mit Umlauten, ß, € und griechischen Buchstaben |
| `stroke_text_paths(…)` · `stroke_fonts()` | nur die Linien · Namen der zehn Schriften |
| `fill_lines(form, style, spacing, angle, inset)` | Form mit Strichen füllen, Löcher bleiben frei; „konturen“ braucht shapely |
| `trim(rand)` | schneidet alles bisher Gezeichnete am Rand ab, in den Einheiten der Leinwand (bei `size("A4")` in mm); Linien enden genau dort, Hintergrund, Bilder und Texte bleiben |

**Linienstile:** Alle Funktionen geben Punktlisten zurück, eine je Strich, zum Zeichnen mit `polyline()`.

| Funktion | Was |
|---|---|
| `line_band(weg, breite, linien, closed)` | Band aus parallelen Linien, das sich in jeder Kehre um einen Punkt dreht |
| `loop_path(spalten, zeilen)` | geschlossener Zufallsweg durch alle Felder eines Rasters, z. B. für `line_band()` |
| `cloth_lines(w, h, lines, depth, size, drift)` | Faltenwurf; gleicher `seed` und je Stift etwas mehr `drift` lassen den Stoff schillern |
| `bow_hatch(form, (oben, unten), bend, angle)` | gebogene Schraffur, zu einem Zickzack verbunden; `form` ist eine Punktliste oder eine Funktion, etwa die Helligkeit eines Bilds |
| `multi_truchet(spalten, zeilen, cell, levels, lines, split, caps)` | Truchet-Bögen in mehreren Größen mit gleichem Linienabstand |
| `nest_polygon(form, abstand, spiral)` | Vieleck, das sich nach innen wiederholt, auf Wunsch in einem Strich |
| `clip_lines(linien, form, "innen")` | Linien an einer Form abschneiden, `"aussen"` spart die Form aus |
| `pen_colors("stabilo-88", 6)` · `pen_sets()` | ungefähre Farben eines Stift-Sets · Namen der Sets |

```python
size("A5")
no_fill()
blend_mode(MULTIPLY)                                               # Farben mischen sich wie Tinte
for i, farbe in enumerate(["#33bfc9", "#a04cc0", "#2f2aa0"]):
    stroke(farbe)
    for linie in cloth_lines(width, height, 120, 1.2, 0.2, seed=7, drift=i * 0.04):
        polyline(linie)
```

**Beispiele:** 180–182 und 250–260. Mehrstufige Truchet-Muster stammen von [Christopher Carlson (Bridges 2018)](https://archive.bridgesmathart.org/2018/bridges2018-39.html), hier mit eigener Geometrie aus Viertelkreisen.

**Für echte Stifte:** im Studio im Fenster „Zeichnen“ oder auf der Kommandozeile:

```bash
python3 -m plotart plot --stiftsets                                          # bekannte Stifte
python3 -m plotart plot 259 --stiftset stabilo-88 --vorschau karte.html      # Mischkarte für deine Stifte
python3 -m plotart plot 252 --stiftset stabilo-88 --hell-zuerst --passkreuze
python3 -m plotart plot 252 --stifte 2,3 --ab-linie 120                      # nach einem Stopp weiterzeichnen
```

- **`--hell-zuerst`** beginnt mit dem hellsten Stift, damit keine Spitze dunkle Tinte aufnimmt.
- **`--passkreuze`** zeichnet mit jedem Stift Kreuze in die Ecken. Liegen sie übereinander, sitzt der Stift richtig.
- **`--durchgaenge 2`** zeichnet jede Linie hin und zurück. Das deckt bei Gelstiften gleichmäßiger ([Evil Mad Scientist](https://wiki.evilmadscientist.com/Pens_for_AxiDraw)).
- **Papier-Warnung:** Liegen an einer Stelle mehr als drei volle Schichten Tinte, sagt plotart, wo. Die Grenze ist ein Erfahrungswert, kein Messwert.
- **Stiftbreiten:** [STABILO point 88](https://www.stabilo.com/uk/products/writing/fineliners-felt-tip-pens/stabilo-point-88) · [Pigma Micron](https://www.jetpens.com/blog/Sakura-Pigma-Micron-Pens-A-Comprehensive-Guide/pt/932) · [Pilot G2 und POSCA](https://www.austingallery.org/blog/best-pens-for-pen-plotters-2026). Die Farben der Sets sind nach Augenmaß gewählt.

Die Schriften beruhen auf den **Hershey Fonts** (A. V. Hershey, U.S. National Bureau of Standards; Format von James Hurt, Cognition, Inc.).

**Dateien für andere Maschinen:**

| Befehl | Ergebnis |
|---|---|
| `sketch 183 --laser` | SVG in mm: gefüllte Flächen gravieren (schwarz), blaue Linien ritzen, rote schneiden; innen vor außen, doppelte Kanten nur einmal. Andere Linienfarben werden geritzt, `--alles-schneiden` schneidet sie. |
| `… --schnittbreite 0.15` | gleicht die Breite des Strahls aus (braucht shapely) |
| `sketch 06 --schneiden` | SVG für Schneideplotter: Konturen, eine Ebene je Folienfarbe, überlappende Formen verschmolzen (braucht shapely); `--spiegeln` für Bügelfolie |
| `sketch 184 --stl 120` | 3D-Formen als STL, längste Seite 120 mm. Zum Neigen der Ansicht `camera()` nehmen, `rotate_x()` kippt auch den Druck. |
| `sketch 185 --relief-stl 100` | Bild als Relief, hell = hoch; `--lithophanie` macht Dunkles dick |

## Live-Verbindung: cables und TouchDesigner

Im Studio das **Zahnrad** öffnen, dann **Verbindungen**. plotart legt dort die Dateien für das andere Programm an und erklärt die Schritte. Der Bereich **Verbinden** rechts neben dem Bild zeigt, wer gerade verbunden ist.

| Richtung | Was läuft |
|---|---|
| plotart → Programm | Bild als Textur, alle Linien und 3D-Körper als Geometrie, Werte aus `osc_send()`, Seed und Takt |
| Programm → plotart | Regler, Seed, Abspielen, Werte für `osc()`, Bilder für `live_image()` |

```bash
python3 -m plotart cables                  # Ordner mit fünf Patches und acht Bausteinen für cables
python3 -m plotart touchdesigner --live    # Skript, das in TouchDesigner den Baustein „plotart“ baut
python3 -m plotart live 170                # Skizze ohne Studio laufen lassen, etwa für eine Installation
```

```python
bild = live_image("cables")                # das laufende Bild aus cables oder "touchdesigner"
if bild:
    image(bild, 0, 0, width, height)
```

- **Einstieg von null:** [docs/cables.md](docs/cables.md) · [docs/touchdesigner.md](docs/touchdesigner.md)
- **Stand der Prüfung:** mit cables 0.9.0 ausprobiert; das Skript für TouchDesigner ist bisher nur an einer Nachbildung getestet.
- **Eigene Programme anbinden:** Das Protokoll (WebSocket, JSON) steht in [docs/live-verbindung.md](docs/live-verbindung.md).
- **Sicherheit:** Verbinden dürfen sich nur Programme auf demselben Computer, im WLAN nur mit Token. Fremde Web-Seiten werden abgewiesen. Code ausführen kann über die Verbindung niemand.

## Andere Programme: Zeichnen, Musik, Spiele, VS Code, LEDs

Einrichten im Studio unter **Zahnrad › Verbindungen**, das offene Werk bearbeiten rechts unter **Verbinden**. Anleitungen, Beispiele und der Stand der Prüfung für jedes Programm: [docs/programme.md](docs/programme.md).

```bash
python3 -m plotart verbinden               # Liste der Programme
python3 -m plotart verbinden godot         # Dateien für ein Programm anlegen (figma, ableton, max, unity, unreal, godot, vscode, arduino)
python3 -m plotart live 222 --leds usb:COM5            # LED-Streifen ohne Studio
python3 -m plotart studio --osc-in 9000 --osc-out 127.0.0.1:9001,127.0.0.1:9002
```

```python
leds([hsb(i * 6, 90, 100) for i in range(60)])         # Farben an einen LED-Streifen
apply_edits("blume_aenderungen.json")                  # Änderungen aus dem Zeichenprogramm, setzt das Studio selbst ein
```

- **Echt getestet:** Inkscape 1.2, Godot 4.5 und VS Code (als code-server)
- **Nur nachgestellt getestet:** Illustrator, Affinity, Figma, Ableton Live, Max, Unity, Unreal und die Boards

## TouchDesigner & OSC

```bash
python3 -m plotart studio --osc-in 9000 --osc-out 127.0.0.1:9001
```

- **Fernsteuerung** per OSC: `/param/<Name>`, `/seed`, `/random`, `/play`, `/pause`, `/live`.
- **In Skizzen:** `osc("/td/level", 0)` liest Werte, `osc_send("/plotart/x", wert)` schickt sie zurück.
- **Als Textur in TouchDesigner:** `python3 -m plotart touchdesigner` schreibt die Callbacks-Datei für einen Script TOP.
- Anleitung, Begriffe und Lernpfad: **[docs/touchdesigner.md](docs/touchdesigner.md)**.

## Live & VJ

Für Auftritte und Installationen: Im Studio **Interaktiv** einschalten (Taste I). Darunter erscheint die Live-Leiste.

- **♻ Live-Code:** Code-Änderungen werden übernommen, während die Skizze läuft.
  - Funktionen und Klassen werden ausgetauscht; Variablen nur, wenn ihre Zeile geändert wurde oder von einer geänderten Zeile abhängt.
  - `setup()` läuft nicht erneut, `frame_count` zählt weiter. **↺ Neustart** beginnt von vorn.
  - Ein Tippfehler hält nichts an: Die Zeile wird markiert, die letzte funktionierende Fassung läuft weiter.
  - Regler wirken auch auf `param()`-Variablen außerhalb von `draw()`.
- **Takt:** In der Skizze stehen `bpm`, `beat` (Schläge als Kommazahl), `beat_phase` (0 … 1) und `bar` (Takt) bereit.
  - `tempo(128)` legt das Tempo fest; im Export und in der Vorschau läuft der Takt danach.
  - `on_beat(n)` wird bei jedem Schlag aufgerufen, `beat_pulse(5)` blitzt auf dem Schlag auf.
  - Live kommt der Takt wahlweise aus der Skizze, aus **Tap** (Knopf oder Taste T) oder aus **Ableton Link** (Ableton Live, Bitwig, Traktor, Handy-Apps im selben Netz).
- **📺 Ausgabe:** öffnet ein eigenes Fenster für Beamer oder zweiten Bildschirm.
  - Es zeigt die Skizze scharf in voller Auflösung, auch bei normaler Wiedergabe.
  - **F** oder Doppelklick: Vollbild; **S** in Chrome/Edge: Vollbild auf dem anderen Bildschirm.
- **Video an andere Programme** (nur am Computer):
  - **NDI** für OBS, Resolume, TouchDesigner (NDI In TOP), vMix, auch über das Netzwerk.
  - **Spout** (Windows) für die GPU-Weitergabe an Resolume, TouchDesigner und OBS.

```bash
pip install -e ".[live]"      # Ableton Link und NDI
pip install -e ".[spout]"     # Spout – SpoutGL gibt es bisher für Python 3.11 bis 3.13
```

- **Beispiele:** 60 (Visuals im Takt), 61 (Live-Coding: der Zustand bleibt).

## Andere Sprachen im Studio: p5.js, TypeScript, Three.js, Processing, R, Kotlin, Hydra, OpenSCAD und openFrameworks

Über die Sprachwahl oben im Studio (**Python (plotart)**, **Processing (Java)**, **p5.js (JavaScript)**, **R**, **Kotlin**, **Hydra**, **OpenSCAD**, **openFrameworks**, **TypeScript**, **Three.js**) lassen sich Sketches in der jeweiligen Sprache schreiben, öffnen (`.pde`, `.js`, `.R`, `.kt`, `.hydra.js`, `.scad`, `.cpp`, `.ts`, `.three.js`) und speichern. Jede Sprache behält ihren eigenen Code; unter „Beispiele“ stehen passende Beispiele.

### p5.js

- **Läuft direkt im Browser**, auch am iPad und in der Browser-Version – ohne Server. p5.js 1.11 ist mitgeliefert, es braucht kein Internet.
- **Abgeschirmt:** Der Sketch läuft in einem eigenen Rahmen (`sandbox`), ohne Zugriff auf das Studio.
- **Regler:** `plotart.param("Anzahl", 40, 5, 200)` erzeugt einen Regler (auch Farben `"#1f5fbf"`, Schalter `true`, Auswahl `["a", "b"]`).
  - In `draw()` abgefragt, wirkt er sofort, ohne Neustart; in `setup()` abgefragt, startet der Sketch neu.
- **Seed:** gilt für `random()` und `noise()` – derselbe Seed ergibt dasselbe Bild; die Pfeile neben dem Seed blättern durch die Varianten.
- **Fehler** erscheinen mit Zeilennummer, `console.log()` in der Konsole.
- **Export:** PNG des aktuellen Bildes; **Video aufnehmen** nimmt eine WebM-Datei auf.
- **Dateien:** `loadImage("foto.jpg")`, `loadTable()`, `loadSound()` usw. lesen aus dem Bereich „Daten“.
- **Erweiterungen** lädt das Studio, sobald ihre Befehle im Code vorkommen. Der Bereich **„Bibliotheken“** zeigt sie mit je einem kleinen Beispiel:

| Erweiterung | Befehle | Herkunft |
|---|---|---|
| Ton und Musik | `p5.Oscillator`, `p5.PolySynth`, `p5.FFT`, `loadSound()` | [p5.sound](https://github.com/processing/p5.js-sound), LGPL 2.1, mitgeliefert |
| Spielfiguren | `createFigure()`, `createGroup()`, `createLevel()`, `pixelArt()`, `keys.down("left")`, `world.camera` | eigener Code, Physik von Matter.js |
| Physik | `Matter.Engine`, `Matter.Bodies` … | [Matter.js](https://github.com/liabru/matter-js), MIT, mitgeliefert |
| Pinsel und Schraffur | `brush.set()`, `brush.hatch()` … (braucht `WEBGL`) | [p5.brush](https://github.com/acamposuribe/p5.brush), MIT, mitgeliefert |
| Filmkorn | `applyMonochromaticGrain()` … | [p5.grain](https://github.com/meezwhite/p5.grain), MIT, mitgeliefert |
| Hydra | `new Hydra({ … })` | wird beim ersten Mal aus dem Netz geladen |

- **Andere Bibliothek:** Zeile `// @lib https://cdn.jsdelivr.net/npm/…` an den Anfang schreiben. Der Code läuft wie der Sketch abgeschirmt.
- **Nicht dabei:** p5play (eigene Lizenz) und p5.collide2D (nur nichtkommerziell). Dafür gibt es die Spielfiguren.

### TypeScript

[TypeScript](https://www.typescriptlang.org) ist JavaScript mit Typen. Tippfehler und falsche Werte fallen auf, bevor sie im Bild landen.

- **Zeichnen wie mit p5.js:** `createCanvas()`, `circle()`, `random()` und die Erweiterungen von p5.js, dazu Typen wie `p5.Vector` und `p5.Image`. Mit `import * as THREE from "three"` wird daraus eine 3D-Skizze.
- **Prüfung:** Das Studio übersetzt den Code sofort und prüft danach die Typen. Hinweise stehen auf Deutsch mit Zeilennummer in der Konsole, das Bild läuft trotzdem. `// @strict` am Anfang schaltet die strenge Prüfung ein.
- **Vorschläge:** Strg+Leertaste zeigt passende Befehle, auch in p5.js und Three.js.
- **Regler, Seed, PNG, Video** wie bei p5.js. **Als Web-Seite speichern** schreibt eine einzige HTML-Datei, die ohne Studio und ohne Internet läuft.
- **Eine Datei je Skizze.** Pakete von außen gehen mit voller Adresse: `import x from "https://esm.sh/…"` (braucht Internet).
- **Fassung:** TypeScript 6.0. Neuere Fassungen (ab 7) sind Programme für den Computer und laufen nicht im Browser.

### Three.js

[Three.js](https://threejs.org) zeichnet 3D-Szenen mit Kamera, Licht und Material. Fassung 0.188 ist samt den meisten [Zusätzen](https://threejs.org/docs/#examples/en/controls/OrbitControls) mitgeliefert und braucht kein Internet.

```js
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const { width, height } = plotart.size(1080, 1350);       // Bildgröße in Pixeln
```

- **Beispiele aus dem Netz** laufen meist unverändert, auch mit `window.innerWidth` und Adressen von unpkg oder jsDelivr: Das Studio nimmt dafür das mitgelieferte Three.js.
- **Regler:** `plotart.param()` in der Bildschleife wirkt sofort, sonst startet die Szene neu. Der **Seed** gilt für `Math.random()`, auch innerhalb von Three.js.
- **Maus:** mit `OrbitControls` drehen und zoomen.
- **Bilder und Modelle** aus dem Bereich „Daten“: `new THREE.TextureLoader().load("foto.jpg")`, `new GLTFLoader().load("figur.glb", …)`.
- **Nach plotart** übernimmt die Ansicht der Kamera als Python-Skizze. Verdeckte Flächen fallen weg, aus Kanten werden Linien für Plotter, SVG und Druck. Dabei sind Flächen (`Mesh`, `InstancedMesh`), nicht aber Linien, Punkte, Schatten und Verformungen aus eigenen Shadern.
- **Export:** PNG, WebM-Video, **GLB** (zum Beispiel für Blender), **STL** (längste Seite 80 mm) und Web-Seite.
- **Nicht dabei:** `three/webgpu`, TSL und Zusätze mit WebAssembly (Draco, Basis, Physik).

Neue Fassungen von Three.js und TypeScript packt `tools/build_ts_vendor.mjs`, die Anleitung steht am Anfang der Datei.

### Hydra

[Hydra](https://hydra.ojack.xyz) von Olivia Jack erzeugt Live-Visuals aus Befehlsketten: `osc(20).kaleid(6).out()`.

- Läuft im Browser, auch am iPad. Hydra selbst (AGPL 3.0) lädt der Browser beim ersten Mal von [npm/jsDelivr](https://www.jsdelivr.com/package/npm/hydra-synth) und prüft die Datei; es ist nicht Teil von plotart.
- **Regler:** `osc(() => plotart.param("Streifen", 14, 1, 60))`. Mit den Pfeilen `() =>` wirkt der Regler sofort.
- **Eigene Bilder und Videos:** `s0.initImage("foto.jpg")`, `s0.initVideo("film.mp4")` aus dem Bereich „Daten“. `a.fft[0]` hört auf das Mikrofon.
- **Export:** PNG und WebM-Video.

### OpenSCAD

[OpenSCAD](https://openscad.org) beschreibt 3D-Modelle als Code.

- **Ohne Installation:** Der Browser lädt beim ersten Mal [openscad-wasm](https://github.com/DSchroer/openscad-wasm) (rund 14 MB, GPL 2.0). Ein installiertes OpenSCAD wird für `text()` verwendet; gefunden wird es von selbst oder über `PLOTART_OPENSCAD`.
- **Regler** entstehen aus den Zahlen am Anfang, genau wie im [Customizer](https://en.wikibooks.org/wiki/OpenSCAD_User_Manual/Customizer): `breite = 20; // [5:50]`. Eine Variable `seed` bekommt den Seed des Studios.
- **Ansicht:** mit der Maus drehen, zoomen; Darstellung, Farbe und Perspektive sind ebenfalls Regler.
- **Animation:** Kommt `$t` im Code vor, rechnet das Studio so viele Bilder, wie neben „Ausführen“ steht.
- **Export:** STL, bei flachen Modellen SVG, dazu PNG und Video. **Nach plotart** legt das Modell als Datei ab und schreibt eine Skizze mit `load_mesh()`, zum Beispiel für den Plotter.

### openFrameworks

[openFrameworks](https://openframeworks.cc) (MIT) ist ein C++-Baukasten für Kreative.

- **Voraussetzung:** openFrameworks von der [Download-Seite](https://openframeworks.cc/download/) entpacken und einrichten. Liegt es nicht an einem üblichen Ort, den Ordner in `PLOTART_OF` angeben. Unter Windows die MSYS2-Fassung nehmen (Ordner von MSYS2 bei Bedarf in `PLOTART_MSYS2`).
- **Erster Start:** übersetzt openFrameworks selbst, das kann mehrere Minuten dauern. Danach braucht eine geänderte Skizze einige Sekunden, ein bewegter Regler keine neue Übersetzung.
- **Regler und Seed:** `plotart::param("Linien", 60, 10, 200)`, `plotart::color()`, `plotart::choice()`, `plotart::seed()`; `plotart::still()` für ein einzelnes Bild. Die Skizze ist eine Datei mit `class ofApp`.
- **Addons:** `#include "ofxGui.h"` genügt, wenn das Addon in `addons/` liegt.
- **Getestet** mit openFrameworks 0.12.1 unter Linux; unter Windows und macOS noch nicht.

### R

- **Am Computer** läuft das Skript mit dem installierten R (`Rscript`, wird auch ohne PATH gefunden, sonst `PLOTART_RSCRIPT`).
- **In der Browser-Version** (auch am iPad) läuft R über [webR](https://docs.r-wasm.org/webr/latest/) – R als WebAssembly, Pakete wie ggplot2 werden beim ersten `library()` nachgeladen.
- `plotart_param("Anzahl", 60L, 5L, 400L)` erzeugt Regler (auch Farben, Schalter, `options = c(…)` für eine Auswahl); `plotart_canvas(800, 800)` legt die Bildgröße fest.
- **Seed** gilt für `runif()`, `rnorm()` und Co.; ggplot-Grafiken werden automatisch gezeichnet, jede Grafik-Seite wird ein Bild.
- **Fehler** erscheinen mit Zeilennummer, Ausgaben von `cat()`/`print()` in der Konsole.
- **Beispiele:** Basisgrafik, [aRtsy](https://koenderks.github.io/aRtsy/) (Strömungslinien) und ggplot2 (Phyllotaxis-Spirale). Pakete einmalig in R installieren: `install.packages(c("ggplot2", "aRtsy"))`.

### Kotlin

Kotlin-Programme zeichnen mit **[gȧrt](https://github.com/igr/gart)** von Igor Spasić (BSD-2-Clause) und der Grafikbibliothek **[Skia](https://skia.org)** ([Skiko](https://github.com/JetBrains/skiko), Apache 2.0). gȧrt bringt unter anderem Marmorieren, Pinsel, Strömungslinien, Rauschen, Farbpaletten, Attraktoren und Halbton mit ([Übersicht](https://github.com/igr/gart/blob/main/docs/features.md)).

- **Voraussetzung:** Java 21 oder neuer. plotart findet es auch ohne PATH, zum Beispiel das Java von IntelliJ IDEA; sonst den Pfad in `PLOTART_JAVA` angeben. Kotlin und Gradle müssen nicht installiert sein.
- **Erster Start:** plotart lädt einmalig rund 75 MB (Kotlin-Compiler, Skia, Schriften; mit Prüfsummen) und übersetzt gȧrt. Danach geht alles ohne Internet, ein geändertes Programm braucht meist wenige Sekunden, ein bewegter Regler keine neue Übersetzung.
  - Der Ordner dafür ist `%LOCALAPPDATA%\plotart\kotlin` (Windows), `~/Library/Caches/plotart/kotlin` (Mac) oder `~/.cache/plotart/kotlin` (Linux); anderer Ort: `PLOTART_KOTLIN_DIR`. Er lässt sich jederzeit löschen.
- **Regler:** `param("Anzahl", 60, 5, 400)`, auch mit Kommazahlen, `true`/`false`, Text oder `listOf("a", "b")`; `colorParam("Farbe", "#1f5fbf")` für Farben. Die Regler von gȧrt selbst (`pi()`, `pf()`, `ps()`) erscheinen ebenfalls.
- **Seed:** gilt für `Random`, `Math.random()` und `shuffled()`; `seed` liefert die Zahl. Ausnahme: `ThreadLocalRandom` und Zufall in mehreren Threads.
- **Bild oder Animation:** `gart.window().showImage(g)` und `gart.saveImage(g)` liefern ein Bild, `gart.window().show { c, d, f -> … }` eine Animation. Das Feld neben „Ausführen“ legt die Anzahl der Bilder fest.
- **Fertige gȧrt-Programme** laufen unverändert, solange sie aus einer Datei bestehen. Statt eines Fensters erscheint das Bild im Studio; Tastatur und Maus gibt es dabei nicht. Programme ohne eigenen gȧrt-Import bekommen die wichtigsten Importe automatisch.
- **Beispiele:** Kreise, Marmorpapier, Strömung mit Buntstift, Pendelwelle (Animation). Kotlin läuft nur am Computer, nicht in der Browser-Version.

```bash
python3 -m plotart kotlin bild.kt -s 7 -p Anzahl=80    # Bilder nach output/bild_7/
```

### Processing

- **Ausführen** startet den Sketch mit dem installierten Processing (ab Version 4.4; ältere über `processing-java`).
  - Die Bilder kommen ins Studio, Animationen laufen im gewohnten Player; das Feld neben „Ausführen“ legt die Anzahl der Bilder fest.
  - Der Seed gilt auch hier: `random()` und `noise()` liefern beim selben Seed dieselben Bilder.
  - Fehler erscheinen mit Zeilennummer; ein abgestürzter Sketch hinterlässt kein offenes Fenster.
  - Processing wird automatisch gefunden (auch ohne PATH) oder über die Umgebungsvariable `PLOTART_PROCESSING`.
- **Bibliotheken:** Der Bereich **„Bibliotheken“** zeigt das offizielle Verzeichnis von Processing mit Suche.
  - **Installieren** legt die Bibliothek in den Ordner `libraries` deines Processing-Skizzenbuchs, dort findet sie auch Processing selbst. **Entfernen** verschiebt sie nach `libraries/old`.
  - **Verwenden** schreibt die `import`-Zeilen, **Beispiele** öffnet mitgelieferte Skizzen der Bibliothek.
  - Fehlt beim Ausführen eine bekannte Bibliothek, bietet das Studio die Installation an.
  - Die Bibliotheken stammen von ihren Autorinnen und Autoren und haben eigene Lizenzen; plotart liefert keine mit.
- **Dateien** aus dem Bereich „Daten“ stehen als `data/` bereit: `loadImage("foto.jpg")`.
- **⇄ nach plotart** überträgt den Sketch nach plotart-Python, auch in der Browser-Version:
  - Typen, Schleifen, Arrays, `ArrayList`, `PVector`, Klassen (Felder werden zu `self.…`), Casts, `?:`, Ereignis-Funktionen (`mousePressed()` → `mouse_pressed()`),
  - Ganzzahl-Division wie in Java (`k / 2` → `k // 2`), `global` wo nötig,
  - was sich nicht sicher übertragen lässt, steht als Hinweis oben im Code.
- **Beispiele:** drei Processing-Sketches unter „Beispiele …“, sobald Processing gewählt ist; der dritte braucht die Bibliothek toxiclibs.

```bash
python3 -m plotart pde mein_sketch.pde          # → mein_sketch.py (plotart)
python3 -m plotart pde mein_sketch.pde --run    # mit Processing ausführen, Bilder nach output/
```

## Algorithmische Kunst: vom Konzept zum Werk

1. **Konzept:** Der Docstring der Skizze ist ihr Konzept. Die erste Zeile ist der Titel, der Rest die Philosophie. Das Studio zeigt beides im Feld **Konzept**.
2. **Algorithmus:** Wenige, tiefe Regler; der Rest entsteht aus Seed, Noise und Regeln.
3. **Seeds erkunden:** Mit den Pfeilen neben dem Seed (Alt + ←/→) Variante für Variante durchgehen, Varianten-Raster, Favoriten.
4. **Teilen:** **„Exportieren › Web-Seite“** erzeugt eine einzige HTML-Datei mit Seed-Navigation, Reglern und PNG/SVG-Download (Python läuft im Browser).

**Musterwerk:** „Geordnete Unruhe“ (Beispiel 32), entstanden mit dem *algorithmic-art*-Skill:
- [Philosophie](docs/algorithmic-art/geordnete-unruhe.md)
- [p5.js-Viewer](docs/algorithmic-art/geordnete-unruhe.html)

Weitere Python-Bibliotheken und wie sie mit plotart zusammenspielen (py5, vsketch/vpype, shapely, trimesh …): **[docs/bibliotheken.md](docs/bibliotheken.md)**. Umsteiger von Processing: **[docs/von-processing.md](docs/von-processing.md)**.

## Die Studio-Oberfläche

- **Links** steht der Code (oder die Bausteine), **in der Mitte** das Bild, **rechts** wechselt eine Leiste zwischen Reglern, Favoriten, Daten und Export. Die Trennlinien lassen sich ziehen; ein Klick auf den aktiven Bereich klappt ihn zu.
- **Bild:** Mausrad oder + / − zoomt, Ziehen verschiebt, 0 zeigt wieder alles. Die Lineale messen in der Einheit der Skizze (px oder mm).
- **Regler:** Der Wert lässt sich anklicken und eintippen, ein Doppelklick auf den Regler stellt den Standardwert her.
- **Fehler** stehen über dem Bild und in der Konsole. Ein Klick darauf springt zur Zeile im Code.
- **Version:** Rechts unten steht die Version, ein Klick zeigt „Was ist neu“. Dieselbe Liste: **[plotart/CHANGELOG.md](plotart/CHANGELOG.md)**.
- **Aussehen:** hell, dunkel oder wie das System (Symbol neben „Hilfe“). Das Studio merkt sich Aussehen und Aufteilung.

### Alltag im Studio

- **Rückgängig:** Strg/⌘ + Z nimmt Regler, Seed und Würfeln zurück (im Code-Editor weiterhin den Text). Der **Verlauf** im Bereich „Favoriten“ zeigt die letzten Bilder; ein Klick stellt eines wieder her.
- **Skizzen-Übersicht** (Taste M): Vorschaubilder, Ordner, Umbenennen, Duplizieren. Gelöschtes liegt im Papierkorb und lässt sich zurückholen.
- **Bild wieder öffnen:** Ein exportiertes PNG oder SVG ins Studio ziehen, schon sind Code, Seed und Regler wieder da. Wer den Code nicht mitgeben will, schaltet im Bereich „Export“ „Code, Seed und Regler ins Bild“ aus. Viele Plattformen entfernen die Daten beim Hochladen.
- **Farben:** Eigene Paletten anlegen, aus einem Foto holen und mit `palette("Name")` oder im Regler „Palette“ verwenden. Sie liegen im Skizzen-Ordner unter `.plotart/`.
- **Regler vergleichen** (Taste R): zwei Regler gegeneinander als Raster; ein Klick übernimmt die Werte.

### Kurse

Der Bereich **Kurse** (oder `http://localhost:8765/lernen`) ist eine eigene Seite, getrennt vom Studio:

- **Stufen:** Ohne Code (nur Regler), Grundlagen, Aufbau, Profi. Sprachen: Python, Processing, p5.js, TypeScript, Three.js, GLSL, R, Kotlin. Für Hydra, OpenSCAD und openFrameworks gibt es noch keinen Kurs.
- **Übung:** links Erklärung und Ziele, in der Mitte der Code, rechts das Bild. Es läuft beim Tippen (Kotlin mit Strg + Enter). Tipp und Lösung liegen bereit, dein Stand bleibt im Browser gespeichert.
- **Eigenes Projekt:** übernimmt deinen Stand ins Studio. Die Übung bleibt, wie sie ist.
- **Plotter-Projekt:** legt das Bild in Millimetern mit Rand auf ein Blatt. Python, Processing, p5.js, TypeScript und R liefern echte Linien, Three.js über „Nach plotart“. Shader, Kotlin und reine Bildpunkte werden zu einem Linienbild, das als **Näherung** gekennzeichnet ist. Sehr helle Farben aus p5.js, TypeScript und R werden dunkler, damit man sie auf weißem Papier sieht.
- **R und Kotlin** brauchen R bzw. Java am Computer. In der Web-Version laufen diese beiden Kurse nicht.

### Fehlernummern

Jede Meldung beginnt mit einer Nummer wie **P201**. Ein Klick darauf öffnet Erklärung, Lösung und Beispiel; unter **Kurse → Fehlernummern** lässt sich alles durchsuchen. Der Buchstabe steht für den Bereich: P Python, S Skizze, G Shader, J p5.js/TypeScript/Three.js, L andere Sprachen, B Bausteine, X Export, M Plotter und Laser, V Verbindungen, D Dateien, A Allgemeines. Eine Nummer ändert ihre Bedeutung nie.

### Im Bild arbeiten

- **Bearbeiten** (Taste E): Formen anklicken und ziehen, am Eck vergrößern, Eckpunkte verschieben. Das Studio ändert dabei die Zahlen im Code. Pfeiltasten schieben genau, Umschalt hält beim Ziehen die Richtung, Strg/⌘ + D verdoppelt, Entf löscht, Strg/⌘ + Z nimmt zurück.
- **Punkte zum Ziehen:** `handle("Sonne", 400, 200)` ist ein verschiebbarer Punkt, `handles("Weg", [(100, 600), (500, 200)])` eine ganze Reihe davon. Ein Doppelklick auf die Linie setzt einen neuen Punkt. Der Ort wird wie ein Regler gemerkt; „In den Code“ trägt ihn fest ein.
- **Ebenen:** Alles unter `with layer("Himmel"):` lässt sich im Bereich „Ebenen“ ausblenden, sperren, umordnen, durchsichtig machen und mit dem mischen, was darunter liegt. Im SVG bleiben es Ebenen für Inkscape.
- **Zahlen ziehen:** Eine Zahl im Code anklicken und schieben, oder mit gedrückter Alt-Taste direkt darauf ziehen (Umschalt: zehnfach, Strg: fein). Bei Farben erscheint die Farbauswahl. Der letzte Knopf macht aus der Zahl einen Regler.
- **Vergleichen** (Taste A): hält das Bild fest. Danach etwas ändern und die Trennlinie ziehen; „A übernehmen“ holt den alten Stand zurück. Geht auch mit jedem Favoriten.

Formen, deren Lage der Code berechnet (etwa in Schleifen), verschieben sich gemeinsam. Lässt sich ein Aufruf nicht sicher ändern, sagt das Studio es und lässt den Code, wie er ist.

### Sichern, weitergeben, anpassen

- **Automatische Sicherungen:** Der Stand wird kurz nach jeder Änderung gesichert. Nach einem Absturz bietet das Studio ihn an; ältere stehen im Datei-Menü. Am Computer liegen sie im Skizzen-Ordner unter `.plotart/sicherung/` (höchstens 80, bis zu 60 Tage), in der Web-App im Browser (höchstens 25).
- **Laufend in die Datei speichern:** im Datei-Menü einschaltbar, für alle, die nicht an Strg/⌘ + S denken wollen.
- **Projekt als eine Datei:** „Als Projekt speichern“ packt Skizze, Regler, Favoriten, Paletten und verwendete Bilder und Schriften in eine `.plotart`-Datei. Öffnen: ins Studio ziehen. Der Code darin läuft auf deinem Gerät, also nur Projekte öffnen, denen du vertraust.
- **Abbrechen:** Rechnet eine Skizze länger, erscheint „Abbrechen“ und wirkt am Computer sofort. Änderst du inzwischen etwas, rechnet das Studio gleich den neuen Stand.
- **Warteschlange:** Videos, Serien, Kunstdrucke, Großformate und PNGs werden der Reihe nach im Hintergrund fertig (Bereich „Export“, nur am Computer). „Alle als PNG“ bei den Favoriten schickt sie gemeinsam los.
- **Anpassen** (Knopf für das Aussehen, oben rechts): eigene Tastenkürzel, eigene Codebausteine (einfügen mit Strg/⌘ + J) und Arbeitsbereiche, die sich die Aufteilung des Fensters merken (Alt + 1 bis 4).

## Am Computer arbeiten

- **Skizzen-Ordner:** Ein Klick auf den Dateinamen oben links öffnet das **Datei-Menü** mit deinen Dateien aus `./skizzen/` (anderer Ordner: `python3 -m plotart --ordner pfad`). Dort gibt es auch „Neue Skizze“, „Neue Animation“, „Speichern unter“ und die früheren Fassungen.
- **Speichern:** **Strg/⌘ + S** speichert, **Umschalt + Strg/⌘ + S** speichert unter neuem Namen. Ein gelber Punkt neben dem Dateinamen zeigt ungespeicherte Änderungen.
- **Eigener Editor:** Öffne die `.py`-Datei zusätzlich in VS Code, PyCharm & Co. Jede Änderung, die du dort speicherst, erscheint sofort im Studio.
- **Sicherheit:** Skizzen laufen in einem eigenen Prozess. Endlosschleifen werden nach 30 s abgebrochen (`--timeout`).

| Kürzel | Funktion |
|---|---|
| Strg/⌘ + Enter | Ausführen |
| Strg/⌘ + Umschalt + Enter | Neuer Seed |
| Strg/⌘ + S / + Umschalt | Speichern / Speichern unter |
| Strg/⌘ + O | Datei-Menü öffnen |
| Strg/⌘ + K | Suche: Befehle, Beispiele und eigene Skizzen |
| B | Beispiele mit Vorschaubildern |
| Strg/⌘ + B | Editor aus- und einblenden |
| 0 · + / − | ganzes Bild zeigen · zoomen (auch mit dem Mausrad) |
| Strg/⌘ + / | Zeile auskommentieren |
| Strg + Leertaste | Autovervollständigung |
| Leertaste · ← → · Pos1 | Animation: Play/Pause · Bild zurück/vor · zum Anfang |
| V · F | Varianten-Raster · als Favorit merken |
| Strg/⌘ + Z · + Umschalt | Regler und Seed: rückgängig · wiederholen (außerhalb des Editors) |
| M · R | Skizzen-Übersicht · Regler vergleichen |
| Alt + ← / → | vorheriger / nächster Seed |
| I | Interaktiv-Modus (Maus, Tastatur, MIDI) |
| F1 | Hilfe |

## Blender

![Von der Skizze zur 3D-Szene](examples/blender.jpg)

plotart bringt deine Skizzen nach Blender (ab Version 4.2). Das geht auf drei Wegen.

**1. Add-on mit Live-Verbindung (empfohlen)**

1. Add-on bauen: im Studio unter „Exportieren › Blender“ **„Blender-Add-on laden (ZIP)“** oder `python3 -m plotart blender-addon`.
2. In Blender: **Bearbeiten › Einstellungen › Erweiterungen › ▾ (oben rechts) › „Von Datenträger installieren …“** → ZIP wählen.
3. Im 3D-Viewport die Seitenleiste öffnen (**Taste N**) → Reiter **„plotart“**.
4. Skizzen-Datei wählen (z. B. aus `skizzen/`) oder ein Beispiel → **„Importieren / Aktualisieren“**.
5. Mit **„Automatisch neu laden“** baut Blender die Szene neu, sobald du die Skizze im Studio oder in VS Code speicherst.

Die Regler aus `param()` erscheinen auch in Blender.

**2. Im Studio:** unter **„Exportieren › Blender“** Relief, Linien, Kamera und Material wählen und **„Als .blend speichern“** klicken. Das braucht ein installiertes Blender.

**3. Kommandozeile:**

```bash
python3 -m plotart sketch 18 --blend stadt.blend --relief brightness --relief-height 2.5 --camera perspective --material physical
python3 -m plotart sketch 14 --blend spuren.blend --render frames/bild_####.png --engine CYCLES   # Animation rendern
```

| Option | Wirkung |
|---|---|
| Linien: Flach / Röhren | flache Bänder wie in 2D oder runde 3D-Röhren |
| Material: Flach / Physikalisch | leuchtende Farben exakt wie im 2D-Bild oder Material, das auf Licht und Schatten reagiert |
| Relief: Aus / Gleich hoch / Nach Reihenfolge / Nach Helligkeit | Flächen werden zu 3D-Körpern; Höhe frei wählbar |
| Kamera: Draufsicht / Perspektive | orthografisch exakt wie das Bild oder schräg von vorne |
| Animation: Ganze Animation / Ein Bild | jedes Bild auf der Zeitleiste (Sichtbarkeits-Keyframes, Spuren inklusive) oder ein einzelnes Bild |

**Blender finden:** plotart sucht im `PATH`, in den üblichen Installationsordnern und in der Umgebungsvariable `PLOTART_BLENDER`. Alternativ kann Blender als Python-Modul installiert werden: `pip install bpy`, nur für die passende Python-Version.

**Grenzen:**
- Verläufe werden zur Durchschnittsfarbe.
- Mischmodi (Multiply …) gibt es in Blender nicht.
- Halbtransparente Formen sind in Eevee nicht immer korrekt sortiert; Cycles rendert sie exakt.
- Skizzen laufen in Blender ohne Zeitlimit. Eine Endlosschleife friert Blender ein.

## Die Skizzen-Sprache – Spickzettel

| Bereich | Funktionen |
|---|---|
| **Leinwand** | `size(w, h)` · `size("A4", landscape=True)` · `background(farbe)` · `width`, `height`, `seed` |
| **Farbe & Stil** | `fill()` · `no_fill()` · `stroke()` · `no_stroke()` · `stroke_weight()` · `stroke_cap()` · `stroke_join()` · `blend_mode()` · `color_mode(HSB)` · `color()` · `hsb()` · `lerp_color()` · `color_ramp()` · `palette()` · `palettes()` · `linear_gradient()` · `radial_gradient()` · `harmony()` · `vary_color()` · `sort_colors()` |
| **Formen** | `point` · `line` · `rect` · `square` · `ellipse` · `circle` · `arc` · `triangle` · `quad` · `polygon` · `polyline` · `bezier` · `curve` · `rect_mode()` · `ellipse_mode()` |
| **Eigene Formen** | `begin_shape()` · `vertex()` · `curve_vertex()` · `bezier_vertex()` · `quadratic_vertex()` · `begin_contour()`/`end_contour()` (Löcher) · `end_shape(CLOSE)` |
| **Transformation** | `push()`/`pop()` bzw. `with push():` · `translate()` · `rotate()` · `scale()` · `shear_x()` · `shear_y()` · `apply_matrix()` · `reset_matrix()` |
| **Text & Bild** | `text()` · `text_size()` · `text_font()` · `text_align()` · `text_style()` · `image(numpy_array \| PIL-Bild, x, y, w, h)` |
| **Zufall & Noise** | `random()` · `random_int()` · `random_gaussian()` · `random_choice()` · `chance(p)` · `shuffle()` · `noise(x, y, z)` · `noise_detail()` · `noise_seed()` |
| **Mathe** | `map_range()` · `lerp()` · `constrain()` · `dist()` · `smoothstep()` · `ease_in_out()` · `radians()` · `degrees()` · `bulge()` · `iso_point()` · `Vector` · `sin`, `cos`, `sqrt`, … · `PI`, `TAU`, `HALF_PI` |
| **Werkzeuge** | `poisson_disc()` · `voronoi_cells()` · `relax()` · `chaikin()` · `resample()` · `hatch_polygon()` · `polygon_area()` · `centroid()` · `point_in_polygon()` · `grid()` · `dashes()` · `morph_shapes()` · `skeleton()` · `convex_hull()` · `path_length()` · `path_at()` · `path_part()` · `path_points()` · `arrange()` · `line_text()` |
| **Parameter** | `param(name, standard, min, max, step)` · `param(name, "a", options=[…])` · `param(name, True)` · `param(name, "#1f5fbf")` |
| **Ebenen & Griffe** | `with layer("Name", opacity=0.6, blend="multiply"):` · `handle(name, x, y)` · `handles(name, [(x, y), …])` |
| **Geometrie** | `hatch(form, abstand, winkel)` · `circle_shape()` · `rect_shape()` · `shape_union()` · `shape_difference()` · `shape_intersection()` · `offset_shape()` · `draw_geometry()` (shapely) |
| **3D** | `box()` · `sphere()` · `torus()` · `cylinder()` · `cone()` · `plane()` · `mesh()` · `metaballs()` · `isosurface()` · `lathe()` · `polyhedron()` · `conway()` · `geodesic()` · `minimal_surface()` · `extrude_faces()` · `subdivide_mesh()` · `smooth_mesh()` · `lattice()` · `mesh_edges()` · `surface_lines()` · `surface_points()` · `line3d()` · `rotate_x/y/z()` · `camera()` · `perspective()` · `ortho()` · `lights()` · `directional_light()` · `point_light()` · `orbit_control()` |
| **Wachstum** | `DifferentialGrowth()` · `differential_growth()` · `DLA()` · `dla()` · `SpaceColonization()` · `space_colonization()` · `Lightning()` · `SurfaceGrowth()` · `EdenGrowth()` · `tendrils()` |
| **Simulation** | `Physics()` · `Flock()` · `elementary_ca()` · `Life()` · `reaction_diffusion()` · `Physarum()` · `ParticleLife()` · `PrimordialParticles()` · `Lenia()` · `Fluid()` · `SoftBodies()` · `Turmite()` · `Chain()` · `PhaseSeparation()` · `SmoothLife()` · `RigidWorld()` · `Physics3D()` |
| **Zellautomaten** | `Automaton()` · `automaton_rules()` · `FallingSand()` · `Snowflake()` · `sandpile()` · `Automaton3D()` · `voxel_mesh()` |
| **Welten** | `City()` · `Terrain()` · `planet_image()` · `caves()` · `dungeon()` · `cell_outline()` |
| **Muster** | `wave_function_collapse()` · `tile_paths()` · `truchet()` · `join_paths()` · `delaunay()` · `delaunay_edges()` · `tsp_path()` · `contours()` · `contour_lines()` · `streamlines()` · `lsystem()` · `turtle()` · `circle_packing()` · `tiling()` · `star_pattern()` · `wallpaper()` · `chladni()` · `ChladniSand()` · `wave_lines()` · `rect_tiling()` · `grid_worms()` · `weave()` · `thread_colors()` · `sashiko()` · `brick_layout()` · `circuit_board()` · `percolation()` |
| **Glitch & Bild** | `pixel_sort()` · `channel_shift()` · `slice_shift()` · `SlitScan()` · `stipple()` · `engrave()` · `halftone()` · `ascii_art()` · `rgb_split()` · `dither_colors()` · `hillshade()` · `jpeg_glitch()` · `data_glitch()` · `Datamosh()` · `noise_smear()` |
| **Shader** | `create_shader(glsl)` · `load_shader("datei.frag")` · `shader_image(sh, …, **uniforms)` · `apply_shader(sh, **uniforms)` · `sh.set_uniform()` |
| **GPU-Partikel** | `create_gpu_particles()` mit `.curl()` `.attract()` `.swirl()` `.gravity()` `.go_home()` `.clear_forces()` `.step()` · `draw_gpu_particles()` · `create_fractal_form()` · `draw_fractal_cloud()` · `create_galaxy()` · `draw_galaxy()` · `galaxy_control()` · `gpu_info()` |
| **Ton & Interaktion** | `load_audio()` · `mouse_x`, `mouse_y`, `mouse_is_pressed`, `key` · `key_is_down("w")` · `mouse_pressed()` & Co. · `midi(cc)` · `osc(adresse)` · `osc_send(adresse, …)` · `leds(farben)` |

Farben: `fill(200)`, `fill(255, 0, 0)`, `fill(255, 0, 0, 128)`, `fill("#1f5fbf")`, `fill("#1f5fbf", 128)`, `fill("tomato")`, `fill(color("navy").alpha(0.5))`, `fill(verlauf)`. Die vollständige Liste mit Beschreibungen steht im Studio unter **„Hilfe“** (F1).

## Beispiel-Skizzen

| Nr. | Skizze | Zeigt |
|---|---|---|
| 01 | Erste Schritte | Formen, Paletten, Regler, Mischmodus |
| 02 | Noise-Landschaft | Perlin-Noise, Verläufe, eigene Formen |
| 03 | Strömungsfeld | Vektorfeld aus Noise, Linien mit Transparenz |
| 04 | Kreis-Packung | Kollisionsprüfung, konzentrische Ringe |
| 05 | Pixel-Raster | Raster mit Noise-Profil, in Millimetern (A3) |
| 06 | Voronoi-Mosaik | Poisson-Disc, Lloyd-Relaxation, Voronoi, Chaikin |
| 07 | Rekursive Teilung | Rekursion, Komposition à la Mondrian |
| 08 | L-System | Ersetzungsregeln, Turtle-Grafik mit `push`/`pop` |
| 09 | Seltsamer Attraktor | numpy, Millionen Punkte, Dichte als Bild |
| 10 | Reaktion-Diffusion | numpy-Simulation (Gray-Scott), Turing-Muster |
| 11 | Wellenlinien | Verdeckung durch Füllung (Unknown Pleasures) |
| 12 | Typografie | Text, Drehung, Noise-gesteuerte Größe |
| 13 | Animation: Loop-Kreise | Nahtloser Loop über `t`, `wave()` |
| 14 | Animation: Partikel-Spuren | Zustand in `setup()`/`draw()`, Spuren durch halbtransparenten Hintergrund |
| 15 | Animation: Wellen-Loop | `loop_noise()` für organische, nahtlose Bewegung |
| 16 | Animation: Wachsendes Bild | Ohne `background()` – die Zeichnung entsteht Strich für Strich |
| 17 | Animation: Kinetische Typografie | Easing, `ping_pong()`, Versatz pro Zeile |
| 18 | Relief-Stadt | gedacht für Blender: Helligkeit wird zur Höhe |
| 19 | Bild: Stippling | `load_image()`, Helligkeit → Punktdichte |
| 20 | Bild: Wellen-Schraffur | ein Bild als plotterfreundliche Wellenlinien |
| 21 | Daten: Jahreskreis | `load_csv()` mit Dezimalkomma, radiale Darstellung |
| 22 | Animation: Feedback-Tunnel | `snapshot()` + gedrehtes `image()` = Rückkopplung |
| 23 | Text als Pfade | `text_paths()`, verformt und schraffiert für den Plotter |
| 24 | Pixel-Sortierung | `img.pixels` mit numpy, Glitch-Effekt, Körnung |
| 25 | 3D: Säulenstadt | Quader-Raster aus Noise, Lichter; mit verdeckten Linien plotbar |
| 26 | 3D-Animation: Ringe im Licht | Tori, farbige Lichter, nahtloser Loop |
| 27 | 3D für den Plotter: Landschaft | eigenes `mesh()`, Höhenfeld als Gitter |
| 28 | Interaktiv: Partikel-Pinsel | Maus, Mausrad, Tastatur, Aufnahme |
| 29 | Ton: Spektrum-Ring | `load_audio()`, Spektrum, Beat-Puls, Oszilloskop |
| 30 | 3D interaktiv: Kugelwolke | `orbit_control()`, Fibonacci-Kugel, Punktlicht |
| 31 | OSC: Fernsteuerung | `osc()`/`osc_send()` mit TouchDesigner, TouchOSC & Co. |
| 32 | Geordnete Unruhe | Musterwerk nach dem Algorithmic-Art-Skill, zwei Tinten für den Plotter |
| 33 | Shader: Plasma-Feld | `create_shader()`, `iTime`, `iMouse`, Regler als Uniforms |
| 34 | Shader: Nachbearbeitung | `apply_shader()`: Farbversatz, Körnung, Vignette wie ein alter Druck |
| 35 | Shader: Rückkopplung | voriges Bild als `iChannel0` – leuchtende Schweife |
| 36 | Wachstum: Differential Growth | wachsende, sich faltende Linie (Animation) |
| 37 | Wachstum: DLA-Koralle | Teilchen kleben an; nur Neues wird gezeichnet |
| 38 | Wachstum: Baum | Space Colonization, Astdicke nach dem Pipe-Modell |
| 39 | Simulation: Schwarm | Boids, Regler live, Maus als Ziel |
| 40 | Simulation: Stoff im Wind | Verlet-Physik, reißt bei Berührung |
| 41 | Simulation: Zellautomaten | Wolfram-Regeln (30, 90, 110 …) |
| 42 | Simulation: Game of Life | Regeln wählbar, Farbe nach Alter |
| 43 | Muster: Wave Function Collapse | Rohre oder Platine, Kanten passen überall |
| 44 | Muster: Truchet | Noise-gesteuerte Kacheln, zu Linien verbunden |
| 45 | Muster: Low-Poly | Delaunay-Dreiecke mit Farbverlauf |
| 46 | Muster: TSP-Porträt | ein Bild aus einer einzigen Linie |
| 47 | Muster: Höhenlinien | Noise oder Reaktion-Diffusion als Karte |
| 48 | Muster: Stromlinien | gleichmäßige Linien durch ein Richtungsfeld |
| 49 | Muster: L-System-Wiese | zufällige Ersetzungsregeln, Turtle-Grafik |
| 50 | Muster: Kreispackung | Kreise in einer Noise-Form, mit Ringen |
| 51 | Mathe: Kurven-Baukasten | Lissajous, Rosen, Spirograph, Superformel, Harmonograph als Raster |
| 52 | Mathe: Fourier-Epizykel | eine Form aus rotierenden Kreisen (Animation) |
| 53 | Mathe: Numerische Integration | Formel als Regler, Riemann/Trapez/Simpson, Fehler schrumpft (Animation) |
| 54 | Mathe: Phasenporträt | Pendel, Van der Pol, Räuber und Beute mit RK4 |
| 55 | Mathe: Seltsamer Attraktor in 3D | Lorenz & Co., gedreht (Animation) |
| 56 | Mathe: Mandelbrot, Julia und Newton | `colorize()` mit Farbbändern, Zoom und Ausschnitt |
| 57 | Mathe: IFS-Fraktale und Fractal Flames | Barnsley-Farn, Sierpinski, Drache, Flammen |
| 58 | Mathe: Domain Coloring | komplexe Formel als Regler, drei Stile |
| 59 | Mathe: Julia-Flug (GPU-Shader) | c wandert auf einem Kreis, nahtloser Loop |
| 60 | Live: Visuals im Takt | `tempo()`, `beat_pulse()`, `on_beat()`, Länge passend zum Tempo |
| 61 | Live-Coding: Der Zustand bleibt | Teilchenfeld zum Ändern im laufenden Betrieb |
| 62 | Edition: Fenster ins Raster | `feature()` mit gewichteten Merkmalen, seltener Goldrand |
| 63 | Großformat: Höhenlinien-Plakat in A2 | in mm, für `--tiles A4` bzw. „Großformat drucken“ |
| 64 | Simulation: Schleimpilz (Physarum) | Stile Adern, Waben, Fäden; Maus legt Futter aus; Fläche oder Linien (Animation) |
| 65 | Material: Aquarell | `watercolor()`, Schichten im Multiply-Modus |
| 66 | Material: Marmorpapier | `Marbling()`: Tropfen, Kamm, Wirbel, als reine Vektoren |
| 67 | Material: Domain Warping | `domain_warp()`, nahtloser Loop |
| 68 | Material: Farben mischen wie Malfarbe | `lerp_color(…, "pigment")` im Vergleich mit OKLab und RGB |
| 69 | Leben: Particle Life | `ParticleLife()`: Farben mögen oder meiden einander; Maus schiebt Teilchen weg (Animation) |
| 70 | Leben: Urzellen | `PrimordialParticles()`: eine Regel, daraus Sporen und Zellen (Animation) |
| 71 | Leben: Lenia | `Lenia()`: gleitende Wesen, Zellen, Labyrinth, Koralle; Maus malt Leben (Animation) |
| 72 | Ornament: Islamische Sternmuster | `tiling()` + `star_pattern()` mit einstellbarem Winkel |
| 73 | Ornament: Spectre und Quasikristalle | Muster ohne Wiederholung, Farbe nach Noise |
| 74 | Ornament: Die 17 Wandmuster | `wallpaper()`: ein Blattmotiv, 17 Symmetriegruppen |
| 75 | Ornament: Chladnische Klangfiguren | `ChladniSand()` oder `chladni()` mit `contour_lines()` (Animation) |
| 76 | Glitch: Pixel-Sortierung, Farbversatz und Sprünge | `pixel_sort()`, `channel_shift()`, `slice_shift()` |
| 77 | Glitch: Slit-Scan | `SlitScan()` + `snapshot()`: jede Zeile ein anderer Moment (Animation) |
| 78 | Bild: Punktierung (Stippling) | `stipple()`: gewichtete Voronoi-Punkte, als SVG scharf |
| 79 | Wachstum: Blitz und Lichtenberg-Figur | `Lightning()`: Scheibe, Blitz von oben oder vom Rand nach innen, reine Linien |
| 80 | Simulation: Tinte im Wasser | `Fluid()`: farbige Strahlen, Maus rührt um (Animation) |
| 81 | Simulation: Weiche Körper | `SoftBodies()`: Geleetropfen fallen und stapeln sich, Maus zieht (Animation) |
| 82 | 3D: Verschmelzende Kugeln (Metaballs) | `metaballs()`, `isosurface()` als Gyroid, eine Farbe je Fläche (Animation) |
| 83 | 3D: Gewachsener Körper | `SurfaceGrowth()`: Falten oder Knospen (Animation) |
| 84 | Mathe: Blattspirale im goldenen Winkel | `phyllotaxis()`: Blätter, Kerne, Fibonacci-Spiralen |
| 85 | 3D: Kaktus und Zapfen im goldenen Winkel | `phyllotaxis3d()` + `lathe()` (Animation) |
| 86 | Simulation: Langtons Ameise und ihre Verwandten | `Turmite()`: Teppich, Autobahn, Spirale (Animation) |
| 87 | Simulation: Tentakel | `Chain()`: Fangarme greifen nach Zielen oder der Maus (Animation) |
| 88 | Simulation: Entmischung | `PhaseSeparation()` als Höhenlinien oder Fläche (Animation) |
| 89 | Material: Fotogramm | `Photogram()` + `surface_lines()`: Schneckenhaus, Ringkette, Sattelfläche |
| 90 | Material: Tuschelinien und verborgene Formen | `InkPaper()`: Mond, Hügel und Ringe nur aus geraden Strichen |
| 91 | Muster: Wellenlinien aus zwei Bildern | `wave_lines()`: Strahlen und Ringe oder Porträt (Animation) |
| 92 | Mathe: Fraktal-Fahrt mit wandernder Palette | `motion_curve()` + `julia()` + `colorize(shift=…)` (Animation) |
| 93 | Muster: Rechteck-Parkett mit Welle | `rect_tiling()` (Animation) |
| 94 | Muster: Rasterwürmer | `grid_worms()`: Schnecken, Zufall, Gerade (Animation) |
| 95 | Muster: Bogennetz | Bögen zwischen Randpunkten, `bezier()` (Animation) |
| 96 | Muster: Gewundene Scheiben | Spirale oder verschachtelt, kleine Winkel, große Wirkung (Animation) |
| 97 | Muster: Säulen und Echo-Kurve | Balken mit wandernder Lücke; Zufallskurve mit Kopien (Animation) |
| 98 | 3D: Ringe auf organischen Körpern | `surface_points()` + `isosurface()` (Animation) |
| 99 | 3D: Würfelgitter mit Lichtkern | `box()`, `point_light()`, Kugelwelle (Animation) |
| 100 | Muster: Op-Art-Kugel | `bulge()`: Schachbrett, Würfel, Streifen (Animation) |
| 101 | Textil: Flechtwerk | `weave()`: fünf Bindungen |
| 102 | Textil: Schottenkaro | `thread_colors()` + `weave()` |
| 103 | Textil: Sashiko | `sashiko()` + `dashes()`, plottertauglich |
| 104 | Muster: Ziegel und Parkett | `brick_layout()` (Animation) |
| 105 | Textil: Patchworkdecke | gedrehte Blöcke aus halben Quadraten, Nähte mit `dashes()` |
| 106 | Mathe: Guilloche | `guilloche()` (Animation) |
| 107 | Bild: Kupferstich | `engrave()`: Kugeln oder eigenes Bild |
| 108 | Muster: Leiterplatte | `circuit_board()` mit laufenden Signalen (Animation) |
| 109 | Muster: Isometrische Stadt | `iso_box()` + `iso_point()` |
| 110 | Glitch: Kugel in Rot, Grün und Blau | `rgb_split()`: Kugel, Tuch, Tropfen (Animation) |
| 111 | Glitch: Silhouetten aus Wellen | `morph_shapes()` + `rgb_split()` (Animation) |
| 112 | Glitch: Zerfallender Würfel | `iso_point()` + `rgb_split()` (Animation) |
| 113 | Bild: Farbraster | `halftone()`: CMYK und RGB (Animation) |
| 114 | Muster: Moiré | Ringe, Strahlen, Wellen (Animation) |
| 115 | Bild: Planet aus Zeichen | `ascii_art()` (Animation) |
| 116 | Muster: Lichtbalken | Verläufe im Mischmodus SCREEN (Animation) |
| 117 | Muster: Blumenranken | Blätter, Locken und Blüten entlang von Noise-Wegen |
| 120 | GPU: Eine halbe Million Teilchen in der Strömung | `create_gpu_particles()`, `.curl()`, Maus zieht an (Animation) |
| 121 | GPU: Teilchen-Galaxie | `.attract()` und `.swirl()` um zwei Kerne (Animation) |
| 122 | GPU: Ein Bild zerstäubt und setzt sich zusammen | Bild als Start, `.go_home()` (Animation) |
| 123 | GPU: Fraktal aus einer Million Lichtpunkten | `draw_fractal_cloud()`: Übergang zwischen zwei Formen, nahtloser Loop |
| 124 | GPU: Eigene Kraft in WGSL | `wgsl=` mit Ersatz in numpy (Animation) |
| 130 | Bausteine: Atmendes Punktfeld | Raster, Rauschen und Farbverlauf (Animation) |
| 131 | Bausteine: Gebirge aus Linien | „Linien verformen“ mit eigener Formel |
| 132 | Bausteine: Mandala | Ringe und „Drehkopien“ |
| 133 | Bausteine: Schraffierte Zellen | Voronoi-Zellen, je Zelle eigene Schraffur (für den Plotter) |
| 134 | Bausteine: Bild aus Punkten | Foto abtasten, Helligkeit → Größe und Farbe |
| 135 | Bausteine: Tropfende Formen | Ebene als Bild, Pixel sortieren, Farbversatz |
| 136 | Bausteine: Klangring | Ton: Frequenzbänder, Bässe und Schlag (Animation) |
| 137 | Bausteine: Würfelwelle in 3D | „Körper an Punkten“ mit eigener Höhe je Punkt (Animation) |
| 138 | Bausteine: Leuchtender Schleimpilz | Simulation einfärben (Animation, braucht numpy) |
| 139 | Bausteine: Lichtspuren (Shader) | „Nachleuchten“ und Glühen (Animation, braucht moderngl) |
| 140 | Bild: Pixellandschaft | `dither_colors()`: Bergsee, Wüste, Stadt bei Tag, Abend und Nacht (Animation) |
| 141 | Karte: Erfundenes Land | `hillshade()` + `contour_lines()`: Wander-, See-, Mond- und Wetterkarte |
| 142 | Material: Glaslichter | `glass_lights()` (Animation) |
| 143 | Plakat: Industrie-Etikett | `rect_tiling()`: Warnband, Codes, Zielscheiben, Nummern |
| 144 | Plakat: Eine Form, ein Wort | Möbiusband, Rosette, Ringe, Fächer, Knoten (Animation) |
| 145 | Plakat: Messgeräte | neun Instrumente mit Werten aus der Zeichnung (Animation) |
| 146 | 3D: Polyeder-Familie aus Kurzschrift | `conway()`: neun Körper aus einem (Animation) |
| 147 | 3D: Geodätische Kuppel bei Nacht | `geodesic()` + `lattice()` (Animation) |
| 148 | 3D: Minimalflächen | `minimal_surface()`: Gyroid, Schwarz, Katenoid ↔ Helikoid (Animation) |
| 149 | 3D: Seeanemone aus gezogenen Flächen | `extrude_faces()` + `subdivide_mesh()` + `lattice()` (Animation) |
| 150 | Simulation: SmoothLife | `SmoothLife()`: Gleiter, Waben, Labyrinth (Animation) |
| 151 | Wachstum: Flechten nach Murray Eden | `EdenGrowth()` mit vererbtem Farbton (Animation) |
| 152 | Muster: Perkolation | `percolation()`: Fahrt über den Umschlagpunkt (Animation) |
| 153 | Geometrie: Skelett und Rippen | `skeleton()`, plottertauglich |
| 154 | Glitch: Beschädigte JPEG-Datei und rohe Bytes | `jpeg_glitch()`, `data_glitch()` |
| 155 | Glitch: Datamosh | `Datamosh()`: Szenenwechsel ohne Schlüsselbild (Animation) |
| 156 | Material: Malerei aus verwischten Pixeln | `noise_smear()` |
| 157 | Physik: Starre Körper | `RigidWorld()`: Abrisskugel, Haufen, fallende Ketten (Animation, Maus) |
| 158 | 3D: Ein Tuch fällt über Kugeln | `Physics3D()`: Tuch, Fahne, Zelt (Animation) |
| 159 | Typografie: Wachsende Schrift | `text_points()` + `tendrils()`, Ranken plottertauglich |
| 160 | Typografie: Plakat in Linienschrift | `line_text()`, plottertauglich |
| 161 | Farbe: Harmonien aus einem Ton | `harmony()`, `vary_color()`, `sort_colors()` |
| 162 | Bewegung: Anordnungen im Wechsel | `arrange()`, `stagger()`, `oscillate()` (Animation) |
| 163 | Webcam: Punktspiegel | `webcam()` als Punktraster (Animation) |
| 164 | Webcam: Farbstaub aus Bewegung | `webcam_motion()` (Animation) |
| 165 | Sensor: Blüte am Drehregler | `sensor()` mit geglätteten Werten (Animation) |
| 166 | Sensor: Messschreiber | bis zu vier Messwerte als Kurven (Animation) |
| 167 | Farbe: Streifen aus der eigenen Palette | eigene Paletten, gewichtete Farben |
| 168 | Vergleich: Verflochtene Kreise | zum Ausprobieren von „Regler vergleichen“ |
| 169 | Druck: Ausstellungsplakat mit Beschnitt | Kunstdruck oder `--pdf` in A3 |
| 170 | Live: Fernsteuerung | alle Regler von cables oder TouchDesigner aus (Animation) |
| 171 | Live: Linien im Raum | Linien als 3D-Geometrie im anderen Programm (Animation) |
| 172 | Live: Körper | `box()`, `sphere()` und Farben als Geometrie (Animation) |
| 173 | Live: Bild zu Linien | `live_image()` mit Schraffur, plottertauglich |
| 174 | Live: Werte senden | `osc_send()` steuert das andere Programm (Animation) |
| 175 | Live: Rückkopplung | `live_image()` im Kreis (Animation) |
| 200 | 3D-Modell aus einer Datei | `load_mesh()` für STL, OBJ und OFF, auch aus OpenSCAD |
| 220 | Verbinden: Blätter in Ebenen | für Inkscape, Illustrator, Affinity und Figma, `apply_edits()` |
| 221 | Verbinden: Musik steuert Bild | Ableton Live und Max über `osc()` (Animation) |
| 222 | Verbinden: LED-Streifen und Sensoren | `leds()`, `sensor()` (Animation) |
| 223 | Verbinden: Eine Figur für Spiele | 3D-Körper für Unity, Unreal und Godot (Animation) |
| 180 | Plotter: Testblatt | Maße, Schraffur-Abstände, Stifthub und Ecken prüfen |
| 181 | Stift: Flächen füllen | `fill_lines()` mit zwei Stiften |
| 182 | Stift: Text in der Spirale | `stroke_text_paths()`, zehn Einstrich-Schriften |
| 183 | Laser: Untersetzer | rot schneiden, blau ritzen, schwarz gravieren |
| 184 | 3D-Druck: Gedrehte Vase | geschlossenes `mesh()` für `--stl` |
| 185 | 3D-Druck: Mondrelief | Graustufen als Höhe für `--relief-stl` |
| 186 | Ebenen: Bergsee | `layer()`: ausblenden, umordnen, mischen |
| 187 | Griffe: Band | `handle()` und `handles()` im Bild verschieben |
| 240 | Kunstdruck: Morgenlicht | weiche Verläufe, die 16 Bit brauchen |
| 241 | Kunstdruck: Linienfeld | feine Linien, im PDF als Vektoren |
| 242 | Kunstdruck: Farbprobe | leuchtende Farben für Druckvorschau und Farbwarnung |
| 243 | Kunstdruck: Edition | ruhiges Blatt für Nummer, Unterschrift und Zertifikat |
| 270 | Galaxie: Durch Millionen Sterne fliegen | `create_galaxy()` und `galaxy_control()`, Steuerung mit Maus und Tastatur |
| 271 | Galaxie: Sternkarte für den Plotter | tausende Sterne als Punkte, Kreise und Strahlen, drei Stifte |
| 272 | Stadt: Hafen für den Stiftplotter | `City()` mit Schraffur, eine Ebene je Stift |
| 273 | Stadt: Hafen bei Tag und Nacht | dieselbe Stadt farbig, mit Fensterlicht und Leuchtschrift |
| 274 | Stadt: Stadtplan von oben | `City.view()` senkrecht von oben |
| 275 | Welt: Gelände, das Flüsse geformt haben | `Terrain()` in fünf Landschaften |
| 276 | Welt: Gebirge in Höhenlinien für den Plotter | Höhenlinien und Flüsse als Linien |
| 277 | Welt: Erfundene Planeten | `planet_image()` mit Ringen und Monden |
| 278 | Welt: Höhlensystem | `caves()` und `cell_outline()` |
| 279 | Welt: Verlies | `dungeon()` mit Räumen, Gängen und Türen |
| 280 | Automaten: Regel-Zoo | 13 Regeln oder eine eigene als Text |
| 281 | Automaten: Fallender Sand | zehn Stoffe, mit der Maus streuen |
| 282 | Automaten: Schneeflocken | `Snowflake()`, jede Flocke mit eigenem Wetter |
| 283 | Automaten: Gewachsene Körper in 3D | `Automaton3D()` als drehbarer Körper |
| 284 | Automaten: Sandhaufen | `sandpile()` mit einer oder mehreren Streustellen |
| 300 | Plotter: Zwei Strömungen, sauber beschnitten | `trim()`: Linien laufen über das Blatt hinaus und enden genau am Rand |

Zu finden in `plotart/sketch/examples/`, im Studio unter „Beispiele“, oder per Kommandozeile, z. B. `python3 -m plotart sketch 06 --png`.

## Exporte

| Export | Was | Hinweis |
|---|---|---|
| **SVG** | Vektorgrafik mit Farben, Verläufen, Transparenz | Für Illustrator, Inkscape, Web |
| **PNG** | Rasterbild in wählbarer Auflösung | Bei `size("A3")` z. B. 300 dpi für den Druck |
| **Kunstdruck** | TIFF, JPEG, PDF/X mit Rand, Beschnitt, Beschriftung, Zertifikat | siehe [Kunstdruck](#kunstdruck); einfaches RGB-PDF per `--pdf` |
| **Plotter** | Nur Linien in mm, optimiert, eine Ebene pro Farbe | Für AxiDraw, iDraw, vpype; Flächen als Umriss oder gefüllt, siehe [Plotten](#plotten-laser--3d-druck) |
| **Laser / Schneideplotter / STL** | Dateien für andere Maschinen | per Kommandozeile, siehe [Plotten, Laser & 3D-Druck](#plotten-laser--3d-druck) |
| **MP4 / WebM** | Video der Animation | braucht ffmpeg |
| **GIF** | Animation als GIF (Endlosschleife) | mit ffmpeg optimierte Farbpalette, sonst Pillow |
| **PNG-Sequenz** | Jedes Bild als PNG mit Transparenz, als ZIP | Zum Weiterbearbeiten in After Effects, Blender & Co. |
| **.plotart** | Das ganze Projekt: Skizze, Regler, Favoriten, Bilder, Schriften | Datei-Menü › „Als Projekt speichern“ |
| **.py** | Die Skizze selbst | Mit 📂 wieder öffnen |
| **3D (.glb / .obj)** | 3D-Formen der Skizze | für Blender, TouchDesigner, three.js, 3D-Druck-Werkzeuge |
| **Web-Seite (.html)** | eigenständige Seite mit Seed-Navigation und Reglern, reagiert auf Maus, Finger und Tastatur | Python läuft im Browser (braucht beim Öffnen Internet) |
| **Einbett-Paket** | Werk, Vorschaubild, iframe-Schnipsel, React-Komponente | siehe [In Websites und React einbetten](#in-websites-und-react-einbetten) |

Ein Plotter zeichnet jede Linie, auch verdeckte. Mit **„Verdeckte Linien entfernen“** (CLI: `--verdeckt`) werden Linien unter später gezeichneten, deckenden Flächen entfernt: für 3D-Szenen und überlappende Formen.

## In Websites und React einbetten

### In jede Website (iframe)

```bash
python3 -m plotart sketch 44 --embed
```

Das schreibt den Ordner `output/44_muster_truchet_1_einbetten/`. Im Studio geht dasselbe unter **„Exportieren › Website“** mit „Paket zum Einbetten speichern“ und „React-Projekt speichern“ (jeweils als ZIP). Öffne darin **`einbetten.html`**: Die Seite zeigt das Werk und fertige Schnipsel zum Kopieren.

1. `werk.html` auf die eigene Website oder einen Webspace laden.
2. Die Adresse der Datei in `einbetten.html` eintragen (oder gleich mit `--url https://…/werk.html` angeben).
3. Den Schnipsel kopieren und auf der Seite einfügen, bei Website-Baukästen in ein Feld für HTML oder eingebetteten Code.

```html
<iframe src="https://deine-website.at/werk.html?embed=1&amp;controls=1" title="Truchet-Kacheln"
        style="width: 100%; aspect-ratio: 800 / 800; border: 0"
        loading="lazy" sandbox="allow-scripts"></iframe>
```

| Zusatz in der Adresse | Wirkung |
|---|---|
| `embed=1` | nur das Werk, ohne Seitenleiste |
| `controls=1` | Knöpfe „Pause“ und „Neue Variante“ |
| `start=click` | Python erst nach einem Klick laden |
| `seed=7` | andere Variante |
| `params=…` | Regler-Werte als JSON, für Adressen kodiert, z. B. `%7B%22Raster%22%3A9%7D` für `{"Raster":9}` |

- **Ladezeit:** Das Vorschaubild ist sofort da. Python kommt danach vom CDN jsDelivr (rund 10 MB beim ersten Mal, dann aus dem Cache).
- **Datenschutz:** Die Einbett-Ansicht lädt keine Google-Schriften. Die Verbindung zu jsDelivr entsteht mit `start=click` erst nach dem Klick.
- **Bewegung:** Wer im System „Bewegung reduzieren“ eingestellt hat, sieht Animationen angehalten. Mit `controls=1` lassen sie sich starten.

### In eine React-App

Im selben Ordner liegt **`PlotartWerk.jsx`** (React 18 oder neuer, keine weiteren Pakete; `PlotartWerk.d.ts` für TypeScript):

```jsx
import PlotartWerk from "./PlotartWerk.jsx";

<PlotartWerk src="/werk.html" title="Truchet-Kacheln" ratio="1 / 1"
             seed={seed} params={{ Raster: 9 }} controls
             onReady={(info) => console.log(info.controls)} />
```

Ändern sich `seed` oder `params`, zeichnet das Werk neu, ohne Python neu zu laden. Über eine `ref` gibt es `random()`, `reset()`, `play()`, `pause()` und `toImage()` (PNG).

### Startprojekt mit React Three Fiber

```bash
python3 -m plotart react 25                # Beispiel 25 → output/react-25_3d_saeulenstadt/
python3 -m plotart react meine_skizze.py -o meine-website
```

Danach im neuen Ordner `npm install` und `npm run dev` ausführen (braucht [Node.js](https://nodejs.org) ab 22.12). Das Projekt zeigt das Werk mit Reglern aus React und eine generative 3D-Szene mit [React Three Fiber](https://r3f.docs.pmnd.rs/). Enthält die Skizze 3D-Formen, ist ihr Modell als `.glb` dabei. Ein vorhandener Ordner wird nie überschrieben.

## Kommandozeile

```bash
python3 -m plotart                                   # Studio starten
python3 -m plotart sketch meine_skizze.py --png      # Skizze → output/meine_skizze_1.svg + .png
python3 -m plotart sketch 03 -s 42 -n 5 --png        # Beispiel 03, Seeds 42–46
python3 -m plotart sketch 06 -p "Zellgröße=30" --plotter --pen 0.3
python3 -m plotart sketch 05 -o druck.png --scale 23.6   # 600 dpi (Pixel pro mm)
python3 -m plotart sketch 169 --pdf --beschnitt 3        # einfaches PDF in RGB mit Beschnitt und Schnittmarken
python3 -m plotart druck 240 --papier A3 --rand 30       # Kunstdruck, siehe oben
python3 -m plotart sketch bild.png --png --scale 4       # Bild mit eingebettetem Code neu und größer rechnen
python3 -m plotart sketch 14 --mp4 --gif             # Animation → output/14_partikel_spuren_1.mp4 + .gif
python3 -m plotart sketch anim.py --mp4 --frames 600 --fps 60 --scale 2   # 10 s, 60 fps, doppelte Auflösung
python3 -m plotart sketch anim.py --png-seq          # alle Bilder als PNG (ZIP)
python3 -m plotart studio --host 0.0.0.0             # im WLAN erreichbar (mit Zugangs-Token)
python3 -m plotart studio --osc-in 9000 --osc-out 127.0.0.1:9001   # OSC (TouchDesigner, TouchOSC …)
python3 -m plotart sketch 25 --plotter --verdeckt    # 3D-Plot ohne verdeckte Linien
python3 -m plotart sketch 25 --3d glb                # 3D-Formen als glTF
python3 -m plotart sketch 32 --html                  # Skizze als eigenständige Web-Seite
python3 -m plotart sketch 44 --embed                 # Paket zum Einbetten in Websites
python3 -m plotart react 25                          # React-Projekt mit Werk und 3D-Szene
python3 -m plotart touchdesigner                     # Callbacks-Datei für einen Script TOP
python3 -m plotart touchdesigner --live              # Skript für den verbundenen Baustein
python3 -m plotart cables                            # Patches und Bausteine für cables
python3 -m plotart live 170                          # Skizze ohne Studio live laufen lassen
python3 -m plotart studio --live-web                 # auch Patches auf cables.gl dürfen sich verbinden
```

## Als Python-Bibliothek

```python
from plotart.sketch import execute, render_svg, render_png, to_plotter

sk, log, fehler, ms = execute(open("skizze.py").read(), params={"Anzahl": 200}, seed=7)
open("bild.svg", "w").write(render_svg(sk))
open("bild.png", "wb").write(render_png(sk, scale=2))
```

## Am iPad, Handy oder ohne Installation (Web-App)

plotart läuft auch **komplett im Browser**. Python wird dabei per [Pyodide](https://pyodide.org) (WebAssembly) direkt im Browser ausgeführt, ein Server ist nicht nötig. Importiert eine Skizze numpy, lädt die Web-App es automatisch nach.

**Online:** https://lasagnebot100.github.io/SVG/

- Am iPad in Safari öffnen, dann Teilen → **„Zum Home-Bildschirm“**. plotart startet dann wie eine App.
- Der erste Start lädt Python einmalig (ca. 10 MB), danach kommt es aus dem Cache.
- Beim Export öffnet sich das iOS-Teilen-Menü: „In Dateien sichern“, AirDrop, Mail …
- Eine hängende Skizze lässt sich mit **✕ Abbrechen** stoppen.

**Selbst bauen:** `python3 tools/build_web.py` erzeugt `site/`, das du statisch hosten kannst (Netlify, eigener Webspace …).

**Veröffentlichung:** Der Workflow `.github/workflows/pages.yml` testet, baut und veröffentlicht die Web-App bei jedem Push auf den Standard-Branch. Einmalig nötig: im Repo unter **Settings → Pages → Source** „GitHub Actions“ auswählen.

**Im lokalen Netz:** `python3 -m plotart studio --host 0.0.0.0` am Computer starten und den angezeigten Link (mit `?token=…`) am iPad öffnen; `localhost` dabei durch die IP des Computers ersetzen. Das Token schützt davor, dass andere Geräte im WLAN Code auf deinem Computer ausführen.

## Fertige Plotter-Generatoren (ohne Code)

Im Studio unter **„Beispiele › Generatoren“**: sieben fertige Generatoren mit Reglern, optimiert für Stiftplotter.

![Generatoren](examples/gallery.jpg)

| Name | Titel | Beschreibung |
|---|---|---|
| `blocks` | Pixel-Raster | Quadrate, Striche und Punkte im Raster; dichte Zonen verschmelzen zu gefüllten Balken |
| `flowfield` | Strömungsfeld | Gleichmäßig verteilte Stromlinien durch ein Rauschfeld |
| `waves` | Wellenlinien | Gestapelte Bergrücken mit verdeckten Linien |
| `topo` | Höhenlinien | Topografische Karte einer Zufallslandschaft |
| `circles` | Kreis-Packung | Dicht gepackte Kreise mit Ringen, Spiralen oder Schraffuren |
| `truchet` | Truchet-Muster | Kacheln mit Viertelkreisen, die zu endlosen Linien verschmelzen |
| `harmonograph` | Harmonograph | Gedämpfte Pendelkurve, eine einzige durchgehende Linie |

Plotter-Optimierungen:
- Flächen werden mit Schraffur passend zur **Stiftbreite** gefüllt, als eine durchgehende Linie.
- Linien werden verbunden und so sortiert, dass möglichst wenig Leerfahrt entsteht.
- Jeder Stift bekommt eine eigene Ebene (Inkscape-Layer).
- Angezeigt werden Linienlänge, Leerfahrt und geschätzte Plotzeit.

```bash
python3 -m plotart list                                   # alle Generatoren + Parameter
python3 -m plotart render blocks -s 42 -p cols=60 --paper A4 --png
python3 -m plotart random -n 10                           # 10 Zufallsbilder
```

Eigener Generator: neue Datei in `plotart/generators/` anlegen und in `plotart/generators/__init__.py` importieren.

```python
from ..params import Param
from . import register

@register("gitter", "Mein Gitter", "Kurze Beschreibung", [Param("n", "Anzahl", 20, 2, 100, 1)])
def generate(d, rng, noise, p):
    x0, y0, x1, y1 = d.box               # Zeichenfläche in mm
    for i in range(p["n"] + 1):
        x = x0 + (x1 - x0) * i / p["n"]
        d.line(x, y0, x, y1)             # layer=2 für den zweiten Stift
```

## Projektaufbau

```
plotart/
├── sketch/            Skizzen-Sprache (p5-ähnliche API), Renderer, Exporte, Beispiele
│   ├── animation.py   Bild-für-Bild-Ausführung (setup/draw), Live-Eingaben
│   ├── video.py       MP4/WebM/GIF/PNG-Sequenz-Export (mit Ton)
│   ├── three.py       3D: Geometrie, Projektion, Licht · export3d.py: glTF/OBJ
│   ├── audio.py       Ton-Analyse · occlusion.py: verdeckte Linien · geometry2d.py: Schraffur, shapely
│   ├── shader.py      GPU-Shader: GLSL-Vorbau, moderngl (Desktop), WebGL2 (Browser)
│   ├── algorithms/    Baukasten: growth, simulation, life, physics, organic, motion, analog, layout, textile, engrave, technical, scenery, meshes, emergence, databend, rigid, lettering, compose, patterns, ornament, mathart, material, glitch, automata, city, worlds
│   ├── gpu.py         GPU-Partikel und Fraktal-Wolken: WebGPU (Desktop und Browser), Ersatz in numpy · galaxy.py: Galaxie
│   ├── edition.py     Merkmale, Seltenheiten, Metadaten, Galerie · tiles.py: Großformat auf mehreren Blättern
│   ├── fills.py       Flächen füllen · strokefont.py + hershey.json: Einstrich-Schriften · laser.py, stl.py: Dateien für Maschinen
│   ├── recipe.py      Code, Seed und Regler in PNG/SVG · palettes.py: eigene Paletten · errors.py, errorcodes.py: verständliche Fehler mit Nummer
│   ├── live_inputs.py Webcam und Sensoren · printpdf.py: Druck-PDF mit Beschnitt
├── learn/             Kurse: Inhalte (courses/), Prüfung der Aufgaben (model.py, look.py), Übung → Projekt (project.py)
├── prints/            Kunstdruck: Rechnen in Druckgröße, Farbprofile, PDF/X, TIFF, Papier und Rand, Prüfung, Zertifikat
├── machines/          Plotter und Laser ansteuern: Geräte, Planung, Protokolle, simulierte Platinen, Simulation
├── live/              Live-Verbindung: WebSocket, Vermittlung, Bild/Linien/Körper, Ordner für die Programme
├── apps/              andere Programme: Austausch mit Zeichenprogrammen, LED-Streifen, Ordner und Vorlagen (templates/)
├── cables/            die Bausteine (Ops) für cables
├── touchdesigner/     Baustein „plotart“ (td_core.py, td_build.py), Renderer und Script-TOP-Vorlage
├── osc.py             OSC über UDP (reines Python)
├── languages/         Processing (processing.py, pde_convert.py), R (r.py), Kotlin (kotlin.py, kotlin_src/), OpenSCAD (scad.py), openFrameworks (openframeworks.py, of_src/), Processing-Bibliotheken (pde_libs.py); Beispiele
├── nodes/             Baustein-Editor: catalog.py (Grundbausteine), media.py (Bilder, Ton),
│                      scenes.py (3D, Simulation, Shader), shaders.py (GLSL), compiler.py (Graph → Skizze)
├── tempo.py           Ableton Link für den Live-Modus
├── videoout.py        Video live an andere Programme (NDI, Spout)
├── viewer.py          Skizze als eigenständige Web-Seite (mit Einbett-Ansicht)
├── embed/             Einbetten: component/ (React-Komponente, Kopierseite), react/ (Startprojekt mit React Three Fiber)
├── blender/           Blender-Anbindung: Szene, Geometrie, Aufbau (bpy), Add-on, Paket
├── generators/        fertige Plotter-Generatoren
├── static/            Studio (studio.html, studio.css, ui.js, extras.js, druck.js, werkbank.js, inputs.js), Kurse (lernen.html, lernen.js, lernen-lauf.js), Fehlernummern (fehler.js), Ausgabefenster, Generator-Seite, Code-Editor (CodeMirror 5, MIT),
│                      Symbole (icons.svg), Schriften (fonts/), Vorschaubilder der Beispiele (thumbs/), LIZENZEN.txt
├── bridge.py          gemeinsame Schnittstelle für Server, Worker-Prozess und Browser
├── web.py             lokaler Server (Skizzen in eigenem Prozess mit Zeitlimit, Export-Jobs)
├── sketchfiles.py     Skizzen-Ordner (Speichern/Laden)
├── backups.py         automatische Sicherungen
├── project.py         Projektdatei .plotart
├── settings.py        eigene Kürzel, Codebausteine, Arbeitsbereiche
└── cli.py             Kommandozeile
tools/build_web.py     baut die Browser-Version (Pyodide)
tools/release.py       legt eine neue Version an (Text aus docs/neu/, Ergebnis in plotart/CHANGELOG.md)
tools/build_thumbs.py  rechnet fehlende Vorschaubilder für neue Beispiele
docs/                  To-do-Liste (ROADMAP.md), andere Programme (programme.md), cables, TouchDesigner, Live-Verbindung, Sensoren (Arduino), Bibliotheken, Spickzettel von-processing.md, Algorithmic-Art-Musterwerk
```

## Ausblick

- ~~Stufe 2 – Animation~~ ✓
- ~~Stufe 3 – Blender~~ ✓
- ~~Stufe 4 – Bilder & Daten~~ ✓ · ~~Stufe 5 – Pixel & Filter~~ ✓ · ~~Stufe 6 – Kuration & Serien~~ ✓
- ~~Stufe 7 – Ton & Interaktion~~ ✓ · ~~Stufe 8 – 3D in der Skizze~~ ✓ (dazu OSC/TouchDesigner, Web-Seiten-Export)
- ~~Stufe 10 – GPU-Shader~~ ✓ · ~~Algorithmen-Baukasten~~ ✓ · ~~Mathe-Kunst~~ ✓ · ~~Live & VJ~~ ✓ · ~~Editionen & Großformat~~ ✓
- Alles Weitere steht in der **[To-do-Liste](docs/ROADMAP.md)**:
  - Website-Anbindung
  - KI-Assistent
  - weitere Eingaben (Körper-Tracking, Live-Daten) und Ausgabemaschinen
  - Desktop-App für macOS

## Tests

```bash
python3 -m unittest discover -s tests          # Blender-Tests laufen mit, wenn `bpy` installiert ist
```
