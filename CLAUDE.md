# CLAUDE.md – Übergabe für neue Sitzungen

plotart ist ein Werkzeug für **generative und algorithmische Kunst** in Python. Es bietet:
- eine p5.js-artige Skizzen-Sprache und ein Live-Studio im Browser,
- Export als PNG, SVG, Video, 3D, Blender und Web-Seite,
- Plotter-Export als Zusatz-Feature.

Die aktuelle Version steht in `plotart/__init__.py`, ihr Inhalt in **`plotart/CHANGELOG.md`**. Die To-do-Liste steht in **`docs/ROADMAP.md`**, die Funktionsübersicht in **`README.md`**.

## Vorgaben des Nutzers (immer einhalten)

- **Sprache:**
  - Deutsch mit österreichischen Begriffen, z. B. „Jänner“ statt „Januar“.
  - Penible Rechtschreibung und Grammatik.
  - Direkter, ruhiger Ton auf Augenhöhe.
- **Form:**
  - Antworten klar gegliedert: Überschriften, Aufzählungen, Fettdruck.
  - Keine Textwüsten.
- **Quellen:** Bei Fakten und Rechercheergebnissen immer Quellen mit Links angeben.
- **Bei Code:**
  - Vor jeder Änderung ansagen, welche Datei bearbeitet oder neu angelegt wird und wo.
  - Bestehenden Code nie versehentlich überschreiben, sondern nachvollziehbar erweitern.
- **Schwerpunkt:**
  - Die Desktop-Version zuerst.
  - Plotter nur als Nebenfeature.
- **Vor größeren neuen Blöcken** kurz den Plan nennen und die Reihenfolge abstimmen.
- **Rechner:** Der Nutzer arbeitet unter **Windows (PowerShell)**. Befehle für ihn immer einzeln, Zeile für Zeile angeben.

## Git

- Basis für Pull Requests: `main` (angelegt am 28. Dezember 2026 vom Stand 1.16.0). Neue Arbeit kommt auf einen eigenen Branch und per PR nach `main`.
- Standard-Branch auf GitHub ist `main` (seit 28. Dezember 2026); jeder Push dorthin veröffentlicht die Web-App.
- Commit-Nachrichten auf Deutsch, kurz und mit Aufzählung der Änderungen.
- Nach dem Push den GitHub-Actions-Lauf prüfen (`.github/workflows/pages.yml`):
  - Jobs: build, compat 3.11/3.13 (mit Mesa-OpenGL für Shader-Tests), windows, kotlin, react, blender, app (Windows-Installer), deploy, release.

## Versionen (Vorgabe des Nutzers: immer dokumentieren, was neu ist)

- **Eine Quelle:** `plotart/CHANGELOG.md` speist „Was ist neu“ im Studio (rechts unten auf die Version klicken) und die Versionen auf GitHub. Keine zweite Liste anlegen.
- **Bei jeder Änderung,** die man im Programm bemerkt: eine Zeile in `docs/neu/<thema>.md`, verständlich für Nutzer (Aufbau in `docs/neu/LIESMICH.md`).
- **Nummern:** 2.x.0 für neue Funktionen, 2.0.x nur für Korrekturen, 3.0.0 für einen großen Schritt. Die Nummer vergibt nur, wer zusammenführt. Parallele Branches lassen sie unverändert.
- **Neue Version:** `python tools/release.py 2.1.0 "Titel"` sammelt `docs/neu/`, schreibt den Eintrag und die Nummer. Die Nummer steht nur in `plotart/__init__.py`.
- **GitHub:** Nach der Übernahme in `main` legt der Workflow aus demselben Eintrag die Version (`v2.1.0`) an, wenn alle Prüfungen bestanden sind.

## Befehle

```bash
pip install -e ".[full]"                    # Pillow, numpy, imageio-ffmpeg, shapely, moderngl, wgpu
plotart                                     # Studio auf http://localhost:8765
plotart sketch 44 --png                     # Beispiel rendern → output/
python -m unittest discover -s tests        # alle Tests (Blender-Tests nur mit bpy)
PLOTART_TEST_BROWSER=1 python -m unittest tests.test_studio_browser   # Bedienprobe mit Playwright
python tools/build_web.py --out site        # Browser-Version (Pyodide)
```

