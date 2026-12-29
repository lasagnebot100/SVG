# plotart – To-do-Liste

Leitlinie: plotart ist in erster Linie ein Werkzeug für **generative und algorithmische Kunst**. Plotter-Funktionen sind ein schönes Zusatz-Feature.

Legende: ✅ erledigt · 🔨 in Arbeit · ⬜ geplant

## ✅ Technische Baustellen (Windows-Prüfung, 19. Oktober 2026)

Vorher: 118 Tests unter Windows 11 und Python 3.14, davon 3 Fehlschläge und 1 Fehler. Nachher: 120 Tests, alle grün, mit und ohne Pillow/numpy/shapely.

- ✅ **Kodierung:** Die Tests lesen und schreiben Dateien jetzt mit `encoding="utf-8"` (vorher `UnicodeDecodeError` unter cp1252).
- ✅ **Shader-Fehlermeldungen:** `_shader_error()` erkennt auch das NVIDIA-Format `0(12) : error C…`; neuer Test ohne GPU.
- ✅ **Portable Schriftnamen:** `"sans"` und `"sans-bold"` in `find_font()` wählen eine Schrift des jeweiligen Systems; Windows-Nutzerschriften werden gefunden. Beispiel 23 und das README nutzen `"sans-bold"`.
- ✅ **Schriften in `series.py` und `raster.py`:** über `find_font()` statt fester DejaVu-Dateien.
- ✅ **Test für Beispiel 35:** wird ohne Pillow übersprungen.
- ✅ **CI:** neuer Job `windows` (Python 3.11 und 3.14).
- ✅ **README:** Abschnitt „Unter Windows (PowerShell)“.
- ✅ **`pyproject.toml`:** `requires-python = ">=3.11"`.
- ✅ **Web-Seiten-Export (gefunden bei Block II):** Der Worker-Code in `viewer.py` war seit 1.10.0 ungültig (`\(` im JS-Template-Literal), exportierte Seiten starteten nicht. Behoben in 1.11.0, mit Regressionstest.
- ✅ **Umgeleitete Ausgabe unter Windows:** `plotart` und `tools/build_web.py` stürzten bei Ausgabe in Datei, Pipe oder CI-Log an „✓“ und „→“ ab (cp1252). Behoben in 1.11.0, mit Test.
- ✅ **Studio über „localhost“ unter Windows (gefunden bei Block E):** jede Anfrage dauerte ~300 ms, weil der Browser zuerst IPv6 (`::1`) versucht; der Live-Modus lief mit 3 Bildern/s. Der Server antwortet jetzt auch auf `::1` – 2 ms pro Anfrage. Behoben in 1.12.0, mit Test.
- ✅ **PNG-Export ohne Pillow:** freundliche Meldung „PNG-Export braucht Pillow: pip install Pillow“ statt Traceback; das SVG wird trotzdem geschrieben.
- ⬜ **Offen:** `text_paths()` in der Browser-Version (Pyodide) hat keine Systemschriften. Eine freie Schrift (z. B. DejaVu Sans) mitliefern. Teilweise gelöst (1.28.0): `text_points()` und `line_text()` nutzen dort die eingebaute Linienschrift.

## ⬜ Neue Wünsche (Oktober 2026) – noch nicht begonnen, Reihenfolge wird abgestimmt

### I – Mehrere Sprachen im Studio („Mehrsprachen-Studio“)

Gemeinsam für alle Sprachen: Seed, Regler (`param`), Varianten, Favoriten, Export (PNG/SVG/Video) und Web-Seite bleiben gleich.

- ✅ **p5.js / JavaScript-Modus** – Version 1.15.0: läuft im abgeschirmten Rahmen, auch am iPad; `plotart.param()`, Seed, PNG, WebM; p5.js 1.11.13 mitgeliefert
  - ⬜ JavaScript-Farbhervorhebung, Ausgabefenster und Web-Seiten-Export für p5-Sketches