## Architektur (Kurzfassung)

- **`plotart/sketch/`** – die Skizzen-Sprache:
  - `core.py`: Klasse `Sketch` mit dem `@api`-Dekorator und den Kategorien in `CATEGORIES`
  - `runner.py`: Ausführung, Namensraum, camelCase-Aliase
  - `animation.py`: `setup()`/`draw()`, Live-Eingaben, Aufnahme
  - `render_svg.py`, `export.py`: Renderer und Exporte, PNG über Pillow
  - `tools.py`: Helfer, registriert mit `@tool(kategorie, needs_rng)`
  - `algorithms/`: growth.py, simulation.py, patterns.py, mathart.py, material.py, life.py, ornament.py, glitch.py, physics.py, organic.py, motion.py, analog.py, layout.py, textile.py, engrave.py, technical.py, scenery.py, meshes.py, meshfile.py (`load_mesh`), emergence.py, databend.py, rigid.py, lettering.py, compose.py, penlines.py (Linienstile für den Stift), automata.py (Zellautomaten), city.py (Städte, BSP-Baum), worlds.py (Gelände, Planeten, Höhlen, Verliese)
  - `three.py` (3D), `shader.py` (GLSL über moderngl bzw. WebGL2), `gpu.py` (WebGPU-Partikel: wgpu am Computer, navigator.gpu im Browser, sonst numpy), `galaxy.py` (Galaxie; WGSL und numpy immer gemeinsam ändern, `tests/test_worlds.py` vergleicht), `audio.py`, `occlusion.py` (verdeckte Linien), `geometry2d.py` (Schraffur, shapely)
  - `examples/01–175`, `180–187`, `200`, `220–223`, `240–243`, `250–260`, `270–284` (frei: 118, 119, 125–129, 176–179, 188–199; vergeben: 201–219 Sprachen, 224–239 andere Programme, 244–249 Kunstdruck, 261–269 Stift, 285–289 Welten und Automaten): die Beispiel-Skizzen; der Docstring ist das „Konzept“, seine erste Zeile der Titel
- **`plotart/bridge.py`:** gemeinsame JSON-Befehle für Server, Worker-Prozess und Pyodide. Befehle mit Nutzer-Code gehören in `USER_CODE_COMMANDS`.
- **`plotart/web.py`:** lokaler Server mit Skizzen-Worker-Prozess, Export-Jobs, OSC und SSE.
- **`plotart/static/`** – das Studio:
  - `studio.html`: Aufbau und Logik, mit CodeMirror 5
  - `studio.css`: das gesamte Aussehen (Farben als Variablen für hell und dunkel; Gelb nur für Hauptaktion und aktiven Zustand)
  - `ui.js` (`window.UI`): Menü, Dialog `ask()`, Hinweise, Suche (Strg+K), Beispiel-Galerie, Lineale, Trennlinien
  - `plotter.js` (`Plotter`) und `plotter.css`: Bereich „Plotter“ in `#areaPlotter`, Einstellungen als Tabelle `FIELDS` (neue Einstellung = eine Zeile dort und in `options()`), angemeldet mit `Areas.register`, von außen `Plotter.show(art)`; `plot_start` nur hier und nur nach dem Bestätigungsdialog. Ein Lauf geht weiter, wenn der Bereich geschlossen wird, Stopp bleibt in der Pille `#plotPill`
  - `machines.js` (`Machines`): Laser-, STL- und Einbett-Exporte
  - `rahmen.js` und `rahmen.css`: Bereiche und Einstellungen. `Areas.go("plotter")` wechselt, `Areas.register(id, { open(sub), close() })` meldet eine Seite an (Behälter `#area…`), `Settings.add({ id, label, icon, text, order, build(el), show(el) })` einen Abschnitt. „Arbeiten“ bleibt darunter immer aufgebaut. Alles, was plotart und nicht das Werk betrifft, gehört in die Einstellungen, nie ins Datei-Menü
  - `start.js` (`Start`): Startseite. `werke.js` (`Werke`): Wechsel des Werks (`fresh()`), Bausteine-Knopf, Sprachwechsel mit Rückfrage; `setCode(text, true)`, wenn es dasselbe Werk bleibt
  - `hints.js` (`Hints`, ohne Abhängigkeiten) und `hinttexts.js`: Erklärzeile. Jedes neue Bedienelement bekommt `data-hint="Name: was es ist und macht"`
  - `extras.js` (`Extras`): Rückgängig, Verlauf, Rezept im Bild, Paletten, Skizzen-Übersicht, Regler-Vergleich; `druck.js` (`Druck`): Fenster „Kunstdruck“ mit `druck.css`; `inputs.js` (`Inputs`): Webcam, Sensoren (Web Serial), Leinwand-Aufnahme; Aussehen in `extras.css`
  - `icons.svg`: Symbole (Lucide), Verwendung `<svg class="ic"><use href="icons.svg#name"/></svg>`, keine Emojis in der Oberfläche
  - `thumbs/`: Vorschaubilder der Beispiele, erzeugt mit `python tools/build_thumbs.py`
  - Neue Bereiche rechts: Knopf in `.rail` und `<section>` in `.side`; neue Exporte: `<details class="exp">` im Bereich Export; Befehle zusätzlich in `openPalette()`