- ✅ **Processing (Java, `.pde`)** – Version 1.14.0, `plotart/languages/`:
  - ✅ Sketches mit dem installierten Processing ausführen (`Processing cli`, sonst `processing-java`), Seed, Fehler mit Zeile
  - ✅ Bilder und Animationen ins Studio holen (Sprachwahl, Player, PNG)
  - ✅ Konverter nach plotart-Python (`pde_convert.py`, Studio „⇄ nach plotart“, `plotart pde`)
  - ⬜ Java-Farbhervorhebung im Editor (CodeMirror-Modus „clike“ müsste dazukommen)
- ✅ **R-Kunst** – Version 1.16.0, `plotart/languages/r.py`:
  - ✅ R-Skripte (aRtsy, ggplot2) über `Rscript` am Computer, mit Seed, Reglern (`plotart_param()`) und Fehlerzeile
  - ✅ R im Browser über webR 0.6.0
  - ✅ Beispiele: Basisgrafik, aRtsy, ggplot2
- ✅ **Kotlin (gȧrt)** – Version 1.26.0, `plotart/languages/kotlin.py`:
  - ✅ Kotlin-Programme mit gȧrt und Skia im Studio: Seed, Regler, Animationen, Fehlerzeile; braucht nur Java 21 oder neuer
  - ✅ gȧrt statt OPENRNDR, weil OPENRNDR zum Zeichnen ein OpenGL-Fenster braucht und Skia direkt Bilder liefert
  - ⬜ Kotlin-Farbhervorhebung im Editor, SVG-Export aus Kotlin, Maus und Tastatur
- ✅ **Processing-Bibliotheken und p5-Erweiterungen** (Dezember 2026), `languages/pde_libs.py`, `static/langs.js`:
  - ✅ Verzeichnis von Processing durchsuchen, installieren, Beispiele öffnen; fehlende Bibliotheken anbieten
  - ✅ p5.js: Ton, Physik, Spielfiguren, Pinsel, Filmkorn, `// @lib` für andere
  - ✅ TypeScript (mit Typprüfung) und Three.js (3D), beide ohne Internet; Szenen lassen sich nach plotart, GLB, STL und als Web-Seite übernehmen
- ✅ **Hydra, OpenSCAD, openFrameworks** (Dezember 2026), mit Reglern, Seed und Beispielen
  - ⬜ openFrameworks unter Windows (MSYS2) und macOS am echten Rechner testen
- ✅ **React** – Version 1.27.0, `plotart/embed/`:
  - ✅ React-Komponente `<PlotartWerk>` mit Seed, Reglern, Pause und PNG (`plotart sketch … --embed`)
  - ✅ Startprojekt mit React Three Fiber (`plotart react`): generative 3D-Szene und 3D-Modell der Skizze
  - ✅ Knöpfe im Studio unter Exportieren › Website (seit 1.29.0)

### ✅ II – Mathe-Kunst (Version 1.11.0, Modul `algorithms/mathart.py`, Beispiele 51–59)

- ✅ **Numerische Integration als Bild und Animation:** `riemann()` mit links/Mitte/rechts, Trapez und Simpson, Fehlerflächen; `integrate()`; Funktions-Plotter `Graph` und `formula()` für Formeln als Text
- ✅ **Kurven-Baukasten:** `lissajous()`, `rose()`, `harmonograph()`, `spirograph()`, `superformula()`, `Epicycles` (Zeichnung → Kreise), `fourier_approx()`
- ✅ **Differentialgleichungen:** `rk4()`, `phase_portrait()`, `attractor()` (Lorenz, Rössler, Aizawa, Thomas, Halvorsen, Clifford, De Jong, Svensson, Hénon, Ikeda, Tinkerbell)
- ✅ **Fraktale:** `mandelbrot()`, `julia()` (auch als Shader, Beispiel 59), `newton_fractal()`, `ifs()`, `fractal_flame()`, `colorize()`
- ✅ **Komplexe Funktionen:** `domain_coloring()` in drei Stilen

### ✅ VII – Farbe & Material (Version 1.18.0, Modul `algorithms/material.py`, Beispiele 65–68)

- ✅ **Aquarell:** `watercolor()` mit geschichteten, verformten Polygonen
- ✅ **Marmorpapier:** `Marbling()` mit Tropfen, Ringen, Strichen, Kämmen und Wirbeln, als reine Vektoren
- ✅ **Domain Warping:** `domain_warp()`, auch als nahtlose Schleife
- ✅ **Farbmischung:** `mode="oklab"` und `mode="pigment"` bei `lerp_color()`, `color_ramp()`, `colorize()`; `mix_paint()`

### ✅ VIII – Lebende Systeme (Version 1.19.0, Modul `algorithms/life.py`, Beispiele 69–71)

- ✅ `ParticleLife()`, `PrimordialParticles()`, `Lenia()` mit vier Stilen

### ✅ IX – Ornament & Muster (Version 1.19.0, Modul `algorithms/ornament.py`, Beispiele 72–75)

- ✅ **Parkettierungen:** `tiling()` mit acht regelmäßigen Netzen, Spectre-Kachel, Penrose und Quasikristallen
- ✅ **Sternmuster:** `star_pattern()` nach Hankin
- ✅ **17 Wandmuster:** `wallpaper()`, dazu `apply_matrix()`
- ✅ **Klangfiguren:** `chladni()`, `ChladniSand()`

### ✅ X – Glitch & Bild (Version 1.19.0, Modul `algorithms/glitch.py`, Beispiele 76–78)

- ✅ `pixel_sort()`, `channel_shift()`, `slice_shift()`, `SlitScan()`, `stipple()`

### ✅ XI – Wachstum & Physik (Version 1.20.0, Modul `algorithms/physics.py`, Beispiele 79–81)

- ✅ `Lightning()`, `Fluid()`, `SoftBodies()`

### ✅ XII – 3D & organische Formen (Version 1.21.0, Modul `algorithms/organic.py`, Beispiele 82–85)

- ✅ `metaballs()`, `isosurface()`, `SurfaceGrowth()`, `lathe()`, `phyllotaxis()`, `phyllotaxis3d()`
- ✅ `mesh()` mit einer Farbe je Fläche

### ✅ XIII – Bewegung & Struktur (Version 1.22.0, Modul `algorithms/motion.py`, Beispiele 86–88)

- ✅ `Turmite()`, `Chain()`, `PhaseSeparation()`

### ✅ XIV – Analog & Fläche (Version 1.23.0, Module `algorithms/analog.py` und `layout.py`, Beispiele 89–99)

- ✅ `Photogram()`, `surface_lines()`, `InkPaper()`, `wave_lines()`, `motion_curve()`, `colorize(shift=…)`
- ✅ `rect_tiling()`, `grid_worms()`, `surface_points()`

### ✅ XV – Textil, Gravur & Farbversatz (Version 1.24.0, Module `algorithms/textile.py`, `engrave.py`, `technical.py`, Beispiele 100–117)

- ✅ `weave()`, `thread_colors()`, `sashiko()`, `dashes()`, `brick_layout()`
- ✅ `guilloche()`, `engrave()`, `halftone()`, `bulge()`, `morph_shapes()`, `ascii_art()`
- ✅ `circuit_board()`, `iso_point()`, `iso_box()`, `rgb_split()`

### ✅ XVI – Landschaft, Glas & Plakat (Version 1.25.0, Modul `algorithms/scenery.py`, Beispiele 140–145)

- ✅ `dither_colors()`, `hillshade()`, `glass_lights()`
- ✅ Pixellandschaft, vier Kartenarten, Glaslichter, Industrie-Etikett, Plakat mit Form und Wort, Messgeräte

### ✅ XVII – GPU-Partikel (Version 1.26.0, Modul `sketch/gpu.py`, Beispiele 120–124)

- ✅ `create_gpu_particles()`, `draw_gpu_particles()`: bis zu 8 Millionen Teilchen über WebGPU, eigene Kräfte in WGSL
- ✅ `create_fractal_form()`, `draw_fractal_cloud()`: beleuchtete 3D-Fraktale mit Übergang zwischen zwei Formen
- ✅ Ersatzweg über numpy, wenn es kein WebGPU gibt
- ⬜ Auf echten Grafikkarten messen (Windows, Mac, Handy)

### ✅ XVIII – Baustein-Editor (Version 1.26.0, Modul `plotart/nodes`, Beispiele 130–139)