- **`plotart/nodes/`:** Baustein-Editor. `catalog.py` = Grundbausteine, `media.py` = Bilder und Ton, `scenes.py` = 3D, Simulation, Shader (`@node(…)`, der Dekorator genügt für einen neuen), `shaders.py` = GLSL-Texte, `compiler.py` = Graph → Skizze, Graph steht als Kommentar am Ende der `.py`; Oberfläche in `static/nodes.js` und `static/nodes.css` (Haken in `studio.html`: `NodeEditor.codeLoaded()`, `.markLine()`). Beispiele 130–139.
- **`plotart/machines/`:** Plotter und Laser. `profiles.py` (Geräte), `motion.py` (Tempo), `job.py` (Prüfung, Zeiten), `drivers.py` (EBB, GRBL, DrawCore), `virtual.py` (simulierte Platinen), `runner.py` (Start, Pause, Stopp), `setup.py` (Optionen → Auftrag), `prepare.py` (Blatt, Ränder, Aufräumen, Prüfungen, SVG und Pixel als Quelle), `testsheet.py` (Testblätter), `console.py` (`plotart plot`), `player.html` (Simulation). Regeln: Nichts bewegt sich ohne `start(bestätigung)`, `stop()` wirkt immer. Nur simuliert getestet.
- **`plotart/prints/`:** Kunstdruck. `raster.py` und `coverage.py` (eigener Renderer in Gleitkommazahlen, unabhängig von `export.py`), `color.py` (ICC, Druckvorschau, Farbwarnung, CMYK), `layout.py` (Papier, Passepartout), `compose.py` (Blatt, Beschnitt), `tiff.py`, `pdfx.py`, `check.py` (Prüfung), `sheets.py` (Probedruck, Zertifikat, Verzeichnis), `job.py` (`Settings` → Dateien), `console.py` (`plotart druck`). Befehle im Server: `print_preview`, `print_options`, `print_profile_fetch`, `print_profile_add`, Export-Format `print`. PSO-Profile (FOGRA51/52) nie ins Repo legen, die Lizenz verbietet die Weitergabe. Neue Formen im SVG-Renderer auch in `raster.py` und `pdfx.py` nachziehen.
- **Dateien für Maschinen:** `sketch/fills.py`, `sketch/strokefont.py` + `hershey.json` (Lizenzhinweis muss dabei bleiben), `sketch/laser.py`, `sketch/stl.py`.
- **Stifte:** `sketch/pens.py` (Sets: Breite, ungefähre Farben). Auftrags-Optionen `light_first`, `marks`, `repeat`, `first_line` in `machines/job.py`; Stifte behalten ihre Nummer (`Layer.number`), auch wenn sich die Reihenfolge ändert.
- **Kurse:** Paket `learn/` (Kern ohne Oberfläche): `courses/*.py` = Inhalte (`COURSE.lesson(…)`; Startcode besteht nicht, Lösung besteht), `look.py` = was eine Prüfung sieht, `project.py` = Übung → Werk oder Plotter-Projekt (echte Linien zuerst, sonst Näherung mit Hinweis). Seite `static/lernen.html` mit `lernen.js` und `lernen-lauf.js` (p5.js, TypeScript, Three.js, GLSL im Browser), im Studio als iframe im Bereich „Kurse“. Python rechnet `learn_run`. Titelbilder: `node tools/build_course_covers.js`.
- **Fehlernummern:** `sketch/errorcodes.py` (`ENTRIES`, `code_for()`), im Browser `static/fehler.js` mit denselben Regeln (`kurse.json`, `fehler.json` kommen aus `learn.pages()`). Vergebene Nummern nie umwidmen; neue Meldungen des Programms brauchen einen Eintrag.
- **Alltag im Studio:** `sketch/recipe.py` (Code im PNG/SVG), `sketch/palettes.py` (eigene Paletten, `.plotart/` im Skizzen-Ordner), `sketch/errors.py` (deutsche Fehler), `sketch/live_inputs.py` (letzter Stand von Kamera und Sensoren), `sketch/printpdf.py`. Paletten, Kamera und Sensoren reisen bei jedem Befehl mit: `bridge.apply_context()`.
- **Werkbank im Studio:** `static/werkbank.js` (`Werkbank`) und `werkbank.css`: Zwischenspeicher, Sicherungen, Projektdatei, Zahlen ziehen, Bearbeiten im Bild, Ebenen, A/B-Vergleich, Warteschlange, Kürzel, Bausteine und Arbeitsbereiche für die Einstellungen (`tuneInto()`, neue Kürzel in `ACTIONS` eintragen). Python-Seite:
  - `sketch/layers.py` (Ebenen; Einstellungen reisen als `params["__layers__"]`), `sketch/codeedit.py` (`Tracer` merkt sich, welcher Aufruf welche Form zeichnet, `edit()` ändert Zahlen im Code)
  - `backups.py`, `settings.py`, `project.py`; alles in `.plotart/` im Skizzen-Ordner
  - `sketch/worker.py`: `SketchWorker` mit Ersatz-Prozess (sofortiger Abbruch), `WorkerPool` für Vorschaubilder. `FRONT_COMMANDS` in `web.py` laufen im Haupt-Prozess und lassen sich abbrechen, `sketch_view` rechnet ein zweites Bild daneben
  - `ExportQueue` in `web.py`: wartende Aufträge melden `state: "running"` und `waiting: true`