- ✅ Bausteine verbinden statt Code schreiben, Übersetzung in eine normale Skizze
- ✅ Bausteine für Bilder, Ton, 3D, Simulationen und Shader (107 insgesamt)
- ⬜ Eigene Bausteine aus einer Gruppe machen; Vorschau direkt im Baustein

### ✅ XIX – Polyeder, Kuppeln & Gitter (Version 1.28.0, Modul `algorithms/meshes.py`, Beispiele 146–149)

- ✅ `polyhedron()`, `conway()`, `geodesic()`, `minimal_surface()`, `subdivide_mesh()`, `smooth_mesh()`, `extrude_faces()`, `lattice()`, `mesh_edges()`

### ✅ XX – Kolonien, Inseln & kaputte Daten (Version 1.28.0, Module `algorithms/emergence.py` und `databend.py`, Beispiele 150–156)

- ✅ `SmoothLife()`, `EdenGrowth()`, `percolation()`, `skeleton()`
- ✅ `jpeg_glitch()`, `data_glitch()`, `Datamosh()`, `noise_smear()`

### ✅ XXI – Körper, Schrift & Farbharmonien (Version 1.28.0, Module `algorithms/rigid.py`, `lettering.py`, `compose.py`, Beispiele 157–162)

- ✅ `RigidWorld()`, `Physics3D()`, `convex_hull()`
- ✅ `line_text()`, `text_points()`, `tendrils()`, `path_at()`, `path_part()`, `path_points()`, `path_length()`
- ✅ `harmony()`, `vary_color()`, `sort_colors()`, `arrange()`, `keyframes()`, `stagger()`, `oscillate()`

### ✅ III – Weitere Algorithmen (Ergänzung zu B)

- ✅ Physarum (Schleimpilz-Simulation) – Version 1.17.0, Klasse `Physarum`, Beispiel 64
- ✅ Langtons Ameise und Turmiten (1.22.0)
- ✅ Aquarell-Simulation (geschichtete, verformte Polygone) – siehe Block VII
- ✅ Glitch-Baukasten:
  - ✅ Pixel-Sortierung als Funktion (Block X)
  - ✅ Kanalverschiebung, Slit-Scan (Block X)
  - ✅ JPEG- und Daten-Glitch, Datamosh (Block XX)
- ✅ „Pixel-Noise-Malerei“: `noise_smear()` (Block XX)
- ✅ Kleinformat-Plots: Postkarte, A6, Visitenkarte, Quadrat 15 (Block XX)
- ✅ Presets für feine Stifte (`sketch/pens.py`)

### IV – Wissen & Ressourcen (r/generative-Wiki)

- ⬜ `docs/ressourcen.md`: kuratierte Lernliste (Bücher, Tutorials, Communities) mit Links
- ⬜ Werkzeug-Landkarte mit Brücken zu plotart, über OSC, Dateien oder Vorlagen:
  - Processing, openFrameworks, Nannou (Rust), Three.js
  - Houdini
  - SuperCollider, TidalCycles, VCV Rack

### ✅ V – Morphogenese (nach jasonwebb/morphogenesis-resources)

Schon vorhanden: DLA, Differential Growth, L-Systeme, Reaktion-Diffusion, Space Colonization, Zellautomaten, Boids, Verlet/Stoff, Delaunay/Voronoi, Lloyd, Marching Squares, WFC, Flow Fields.

- ✅ **Wachstum:**
  - ✅ Dielectric Breakdown (Lichtenberg-Figuren, 1.20.0)
  - ✅ Eden-Wachstum (Block XX)
  - ✅ Particle Life (1.19.0)
  - ✅ Primordial Particle System (1.19.0)
  - ✅ Physarum (1.17.0)
  - ✅ Spinodale Entmischung (Cahn-Hilliard, 1.22.0)
- ✅ **Kontinuierliche Automaten:** Lenia (1.19.0), SmoothLife (Block XX)
- ✅ **Mathe & Physik:**
  - ✅ Phyllotaxis (goldener Winkel, 1.21.0)
  - ✅ Fourier-Reihen (`Epicycles`, `fourier_approx()`, 1.11.0)
  - ✅ Chladni-Figuren (1.19.0)
  - ✅ Metaballs (1.21.0); Signed Distance Fields über `isosurface()`
  - ✅ Perkolation (Block XX)
  - ✅ Kinematik (Arme, Ketten, Tentakel, 1.22.0)
  - ✅ Medial-Achse: `skeleton()` (Block XX)
- ✅ **Code-Muster:**
  - ✅ gewichtetes Voronoi-Stippling (1.19.0)
  - ✅ Fluid-Simulation (1.20.0)
  - ✅ Soft-Body-Physik (1.20.0)
  - ✅ Polygon-Clipping über `shape_difference()` & Co. (shapely)
  - ✅ Kollisionen (Block XXI), Metaballs (1.21.0)
  - ⬜ CSG in 3D (Körper voneinander abziehen)
- ✅ **3D-Morphogenese:**
  - ✅ Isoflächen (1.21.0, Surface Nets statt Marching Cubes)
  - ✅ Laplace-Glättung, Polyeder und Conway-Operatoren, geodätische Kuppeln, Minimalflächen (Block XIX)
- ⬜ Lern-Abschnitt in `docs/ressourcen.md` mit den Original-Papers und Links

### ✅ VI – Processing-Bibliotheken als plotart-Gegenstücke

Ziel: Was diese Bibliotheken in Processing können, soll es in plotart auch geben, mit ähnlicher Bedienung.

- ✅ **Geomerative:** Schrift und Pfade zerlegen, abtasten, teilen; wachsende Schrift (Block XXI)
- ✅ **toxiclibs:** 3D-Physik mit Tüchern, Farbharmonien und Sortierung (Block XXI); Meshes (Block XIX), Isoflächen (1.21.0)
  - ⬜ NURBS-Flächen
- ✅ **HE_Mesh:** Unterteilen, Extrudieren, Gitter, Conway-Operatoren (Block XIX)
  - ⬜ Körper schneiden, biegen, verdrehen
- ✅ **HYPE** und **Ani:** Anordnungen, Oszillatoren, Übergänge (Block XXI)
- ✅ **Box2D:** starre Körper mit Kollisionen und Gelenken (Block XXI)
- ✅ **Mesh** (Lee Byron): Voronoi, Delaunay, Hülle
- ✅ Schon abgedeckt:
  - PeasyCam → `orbit_control()`
  - ControlP5 → `param()`-Regler
  - Minim/Sound → `load_audio()`
- ✅ Spickzettel [Von Processing zu plotart](von-processing.md)

### Offene Fragen

- ⬜ Zwei Reddit-Beiträge (r/generative) konnten nicht geöffnet werden. Beschreibung oder Screenshot nötig, um sie gezielt umzusetzen.

## ⬜ Website-Anbindung (eigene Website des Künstlers)

- 🔨 Serien und Favoriten als **Galerie-Paket** exportieren:
  - ✅ Serie mit `galerie.html`, `edition.json` und Metadaten je Werk (Titel, Konzept-Text, Seed, Merkmale) – Block D
  - ⬜ Bilder zusätzlich in Web-Größe (Vorschaubilder), Datum
  - ⬜ Favoriten als Galerie-Paket
- ✅ **Einbettbare Werke** – Version 1.27.0: `<iframe>`-Schnipsel zum Kopieren (`einbetten.html`), Vorschaubild, Start auf Klick, Maus und Finger
- ⬜ **Automatisch veröffentlichen**, je nach Plattform:
  - GitHub Pages / Netlify: per Git-Push
  - WordPress: über die REST-API
  - sonst: ZIP zum Hochladen

## 🔄 A – Plotter zu Ende denken (Version 1.28.0, Paket `plotart/machines`, Beispiele 180–182)