- **Windows-App:** `plotart/desktop.py` (läuft hinter dem Fenster: Ordner, Updates, Pakete; Befehle `desktop_…`, nur mit `PLOTART_APP=1`), `static/desktop.js` (`Desktop`), `desktop/host/` (C#, WebView2: Fenster, zweiter Start, Schließen), `desktop/build.py` und `plotart.iss` (Installer), `desktop/test_app.py` (Probe auf echtem Windows, läuft in `.github/workflows/desktop.yml` bei jedem Push). Regeln:
  - Seite und Fenster reden nur über feste Wörter (`closing`, `quit`, `stay`, `install`, `folder`, `close`), nie über Pfade.
  - Neue Python-Pakete mit Nummer und Prüfsumme in `desktop/requirements.txt` eintragen. NDI, Ableton Link und andere mit einschränkender Lizenz nicht mitliefern, sondern über `install_hint()` nachladen lassen.
  - Das Update holt `plotart-setup.exe` aus der neuesten Version auf GitHub; ohne diese Datei meldet die App kein Update.
- **Einrichtung:** `plotart/setup_check.py` (Befehle `setup_…`: Programme suchen und über winget installieren, Grafik prüfen, Paketkatalog, Suche, pypi.org) und `static/setup.js` (`Setup.open("einrichtung", "java")`, `Setup.open("pakete", "scipy")`). Beides sind Abschnitte in `Settings` (`rahmen.js`), ebenso „Updates und Ordner“ in `desktop.js`; der Hinweis beim ersten Start füllt `#startSetup`. Neue Programme in `PROGRAMS`, neue Vorschläge in `CATALOG` eintragen (vorher prüfen, ob es das Paket fertig für Python 3.13 unter Windows gibt). winget nie mit `--accept-…` aufrufen: Lizenzen bestätigt der Nutzer selbst. `pypi_names.txt` entsteht mit `tools/build_pypi_names.py`.
- **Weitere Module:**
  - `plotart/blender/`: Brücke zu Blender
  - `plotart/live/`: Live-Verbindung über WebSocket auf dem Studio-Port. `websocket.py` (RFC 6455, reines Python), `hub.py` (wer verbunden ist, wer was bekommt, wer darf), `stream.py` (Linien, Körper), `kit.py` (Ordner und Patches für cables, Skript für TouchDesigner; veränderte Patches nie überschreiben). Protokoll: `docs/live-verbindung.md`, nur zusammen mit `cables/ops/` und `touchdesigner/td_core.py` ändern. Verbundene Programme können nie Code schicken; `do_POST` in `web.py` weist fremde Web-Seiten ab
  - `plotart/cables/ops/`: acht Ops für cables 0.9.0. Kern-Ops in den Patches (`CORE_OPS` in `kit.py`) müssen in der veröffentlichten Version existieren
  - `plotart/touchdesigner/`: `td_core.py` (Logik) und `td_build.py` (baut den Baustein „plotart“), getestet nur an `tests/td_mock.py`; dazu der Script-TOP-Renderer
  - `plotart/apps/`: andere Programme, nutzt die Live-Verbindung mit. `vector.py` (Austausch mit Zeichenprogrammen), `leds.py`, `commands.py` (Befehle `app_…` im Server), `kits.py` + `templates/<programm>/` (Dateien für die Programme; von Nutzern geänderte nie überschreiben). Dazu `sketch/layered.py` (SVG mit Ebenen, jede Form heißt `form<Nummer>`) und `sketch/edits.py` (Änderungen vergleichen, zusammenführen, anwenden). Origin „null“ (Figma) nur mit dem Schlüssel aus `.plotart/verbindung.key`. Oberfläche: `static/apps.js` (`Apps`)
  - `plotart/static/connect.js` (`Connect`): Bereich „Verbinden“ und Abschnitt „Verbindungen“ in den Einstellungen (`Connect.setup`)
  - `plotart/osc.py`: OSC über UDP
  - `plotart/tempo.py`: Ableton Link (im Server-Prozess); `plotart/videoout.py`: NDI/Spout (im Worker)
  - `plotart/static/ausgabe.html`: Ausgabefenster, bekommt die Bilder per BroadcastChannel vom Studio
  - Live-Coding: `Animation.hot_swap()` in `animation.py`, angestoßen von `anim_live` mit `hot: true`
  - `plotart/sketch/edition.py`: Merkmale, Seltenheiten, Metadaten, `galerie.html`; `plotart/sketch/tiles.py`: Großformat
  - `plotart/viewer.py`: Web-Seiten-Export; mit `?embed=1` Einbett-Ansicht, Nachrichten an die umgebende Seite mit `plotart: "ready"` usw.
  - `plotart/embed/`: Einbett-Paket (`sketch --embed`) und React-Startprojekt (`plotart react`), Befehl `embed_package`; `component/PlotartWerk.jsx` und das Nachrichten-Protokoll in `viewer.py` immer gemeinsam ändern. Echter npm-Build mit `PLOTART_TEST_REACT=1`
  - p5.js-Modus: `runP5()`/`p5Doc()` in `studio.html`, Sketch im sandbox-iframe `#p5View`, Nachrichten mit `plotartP5`
  - R: `plotart/languages/r.py` (Befehl `r_run` im Server); im Browser `webRCall()` in `studio.html` mit webR 0.6.0 vom CDN
  - `static/langs.js` (`Langs`): Hydra, OpenSCAD, openFrameworks, p5-Erweiterungen (`P5_EXT`), Bereich „Bibliotheken“; `figuren.js` (Spielfiguren), `viewer3d.js` (3D-Ansicht im iframe). Hydra (AGPL) und openscad-wasm (GPL) lädt der Browser mit SHA-256-Prüfung vom CDN, nie mitliefern
  - `static/tslang.js` (`TsLang`) und `ts-worker.js`: TypeScript und Three.js. Der Worker übersetzt, prüft Typen und liefert Vorschläge; das Ergebnis läuft als ES-Modul im selben iframe `#p5View`. Sprachen aus eigenen Dateien melden sich mit `Langs.register()` an. `vendor/*.pack` (gzip-JSON) entstehen nur mit `tools/build_ts_vendor.mjs`; TypeScript bleibt bei 6.x, weil 7 nicht im Browser läuft. Der Rahmen ist bei Three.js innen immer so breit wie das Bild (`fitFrame()`), `devicePixelRatio` ist dort 1
  - `languages/desktop.py`: Befehle, die nur der Server kann (`pde_run`, `pde_lib_*`, `scad_run`, `of_run`, `asset_get`); `scad.py` (Regler aus Kommentaren, auch im Browser über `scad_prepare`), `openframeworks.py` + `of_src/`, `pde_libs.py` (Paketnamen in `pde_imports.json`, erzeugt mit `tools/build_pde_imports.py`). Echter Test mit `PLOTART_TEST_OF=1`
  - Kotlin: `plotart/languages/kotlin.py` (Befehle `kotlin_run`, `kotlin_status`), Kotlin-Teil in `kotlin_src/`: `Host.kt` (Hilfsprozess mit Compiler), `Studio.kt` (Regler, Bilder), `Window.kt`/`media.kt`/`params.kt` ersetzen Dateien von gȧrt, `gart-src.zip` ist gȧrt (Commit in `GART`) ohne die ersetzten Dateien, `hotreload/`, `sweeper/` und `video/`. Echte Tests mit `PLOTART_TEST_KOTLIN=1`
  - `plotart/languages/`: Processing ausführen (`processing.py`, Befehl `pde_run` im Server) und nach plotart übertragen (`pde_convert.py`, Befehl `pde_convert`); Studio-Sprachwahl `state.lang`

## Regeln im Code

- **Kern in reinem Python:**
  - Optionale Pakete (Pillow, numpy, shapely, moderngl, scipy) nur bei Bedarf importieren.
  - Fehlt ein Paket, eine freundliche deutsche Fehlermeldung mit dem Installationsbefehl ausgeben.
- **Python 3.11 kompatibel bleiben**, denn Blender und TouchDesigner nutzen 3.11.
- **Zufall immer über `sk.rng`** bzw. `needs_rng=True`, damit derselbe Seed dasselbe Bild ergibt.
- **Namen und Texte:** Texte für Nutzer und Funktionsbeschreibungen auf Deutsch; die API-Namen auf Englisch (snake_case).
- **Neue Funktionen bekommen immer:**
  - eine Beispiel-Skizze (fortlaufende Nummer, also als Nächstes 176, ab 180 belegt) samt Vorschaubild (`python tools/build_thumbs.py`),
  - Tests in `tests/`,
  - einen Eintrag im README.
- **Browser-Version:** Braucht eine neue Funktion ein Pyodide-Paket (numpy, shapely, Pillow), die Erkennung in `tools/build_web.py` und `plotart/viewer.py` ergänzen.
- **Studio-CSS:** `[hidden]{display:none!important}` ist gesetzt, deshalb Elemente mit `el.hidden` ein- und ausblenden.

## Offene Punkte (Stand 19. Oktober 2026)

- **Reihenfolge abgestimmt** (19. Oktober 2026), jeweils als eigener Block mit Version, Beispielen, Tests, README:
  1. ✅ II – Mathe-Kunst (1.11.0)
  2. ✅ E – Live/VJ (1.12.0): Live-Coding ohne Neustart, Takt (Tap, Ableton Link), Ausgabefenster, NDI/Spout
  3. ✅ D – Editionen (1.13.0): feature(), Seltenheiten, Metadaten, Galerie-Seite, Großformat in Kacheln
  4. I – Mehrsprachen-Studio: ✅ Processing (1.14.0), ✅ p5.js (1.15.0), ✅ R (1.16.0, Rscript bzw. webR), ✅ Kotlin (1.26.0, gȧrt), ✅ React (1.27.0)
  5. C – KI-Assistent: wartet auf die Entscheidung des Nutzers zum (kostenpflichtigen) Anthropic-API-Schlüssel
- **Werkzeuge am Rechner des Nutzers** (geprüft 21. Oktober 2026): Processing 4.5.7 unter `C:\Program Files\Processing` (CLI geht); R 4.6.1 unter `C:\Program Files\R\R-4.6.1`, nicht im PATH, ohne Pakete (ggplot2, aRtsy, jsonlite fehlen); Java nur 8 (Kotlin/OPENRNDR braucht 17+ und Gradle); Node über nvm, aber keine Version aktiv.
- **Entscheidungen Block I** (21. Oktober 2026): p5.js 1.11.13 mitgeliefert (`static/vendor/p5.min.js`, wird ins iframe eingebettet, weil ein sandbox-iframe nicht von localhost laden darf); R-Pakete jsonlite, ggplot2, aRtsy, svglite in die R-Bibliothek des Nutzers installiert; Node 24 kommt über scoop (`%USERPROFILE%\scoop\apps\nodejs-lts\current`), nvm wurde nicht verändert; für Kotlin/Gradle gibt es ein JDK 25 in IntelliJ IDEA (`scoop\apps\idea\current\IDE\jbr`), Gradle 9.8 und Kotlin 2.4 über scoop.
- **Schleimpilz (Physarum):** ✅ (1.17.0, Klasse `Physarum` in `algorithms/simulation.py`, braucht numpy).
- **VII – Farbe & Material** (28. Dezember 2026, 1.18.0): Aquarell, Marmorpapier, Domain Warping, Farbmischung.
- **VIII Lebende Systeme, IX Ornament & Muster, X Glitch & Bild** (28. Dezember 2026, 1.19.0): Module `life.py`, `ornament.py`, `glitch.py`, Beispiele 69–78. Der Nutzer will erst weiter ausbauen, bevor etwas nach `main` übernommen wird.
- **XI Wachstum & Physik** (28. Dezember 2026, 1.20.0): Modul `physics.py`, Beispiele 79–81.
- **XII 3D & organische Formen** (28. Dezember 2026, 1.21.0): Modul `organic.py`, Beispiele 82–85.
- **XIII Bewegung & Struktur** (28. Dezember 2026, 1.22.0): Modul `motion.py`, Beispiele 86–88.
- **XIV Analog & Fläche** (28. Dezember 2026, 1.23.0): Module `analog.py`, `layout.py`, Beispiele 89–99, nach Vorlagen des Nutzers (Techniken selbst nachgebaut, kein fremder Code).
- **XV Textil, Gravur & Farbversatz** (28. Dezember 2026, 1.24.0): Module `textile.py`, `engrave.py`, `technical.py`, `rgb_split()` in `core.py`, Beispiele 100–117, angeregt von linjal.app und adamfuhrer.com (Techniken selbst nachgebaut).
- **XVI Landschaft, Glas & Plakat** (28. Dezember 2026, 1.25.0): Modul `scenery.py`, Beispiele 140–145, die restlichen Arten nach linjal.app.
- **XVII GPU-Partikel** (28. Dezember 2026, 1.26.0): Modul `sketch/gpu.py`, Beispiele 120–124. Jede Änderung an einem WGSL-Kernel auch in der numpy-Fassung nachziehen; `tests/test_gpu.py` vergleicht beide Bilder.
- **XVIII Baustein-Editor** (28. Dezember 2026, 1.26.0): Paket `plotart/nodes`, Beispiele 130–139.
- **1.26.0** führt außerdem Kotlin (Block I) mit allen anderen Teilen zusammen.
- **III, V, VI** (28. Dezember 2026, 1.28.0) sind gebaut:
  - **XIX Polyeder, Kuppeln & Gitter:** Modul `meshes.py`, Beispiele 146–149
  - **XX Kolonien, Inseln & kaputte Daten:** Module `emergence.py`, `databend.py`, Beispiele 150–156
  - **XXI Körper, Schrift & Farbharmonien:** Module `rigid.py`, `lettering.py`, `compose.py`, Beispiele 157–162, Spickzettel `docs/von-processing.md`
- **A & G Plotten, Laser, 3D-Druck** (28. Dezember 2026, 1.28.0): Paket `machines`, Beispiele 180–185, Selbstbau-Seite `docs/plotter-selbstbau.md`. Bedienung im Studio seit 1.29.0. Offen: Test an echten Geräten.
- **XXII Neue Studio-Oberfläche** (29. Dezember 2026, 1.29.0): Aufbau, Aussehen und Bedienung neu, Desktop zuerst; alle Funktionen und Kürzel bleiben. 1.29.0 führt auch Einbettung (1.27.0), neue Algorithmen und Plotten (beide 1.28.0) zusammen.
- **XXIII Live-Verbindung mit cables und TouchDesigner** (29. Dezember 2026, 2.0.0): Paket `live`, Beispiele 170–175, Bereich „Verbinden“. cables 0.9.0 echt getestet. Offen: Test in TouchDesigner auf dem Rechner des Nutzers.
- **XXIV Alltag im Studio** (29. Dezember 2026, 2.0.0): Rückgängig, Bild wieder öffnen, Paletten, Fehlertexte, Skizzen-Übersicht, Webcam und Sensoren, Kurs, Regler-Vergleich, Druck-PDF; Beispiele 163–169. Offen: Test mit echter Kamera und echtem Arduino.
- **XXV Andere Programme** (29. Dezember 2026, 2.0.0): Paket `apps`, Beispiele 220–223, `docs/programme.md`. Echt getestet: Inkscape 1.2, Godot 4.5, VS Code (code-server). Offen: alle anderen Programme und echte Boards.
- **XXVI Kunstdruck** (29. Dezember 2026, 2.0.0): Paket `prints`, Beispiele 240–243 (244–249 frei); ersetzt den Bereich „Druck-PDF“ im Studio, `--pdf` bleibt. Offen: PDF/X mit einem Druckerei-Prüfprogramm testen, erster echter Druck.
- **XXVIII Stiftzeichnungen** (29. Dezember 2026): Modul `penlines.py`, `sketch/pens.py`, Beispiele 250–260 nach fünf Fotos des Nutzers (Techniken selbst nachgebaut). Offen: Stift-Einstellungen an echten Stiften und Papieren prüfen.
- **XXX Neue Aufteilung** (29. Dezember 2026, 2.2.0): Bereiche Start, Kurse, Arbeiten, Plotter, Einstellungen mit Zahnrad, Nummern (`sketchfiles.py`, `.plotart/.nummern.json`), Erklärzeile. Danach abgestimmt: 2.3.0 Kurse und Fehlernummern, 2.4.0 Tempo, Regler live im Code, Versionen. KI-Anbindung verschoben.
- **XXXII Einrichtung und Python-Pakete** (29. Dezember 2026, 2.2.0): `setup_check.py`, `static/setup.js`.
- **XXXI Bereich „Plotter“** (29. Dezember 2026, 2.2.0): `static/plotter.js`, `machines/prepare.py`, `machines/testsheet.py`. Regeln: Aufräumen ändert das Bild nicht sichtbar (0,02 mm), Annäherungen aus Pixeln werden so genannt, `flatten(tol=…)` rechnet in Millimetern der Ausgabe. Offen: Test an echten Geräten.
- **XXVII Werkbank** (29. Dezember 2026, 2.0.0): automatische Sicherungen, sofortiger Abbruch, Projektdatei, Zahlen ziehen, Bearbeiten im Bild, Ebenen, A/B-Vergleich, Export-Warteschlange, Kürzel, Codebausteine, Arbeitsbereiche; Beispiele 186, 187. Grenze: Formen in Skizzen mit `apply_edits()` lassen sich im Bild nicht anfassen.
- **XXIX Welten & Automaten** (29. Dezember 2026): Module `automata.py`, `city.py`, `worlds.py`, `sketch/galaxy.py`, `key_is_down()`, Beispiele 270–284. Angeregt von Galaxcelerate und Plotropolis (ohne Lizenzangabe, deshalb eigener Code). Offen: Galaxie auf einer echten Grafikkarte testen, Hafenstadt plotten.
- **XXXIII Kurse und Fehlernummern** (29. Dezember 2026, 2.3.0): Paket `learn`, `lernen.html`, `errorcodes.py`, `trim()`, Beispiel 300 (301–305 frei). Offen: Kurse für Hydra, OpenSCAD und openFrameworks; Plotter-Projekte auf echtem Papier prüfen.
- **Zwei Reddit-Beiträge** aus r/generative waren in der Cloud nicht abrufbar. Der Nutzer soll sie beschreiben oder einen Screenshot schicken.
- **Website-Plattform** des Nutzers noch unbekannt; sie entscheidet über die Website-Anbindung und die React-Komponente.
- **Stufe 9 – Windows-App** (29. Dezember 2026): gebaut und auf dem Windows-Rechner von GitHub geprüft. Offen: Test am Rechner des Nutzers (`docs/windows-app.md`), Signatur (kostenpflichtig), macOS.