- ✅ Direkt plotten (AxiDraw, iDraw, GRBL) per Kommandozeile und Server-Befehl: Start mit Bestätigung, Pause, Fortsetzen, Sofortstopp, Stiftwechsel pro Farbe, Zeitschätzung pro Ebene
- ✅ Bedienung im Studio (seit 1.29.0): Simulation, Probelauf ohne Gerät, Start nur mit Bestätigung, Stopp jederzeit
- ✅ Eigener Bereich „Plotter“ (`static/plotter.js`): Papier, Ränder, Stiftdurchgänge, Aufräumen, Prüfungen, Testblätter, Vorschau in echter Größe
- ⬜ Test an echten Geräten (bisher nur simuliert)
- ✅ Plot-Simulation: Vorschau Strich für Strich, inklusive Leerfahrten (`--vorschau`)
- ✅ Flächen automatisch füllen: Schraffur, Kreuzschraffur, Spirale, Konturen, Punkte (pro Farbe einstellbar), `fill_lines()`
- ✅ Einstrich-Schriften (Hershey) für Text: `stroke_text()`
- ✅ Ähnliche Farben auf wenige Stifte zusammenlegen
- ✅ Linienstile (`algorithms/penlines.py`, Beispiele 250–260): Bänder, Faltenwurf, Bogenschraffur, Truchet in mehreren Größen, verschachtelte Vielecke
- ✅ Stift-Sets, helle Stifte zuerst, Passkreuze, mehrere Durchgänge, Weiterzeichnen ab einer Linie, Papier-Warnung, Vorschau mit Farbmischung

## ⬜ C – KI-Assistent im Studio (Claude)

- ⬜ „Beschreib, was du willst“ → Skizze schreiben oder ändern
- ⬜ Fehler erklären lassen, Varianten vorschlagen, Code kommentieren
- ⬜ KI-Kurator: aus vielen Seeds die stärksten auswählen

## ✅ D – Editionen & Präsentation (Version 1.13.0, Beispiele 62–63)

- ✅ Editionen wie bei Art Blocks und fxhash: `feature()`, Seltenheiten im Studio („Merkmale → Seltenheit prüfen“), Metadaten je Werk (`metadata/<seed>.json`, `edition.json`)
- ✅ Galerie-Seite einer Serie: `galerie.html` mit Filtern, Sortierung nach Seltenheit, Detailansicht
- ✅ Großformat-Druck: auf mehrere Blätter aufteilen (`tiles.py`, Studio „Großformat drucken“, `--tiles`), mit Schnittmarken, Klebe-Markierungen, PDF, SVG und Übersicht

## ✅ E – Live-Auftritt & VJ (Version 1.12.0, Beispiele 60–61)

- ✅ Vollbild-Ausgabe auf einem zweiten Bildschirm oder Beamer: `ausgabe.html` (📺 Ausgabe), scharf in voller Auflösung, Vollbild auf dem anderen Bildschirm per Window-Management-API
- ✅ Live-Coding ohne Neustart: `Animation.hot_swap()`, Zustand bleibt, Tippfehler halten nichts an
- ✅ Takt-Sync: `tempo()`, `bpm`, `beat`, `beat_phase`, `bar`, `on_beat()`, `beat_pulse()`; Tap-Tempo im Studio; Ableton Link über `plotart/tempo.py`
- ✅ Video an andere Programme: NDI und Spout (`plotart/videoout.py`)
- ⬜ Syphon (macOS) – fehlt noch, ohne Mac nicht testbar
- ⬜ Spout unter Python 3.14 – sobald es SpoutGL-Pakete dafür gibt

## 🔄 F – Neue Eingaben (Beispiele 163–166)

- ✅ Webcam als Bildquelle, live, mit Bewegungserkennung
- ⬜ Körper- und Hand-Tracking
- ✅ Sensoren über Arduino & Co. (Web Serial im Browser, `docs/sensoren.md`); ⬜ Test mit echtem Board
- ⬜ Live-Daten: Wetter, Uhrzeit, APIs

## 🔄 G – Weitere Ausgabemaschinen (Version 1.28.0, Beispiele 183–185)

- ✅ Laser-Cutter und Schneideplotter (SVG mit Schneid- und Gravurfarben, Schnittfugen-Ausgleich), Laser mit GRBL direkt
- ⬜ Stickmaschine (DST/PES)
- ⬜ CNC (G-Code)
- ✅ 3D-Druck (STL aus 3D-Formen, Reliefs und Lithophanien)

## ✅ H – Lernen (Paket `plotart/learn`, Seite `lernen.html`)

- ✅ 13 Kurse mit 95 Übungen in vier Stufen und acht Sprachen, dazu ein Plotter-Kurs
- ✅ Jede Übung wird eigenes Projekt oder Plotter-Projekt
- ✅ Fehlernummern mit Nachschlageseite
- ⬜ Kurse für Hydra, OpenSCAD und openFrameworks

## ✅ XXII – Neue Studio-Oberfläche (Version 1.29.0)

- ✅ Klarer Aufbau: Code links, Bild in der Mitte, rechts Regler, Favoriten, Daten und Export
- ✅ Helles und dunkles Aussehen, eigene Schrift, einheitliche Symbole statt Emojis
- ✅ Beispiel-Galerie mit Vorschaubildern und Suche, Befehlssuche (Strg/⌘ + K)
- ✅ Zoomen und Verschieben, Lineale, Regler-Werte eintippen, Fehler über dem Bild
- ⬜ Test auf dem Rechner und dem iPad des Nutzers

## 🔄 XXIII – Live-Verbindung mit cables und TouchDesigner (Version 2.0.0, Paket `plotart/live`, Beispiele 170–175)

- ✅ Verbindung über WebSocket in beide Richtungen: Bild, Regler, Werte, Linien, 3D-Körper
- ✅ cables: acht Bausteine, fünf fertige Patches, mit cables 0.9.0 getestet
- ✅ TouchDesigner: Skript baut den Baustein „plotart“, an einer Nachbildung getestet
- ⬜ TouchDesigner: Test im echten Programm auf dem Rechner des Nutzers
- ✅ Bereich „Verbinden“ im Studio, `live_image()`, `plotart live`
- ✅ Anleitungen von null: `docs/cables.md`, `docs/touchdesigner.md`
- ⬜ cables im Browser (cables.gl): eingebaut, aber nicht getestet

## ✅ XXIV – Alltag im Studio (Version 2.0.0, Beispiele 163–169)

- ✅ Rückgängig für Regler und Seed, Verlauf der letzten Bilder
- ✅ PNG und SVG mit Code, Seed und Reglern wieder öffnen (abschaltbar)
- ✅ Eigene Farbpaletten, auch aus einem Foto
- ✅ Verständliche Fehler auf Deutsch mit „Meinst du …?“
- ✅ Skizzen-Übersicht mit Ordnern und Papierkorb
- ✅ Regler-Vergleich, Druck-PDF mit Beschnitt und Schnittmarken

## 🔄 XXV – Andere Programme (Version 2.0.0, Paket `plotart/apps`, Beispiele 220–223)

- ✅ Inkscape, Illustrator, Affinity: Ebenen, Änderungen zurück in die Skizze; mit Inkscape 1.2 getestet
- ✅ Figma: Kopieren als Vektoren, eigenes Plugin
- ✅ Ableton Live (Remote Script) und Max (Patch) über OSC
- ✅ Godot (mit 4.5 getestet), Unity, Unreal
- ✅ VS Code: Erweiterung mit Vorschau, Reglern, Fehlern und Vorschlägen; mit code-server getestet
- ✅ LED-Streifen über USB und WLAN (`leds()`), Sensoren über WLAN
- ✅ Bereich „Verbinden“ im Studio, `plotart verbinden`, Anleitung `docs/programme.md`
- ⬜ Test in Illustrator, Affinity, Figma, Ableton Live, Max, Unity und Unreal
- ⬜ Test mit echtem Arduino, ESP32 und LED-Streifen

## ✅ XXVII – Werkbank im Studio (Version 2.0.0, Beispiele 186, 187)

- ✅ Automatische Sicherungen, Wiederherstellen nach einem Absturz
- ✅ Flüssige Vorschau beim Ziehen, sofortiger Abbruch, mehrere Rechnungen gleichzeitig
- ✅ Projekt als eine Datei (`.plotart`)
- ✅ Zahlen und Farben im Code mit der Maus verändern
- ✅ Formen und Punkte im Bild verschieben
- ✅ Ebenen, Vergleich mit Schieber, Export-Warteschlange
- ✅ Eigene Tastenkürzel, Codebausteine und Arbeitsbereiche
- ⬜ Formen auch in Skizzen mit `apply_edits()` im Bild anfassen

## 🔄 XXVI – Kunstdruck (Version 2.0.0, Paket `plotart/prints`, Beispiele 240–243)

- ✅ Bild in voller Druckgröße mit 16 Bit, Adobe RGB, TIFF und JPEG
- ✅ PDF/X-4 und PDF/X-1a mit Beschnitt, Vektoren wo möglich
- ✅ Farbprofile, Druckvorschau mit Papierton, Farbwarnung, begrenzter Farbauftrag
- ✅ Papierformate, Rand, Passepartout und Rahmen, Beschriftung
- ✅ Prüfung vor dem Druck, Probedruck auf A4
- ✅ Nummerierte Edition mit Zertifikat und Verzeichnis
- ⬜ PDF/X mit einem Druckerei-Prüfprogramm testen
- ⬜ Erster echter Druck

## 🔄 XXIX – Welten & Automaten (Dezember 2026, Beispiele 270–284)

- ✅ **Galaxie** zum Durchfliegen auf der Grafikkarte, Ersatz am Prozessor, Sternkarte für den Plotter
- ✅ **Hafenstadt** für den Stiftplotter, bei Nacht und als Stadtplan
- ✅ **Gelände** mit Erosion und Flüssen, Planeten, Höhlen, Verliese
- ✅ **Zellautomaten:** Regeln mit Namen und als Text, fallender Sand, Schneeflocken, Sandhaufen, Körper in 3D
- ⬜ Galaxie auf einer echten Grafikkarte testen
- ⬜ Hafenstadt mit echten Stiften plotten
- ⬜ Gelände als 3D-Körper für Druck und Blender

## 🔶 Stufe 9 – Desktop-App

- ✅ Windows: eigenes Programmfenster, Installer mit Python und allen Paketen, ohne Administratorrechte
- ✅ Update per Klick aus den Versionen auf GitHub
- ✅ Projektdateien per Doppelklick öffnen, wählbarer Skizzen-Ordner, Python-Pakete nachladen
- ⬜ Test auf einem echten Computer mit Grafikkarte, Kamera und angeschlossenen Geräten (Liste in `docs/windows-app.md`)
- ⬜ Signatur, damit Windows beim Installieren nicht warnt (kostet Geld, Entscheidung offen)
- ⬜ macOS

## 🔶 Neue Aufteilung (2.2.0 bis 2.4.0)

- ✅ 2.2.0: Startseite, Bereiche, Einstellungen mit Zahnrad, Nummern, Erklärzeile
- ✅ 2.2.0: eigener Bereich „Plotter“, Einrichtung und Python-Pakete
- ⬜ 2.3.0: ausführliche Kurse, Fehlermeldungen mit Nummer und Lösung
- ⬜ 2.4.0: schnellere Vorschau, Regler live im Code, Versionen zum Zurückgehen
- ⬜ KI-Anbindung (verschoben)

## ✅ Erledigt

- Stufe 1: Skizzen-Sprache und Studio
- Stufe 2: Animation
- Stufe 3: Blender
- Stufe 4: Bilder & Daten
- Stufe 5: Pixel & Filter
- Stufe 6: Kuration
- Stufe 7: Ton & Interaktion
- Stufe 8: 3D
- Stufe 10: GPU-Shader
- **B – Algorithmen-Baukasten:**
  - Wachstum: Differential Growth, DLA, Space Colonization
  - Simulation: Verlet-Physik, Boids, Zellautomaten, Game of Life, Reaktion-Diffusion
  - Muster: Wave Function Collapse, Truchet, Delaunay, TSP, Höhenlinien, Stromlinien, L-Systeme, Kreispackung
  - 15 Beispiele (36–50)
- **II – Mathe-Kunst** (siehe oben), 9 Beispiele (51–59)
- Weitere Bausteine:
  - OSC/TouchDesigner
  - Algorithmic-Art-Workflow
  - Web-Seiten-Export
  - shapely-Geometrie
