# Was ist neu in plotart

Diese Datei ist die einzige Quelle für „Was ist neu“ im Studio und für die Versionen auf GitHub.
Versionen: **2.x.0** neue Funktionen, **2.0.x** nur Korrekturen, **3.0.0** ein großer Schritt.
Neue Einträge schreibt `python tools/release.py`, die Regeln stehen in `CLAUDE.md`.

## 2.3.0 – Kurse und Fehlernummern (29. Dezember 2026)

### Neu
- **Kurse:** 13 Kurse mit 95 Übungen, gestaffelt von „Ohne Code“ bis „Profi“, für Python, Processing, p5.js, TypeScript, Three.js, Shader, R und Kotlin, dazu ein eigener Kurs für den Plotter. Der Code läuft beim Tippen, das Programm erkennt, welche Ziele erreicht sind, und merkt sich deinen Stand.
- **Eigenes Projekt aus jeder Übung:** Ein Knopf übernimmt deinen Stand ins Studio. Der zweite legt das Bild als Plotter-Projekt in Millimetern mit Rand auf ein A4-Blatt. Echte Linien bleiben echte Linien, wo es nur Bildpunkte gibt, steht „Näherung“ dabei.
- **Fehlernummern:** Jede Fehlermeldung trägt eine feste Nummer wie P201. Ein Klick darauf zeigt, was passiert ist, was hilft und ein Beispiel, das funktioniert. Die Liste lässt sich nach Nummer, Wort oder ganzer Meldung durchsuchen.
- **trim():** schneidet alles Gezeichnete am Rand ab, damit ein Plotter-Blatt nie über das Papier hinausgeht (Beispiel 300).

### Verbessert
- **Kurs im Studio:** Die bisherigen 15 Lektionen sind Teil des Kurses „Python: Grundlagen“. Dein Stand wird übernommen.

### Behoben
- **Wurzel aus einer negativen Zahl:** Mit Python 3.14 kam die Meldung auf Englisch, jetzt wieder auf Deutsch.

## 2.2.0 – Eigene Bereiche, Plotter und Einrichtung (29. Dezember 2026)

### Neu
- **Einrichtung:** plotart prüft deinen Computer und zeigt, was für welche Funktion noch fehlt, etwa Java für Kotlin oder R für ggplot2. Fehlendes installierst du mit einem Klick, plotart kontrolliert danach, ob es passt. Auch die Grafikkarte wird geprüft.
- **Python-Pakete finden:** Suche nach Name oder Zweck („Karte“, „MIDI“), Vorschläge nach Themen, und für die offene Skizze steht gleich da, welches Paket ihr fehlt.
- **Startseite:** Beim Öffnen wählst du, ob du lernen oder arbeiten willst. Das offene Werk und deine letzten Werke liegen gleich bereit. Wer lieber direkt loslegt, schaltet die Seite ab.
- **Bereiche:** Start, Kurse, Arbeiten und Plotter stehen oben nebeneinander. Beim Wechseln bleibt alles offen, wie es war.
- **Einstellungen:** Das Zahnrad ganz links öffnet einen eigenen Bereich für alles, was plotart betrifft: Aussehen, Speichern, Tastenkürzel, Codebausteine. Das Menü daneben gehört nur noch dem Werk.
- **Nummern:** Jedes Beispiel und jedes gespeicherte Werk hat eine Nummer, nach der du auch suchen kannst. Sie bleibt beim Umbenennen und Verschieben gleich.
- **Erklärzeile:** Ganz unten steht zu allem, worüber die Maus fährt, was es ist und was es macht.
- **p5.js nach Python übersetzen:** Einfache p5.js-Werke lassen sich beim Wechsel der Sprache übertragen. Was sich nicht übersetzen lässt, steht als Hinweis im Code.
- **Eigener Bereich „Plotter“:** In sechs Schritten vom Werk zum fertigen Blatt (Werk, Blatt, Stifte, Linien, Gerät, Prüfen), mit einer Vorschau in echter Größe.
- **Papier und Ränder:** Jedes Werk lässt sich auf A6 bis A1 oder ein eigenes Format einpassen, verschieben und vergrößern. Was über den Rand ragt, wird abgeschnitten und gemeldet.
- **Stifte einzeln einstellen:** Reihenfolge, Name, Farbe, Tempo, Stifthöhe und Wiederholungen je Stift. Mehrere Farben können sich einen Stift teilen, Ebenen bekommen auf Wunsch eigene Durchgänge.
- **Prüfen vor dem Zeichnen:** plotart sagt dir, was am Papier anders wird, zum Beispiel Flächen ohne Füllung, winzige Striche oder zu viel Tinte, und führt dich zur passenden Einstellung.
- **Testblätter:** Maßstab, Stiftbreite, Tempo und Stifthöhe ausprobieren, bevor das erste Werk aufs Papier kommt.
- **SVG-Dateien plotten:** auch Zeichnungen aus Inkscape, Illustrator oder Figma.
- **Bilder in Linien übersetzen:** Fotos und Shader werden zu Schraffur, deutlich als Annäherung gekennzeichnet.
- **Eine SVG je Stift** und eigene **Vorlagen** für Papier, Stifte und Gerät.

### Verbessert
- **Pakete hinzufügen:** Vor dem Laden siehst du, was das Paket macht, wie groß es ist und ob es zu plotart passt. Danach probiert plotart es aus. Pakete, die etwas Mitgeliefertes durcheinanderbringen würden, werden abgelehnt.
- **Verbindungen:** Jedes Programm wird einmal in den Einstellungen eingerichtet. Dort steht, wofür die Verbindung gut ist, was du brauchst und wie es geht. Rechts neben dem Bild bleibt, was das offene Werk betrifft.
- **Sprache wechseln:** Vor dem Wechsel sagt das Studio, ob sich das Werk übersetzen lässt, und bietet das letzte Werk in dieser Sprache, eine Vorlage oder Beispiele an. Regler, Seed und Datei sind beim Zurückwechseln wieder da.
- **Weniger Leerfahrt:** Wege werden stärker verkürzt, doppelte Linien nur einmal gezeichnet und überflüssige Punkte entfernt, ohne dass sich das Bild sichtbar ändert.
- **Befehlszeile:** `plotart plot` kennt Papier, Rand, Testblätter, SVG-Dateien und SVG-Ausgabe.

### Behoben
- **Suche in den Beispielen:** Das Suchfeld filtert wieder.
- **Beispiel öffnen:** Titel, Regler, Ebenen und Bild gehören ab dem Klick zum neuen Werk. Bisher blieben sie vom alten stehen, solange gerechnet wurde oder wenn ein Fehler auftrat, und im Interaktiv-Modus lief sogar das alte Werk weiter.
- **Bausteine:** Der Knopf lädt kein fremdes Beispiel mehr. Hat ein Werk keine Bausteine, ist er ausgegraut und erklärt, warum.
- **Vorlagen:** Eine unveränderte Vorlage fragt nicht mehr, ob du Änderungen verwerfen willst.
- **Kleine Kreise und Bögen** waren in Plotter- und Laserdateien sichtbar eckig. Jetzt weichen sie höchstens 0,02 mm von der echten Rundung ab.

## 2.1.0 – Windows-App, Stiftzeichnungen, Welten, TypeScript und Three.js (29. Dezember 2026)

### Neu
- **plotart als Windows-Programm:** Ein Installer, ein Symbol, ein eigenes Fenster. Python und alles andere Nötige sind dabei.
- **Update per Klick:** Gibt es eine neue Version, erscheint unten rechts ein gelber Knopf. Skizzen und die offene Arbeit bleiben erhalten.
- **Fester Platz für deine Dateien:** Skizzen und Exporte liegen unter Dokumente\plotart; im Datei-Menü kannst du den Ordner öffnen oder einen anderen wählen.
- **Projekte per Doppelklick:** Eine .plotart-Datei öffnet sich direkt im Programm.
- **Python-Pakete nachladen:** Im Datei-Menü unter „Python-Paket hinzufügen“, ohne Kommandozeile.
- **Linienstile für den Stift:** Linienbänder, Faltenwurf wie Stoff, gebogene Schraffur im Zickzack, Truchet-Bögen in mehreren Größen und verschachtelte Vielecke, jeweils als eine Funktion. Dazu elf Beispiele (250–260).
- **Stift-Sets:** Beim Zeichnen den Stift auswählen (z. B. STABILO point 88 oder Sakura Pigma Micron), plotart übernimmt die Breite und auf Wunsch nur die Farben des Sets.
- **Helle Stifte zuerst, Passkreuze, mehrere Durchgänge:** neue Einstellungen im Fenster „Zeichnen“. Passkreuze zeigen nach jedem Wechsel, ob der Stift richtig sitzt.
- **Weiterzeichnen nach einem Stopp:** plotart merkt sich die letzte Linie und bereitet den Rest der Zeichnung vor.
- **Papier-Warnung:** plotart sagt, wo so viel Tinte übereinanderliegt, dass dünnes Papier leiden kann.
- **Mischkarte (Beispiel 259):** Probeblatt, auf dem jeder Stift einmal über jedem anderen liegt.
- **TypeScript:** neue Sprache im Studio. Du zeichnest wie mit p5.js, dazu prüft das Studio die Typen und meldet Fehler auf Deutsch mit Zeilennummer. Drei Beispiele.
- **Three.js:** 3D-Szenen mit Licht, Schatten und Leucht-Effekten, mit Reglern und Seed. Mit der Maus drehen, mit dem Rad zoomen. Vier Beispiele, viele Anleitungen aus dem Netz laufen unverändert.
- **Szene nach plotart:** macht aus der Ansicht einer Three.js-Szene eine Zeichnung für Plotter, SVG und Druck. Außerdem lässt sie sich als 3D-Modell (GLB) und für den 3D-Druck (STL) speichern.
- **Als Web-Seite speichern:** TypeScript- und Three.js-Skizzen als eine einzige HTML-Datei, die ohne Studio und ohne Internet läuft.
- **Galaxie:** durch Millionen Sterne fliegen, mit Maus und Tastatur, Doppelklick bringt dich zu einem Stern (Beispiel 270). Als Sternkarte auch für den Plotter (271).
- **Hafenstadt:** jede Zahl beim Seed ist eine andere Stadt mit Türmen, Kränen, Schiffen, Autos und Straßenbäumen, als blattfüllender Ausschnitt oder ganze Insel, für den Stiftplotter mit einer Ebene je Farbe (272), bei Nacht (273) oder als Stadtplan (274).
- **Gelände, Planeten, Höhlen, Verliese:** Landschaften, in die Regen echte Flusstäler schneidet, und ganze Fantasiewelten (275–279).
- **Zellautomaten:** 13 fertige Regeln von Spiralen bis Waldbrand, eigene Regeln als kurzer Text, dazu fallender Sand, Schneeflocken, Sandhaufen und gewachsene Körper in 3D (280–284).
- **Gehaltene Tasten:** `key_is_down("w")` sagt in jeder Skizze, ob eine Taste gerade gedrückt ist.

### Verbessert
- **Vorschau beim Zeichnen:** zeigt die echte Stiftbreite und das Papier, und übereinanderliegende Farben mischen sich wie Tinte.
- **Flächen füllen:** Schraffuren mit Löchern und vielen Teilen entstehen mit viel weniger Heben und Senken, im dichten Beispiel 255 sinkt die berechnete Zeit von 3 h 44 min auf 1 h 05 min.
- **Beispiele über die Nummer:** `plotart sketch 25` meint jetzt genau Beispiel 25, auch wenn es 250 gibt.
- **Editor:** JavaScript und TypeScript sind jetzt farbig hervorgehoben, Strg+Leertaste schlägt passende Befehle vor (auch bei p5.js).
- **`mesh(…, in_order=True)`** zeichnet die Flächen in der Reihenfolge der Liste, statt sie nach Tiefe zu sortieren.

### Behoben
- **Plotter ohne verdeckte Linien:** Flächen in Papierfarbe ohne Umriss decken nur noch ab. Früher zeichnete der Plotter ihren Rand mit einem eigenen Stift.
- **Interaktiv-Modus:** Bei langsamen Skizzen flackern keine Bilder der Vorschau mehr dazwischen.

## 2.0.0 – Kunstdruck, Verbindungen und ein schnelleres Studio (29. Dezember 2026)

### Neu
- **Rückgängig:** Regler, Seed und Würfeln mit Strg+Z zurücknehmen und mit Strg+Umschalt+Z wiederholen.
- **Verlauf der letzten Bilder:** Unter „Favoriten“ stehen die letzten Bilder dieser Sitzung; ein Klick stellt eines wieder her.
- **Bild wieder öffnen:** Ein gespeichertes PNG oder SVG ins Studio ziehen, schon sind Code, Seed und Regler wieder da. Beim Export abschaltbar.
- **Eigene Farbpaletten:** Paletten selbst zusammenstellen oder aus einem Foto holen und in jeder Skizze verwenden.
- **Skizzen-Übersicht:** Alle eigenen Skizzen mit Vorschaubild sehen (Taste M), in Ordner legen, umbenennen und duplizieren; Gelöschtes lässt sich aus dem Papierkorb zurückholen.
- **Webcam:** Das Kamerabild und die Bewegung davor steuern die Skizze live. Das Bild bleibt auf dem eigenen Gerät.
- **Sensoren:** Messwerte von Arduino, ESP32 oder Raspberry Pi Pico live verwenden, mit Testwerten auch ohne Board.
- **Leinwand aufnehmen:** Als Video speichern, was gerade live zu sehen ist.
- **Eingebauter Kurs:** 15 Lektionen vom ersten Kreis bis zur Animation; das Studio überprüft die Aufgaben selbst.
- **Regler vergleichen:** Zwei Regler gegeneinander als Raster ansehen (Taste R) und das beste Bild übernehmen.
- **Sieben neue Beispiele:** Webcam, Sensoren, eigene Palette, Regler-Vergleich und ein Plakat zum Drucken.
- **Kunstdruck:** Druckdateien für Fine-Art-Labor, Druckerei oder eigenen Drucker erstellen, in voller Druckgröße gerechnet.
- **Druckvorschau:** Vorher sehen, wie die Farben auf dem Papier wirken, und welche sich im Druck sichtbar ändern.
- **Bestes Bild fürs Labor:** TIFF mit 16 Bit in Adobe RGB, damit Verläufe glatt bleiben.
- **PDF für die Druckerei:** PDF/X in Druckfarben mit Beschnitt und begrenztem Farbauftrag. Linien und Flächen bleiben meist scharf in jeder Größe.
- **Papier und Rahmen:** Gängige Formate, weißer Rand, Passepartout und passender Rahmen, mit Vorschau des fertigen Blatts.
- **Nummerierte Edition:** Nummer, Titel und Platz für die Unterschrift unter dem Bild, dazu Echtheitszertifikate und ein Verzeichnis der Auflage.
- **Prüfung vor dem Druck:** Hinweise zu Auflösung, Farben, feinen Linien und Beschnitt, bevor es Geld kostet.
- **Probedruck:** Ein A4-Blatt mit Ausschnitt, Helligkeiten und Farbfeldern zum Ausprobieren.
- **Vier neue Beispiele:** Morgenlicht, Linienfeld, Farbprobe und ein Blatt für eine Edition.
- **Verbindung zu cables:** Deine Skizze läuft live in cables mit, als Bild, als Linien im Raum oder als 3D-Körper. Fünf fertige Patches und acht Bausteine sind dabei.
- **Verbindung zu TouchDesigner:** Eine Zeile einfügen, und TouchDesigner bekommt einen fertigen Baustein mit Bild, Reglern, Werten, Linien und 3D-Körpern. Der Test in TouchDesigner selbst steht noch aus.
- **Regler von außen bewegen:** Beide Programme sehen alle Regler deiner Skizze und können sie steuern, zum Beispiel mit Musik oder der Maus.
- **Bilder aus anderen Programmen:** Mit live_image() holt eine Skizze das laufende Bild aus cables oder TouchDesigner und macht daraus etwa Linien für den Plotter.
- **Bereich „Verbinden“ im Studio:** Zeigt, wer verbunden ist, und legt die nötigen Dateien an.
- **Skizze ohne Studio laufen lassen:** Der Befehl „plotart live“ spielt eine Skizze für Installationen und Auftritte.
- **Sechs Beispiele (170–175):** Fernsteuerung, Linien im Raum, Körper, Bild zu Linien, Werte senden und Rückkopplung.
- **Einstieg von null:** Anleitungen für cables und TouchDesigner mit den ersten fünf Schritten.
- **In Inkscape, Illustrator oder Affinity weiterarbeiten:** Die Zeichnung öffnet sich dort in sauberen Ebenen. Was du verschiebst, umfärbst, löschst oder dazuzeichnest, erscheint nach dem Speichern in der Skizze, und die Regler funktionieren weiter. Mit Inkscape getestet, mit den beiden anderen noch nicht.
- **Verbindung zu Figma:** Zeichnungen als Vektoren einfügen oder mit einem eigenen Plugin Regler in Figma bewegen und Änderungen zurückschicken. Der Test in Figma selbst steht noch aus.
- **Verbindung zu Ableton Live und Max:** Pegel, Tempo und Makros bewegen das Bild, die Skizze startet Clips oder spielt Noten. Der Test in den echten Programmen steht noch aus.
- **Verbindung zu Godot, Unity und Unreal:** Bild und 3D-Körper der Skizze kommen in dein Spiel, in Godot und Unity live samt Reglern. Mit Godot getestet, mit Unity und Unreal noch nicht.
- **Skizzen in VS Code schreiben:** Eine Erweiterung zeigt Vorschau und Regler daneben, unterstreicht Fehler und schlägt alle Funktionen vor.
- **LED-Streifen:** Mit leds() leuchtet ein Streifen in den Farben der Skizze, über USB oder WLAN. Programme für Arduino und ESP32 sind dabei. Der Test mit einem echten Board steht noch aus.
- **Sensoren über WLAN:** Ein ESP32 schickt Messwerte ohne Kabel an sensor().
- **Vier Beispiele (220–223):** Blätter in Ebenen, Musik, LED-Streifen und eine Figur für Spiele.
- **Bibliotheken für Processing:** Im Bereich „Bibliotheken“ kannst du das ganze Verzeichnis von Processing durchsuchen, mit einem Klick einbauen und die mitgelieferten Beispiele öffnen. Fehlt einer Skizze eine Bibliothek, bietet das Studio sie von selbst an.
- **Ton, Physik und Spielfiguren in p5.js:** Klänge, fallende Körper, Figuren mit Tastatursteuerung, Pinselstriche und Filmkorn sind eingebaut und werden geladen, sobald du ihre Befehle verwendest.
- **Hydra:** Live-Visuals mit kurzen Befehlsketten schreiben, mit Reglern, Ton vom Mikrofon und Videoaufnahme, auch im Browser.
- **OpenSCAD:** 3D-Modelle als Code schreiben. Zahlen am Anfang werden zu Reglern, das Modell lässt sich mit der Maus drehen und als STL für den 3D-Druck speichern. Läuft auch im Browser, ohne Installation.
- **openFrameworks:** Programme in C++ schreiben und die Bilder samt Reglern im Studio sehen. Braucht ein installiertes openFrameworks; unter Linux getestet, unter Windows noch nicht.
- **3D-Modelle laden:** load_mesh() holt STL-, OBJ- und OFF-Dateien in die Skizze (Beispiel 200).
- **Elf neue Beispiele in den anderen Sprachen:** darunter ein kleines Hüpfspiel, Klangscheiben, Zahnräder und eine Vase zum Drucken.
- **Automatische Sicherungen:** Jede Änderung wird kurz danach gesichert. Nach einem Absturz holt ein Klick den letzten Stand zurück, ältere Stände stehen im Datei-Menü.
- **Projekt als eine Datei:** Skizze, Regler, Favoriten, Paletten, Bilder und Schriften gemeinsam sichern, weitergeben und wieder öffnen.
- **Im Bild arbeiten:** Mit „Bearbeiten“ (Taste E) Formen anklicken, verschieben, vergrößern, verdoppeln und löschen. Der Code ändert sich von selbst mit.
- **Punkte zum Ziehen:** Mit `handle()` und `handles()` Punkte und Linien anlegen, die sich im Bild mit der Maus verschieben lassen.
- **Zahlen und Farben im Code ziehen:** Eine Zahl anklicken und schieben, bei Farben öffnet sich die Farbauswahl. Ein Knopf macht aus der Zahl einen Regler.
- **Ebenen:** Teile einer Skizze ausblenden, sperren, umordnen, durchsichtig machen und mischen.
- **Zwei Bilder vergleichen:** Ein Bild festhalten (Taste A), etwas ändern und mit dem Schieber hin- und herziehen, auch mit Favoriten.
- **Export-Warteschlange:** Mehrere Bilder und Videos nacheinander im Hintergrund rechnen lassen, auch alle Favoriten auf einmal.
- **Eigene Tastenkürzel:** Jedes Kürzel selbst festlegen.
- **Codebausteine:** Fertige und eigene Code-Stücke mit Strg+J einfügen.
- **Arbeitsbereiche:** Aufteilungen des Fensters sichern und mit Alt+1 bis 4 wechseln.
- **Zwei neue Beispiele:** ein Bergsee aus Ebenen und ein Band aus ziehbaren Punkten.
- **Was ist neu:** rechts unten steht die Version. Ein Klick zeigt, was in jeder Version dazugekommen ist.

### Verbessert
- **Fehlermeldungen:** Fehler stehen auf Deutsch da, mit Vorschlag („Meinst du …?“) und dem richtigen Aufruf.
- **Palettennamen:** Groß- und Kleinschreibung ist egal, „Bauhaus“ findet „bauhaus“.
- **Druck-PDF:** Der bisherige Export ist jetzt Teil des Fensters „Kunstdruck“.
- **Fernsteuerung mit OSC:** Lässt sich im Bereich „Verbinden“ ein- und ausschalten, schickt an mehrere Programme zugleich und merkt sich die Einstellung.
- **SVG-Dateien laden:** Farben aus Stilvorlagen, Ebenen, Texte und Deckkraft von Gruppen werden jetzt erkannt.
- **Dateien in p5.js:** loadImage(), loadTable() und andere finden jetzt die Dateien aus dem Bereich „Daten“.
- **Tempo:** Beim Ziehen an Reglern bewegt sich das Bild laufend mit, schon gerechnete Bilder sind sofort da, Varianten und Vergleiche entstehen mehrfach gleichzeitig.
- **Abbrechen:** Endlos laufende Skizzen lassen sich sofort abbrechen, ohne auf einen Neustart zu warten.
- **Laufend speichern:** Auf Wunsch landet jede Änderung von selbst in der Datei (Datei-Menü).

### Behoben
- **Schutz vor fremden Webseiten:** Eine Webseite, die du gerade besuchst, kann keine Befehle mehr an das laufende Studio schicken.
- **Processing-Skizzen ohne draw():** Sie blieben bis zum Zeitlimit hängen und zeigen ihr Bild jetzt sofort.
- **Regler in p5.js:** Bei schnellen Skizzen erschienen sie manchmal nicht, und alte Regler blieben nach dem Wechsel der Skizze stehen.
- **Übertragung von Processing nach plotart:** Zeilen mit import machten das Ergebnis unbrauchbar. Jetzt steht dort ein Hinweis, welche Bibliothek fehlt.

## 1.29.0 – Neue Studio-Oberfläche (29. Dezember 2026)

### Neu
- **Aufbau:** Code links, Bild in der Mitte, rechts Regler, Favoriten, Daten und Export. Trennlinien lassen sich ziehen.
- **Hell und dunkel:** eigenes Aussehen für Tag und Nacht oder passend zum System.
- **Beispiel-Galerie:** alle Beispiele mit Vorschaubild, Gruppen und Suche.
- **Suche über alles:** Strg + K findet Befehle, Beispiele, Skizzen und Funktionen.
- **Zoomen und Messen:** Bild vergrößern und verschieben, Lineale am Rand, Werte von Reglern eintippen.
- **Zeichnen und Lasern im Studio:** Simulation, Probelauf ohne Gerät, Stopp jederzeit. Nichts startet ohne Bestätigung.
- **Export für 3D-Druck und Websites:** STL-Datei, Paket zum Einbetten und React-Projekt per Knopfdruck.

### Verbessert
- **Fehler:** stehen direkt über dem Bild, ein Klick springt zur Zeile im Code.

## 1.28.0 – Plotten, Laser, 3D-Druck und neue Algorithmen (28. Dezember 2026)

### Neu
- **Plotter ansteuern:** AxiDraw, iDraw und Geräte mit GRBL, mit Zeitschätzung und Stiftwechsel. Bisher nur mit simulierten Geräten geprüft.
- **Laser, Schneideplotter und 3D-Druck:** Dateien in echter Größe, Reliefs und Lithophanien.
- **Flächen füllen und Einstrich-Schrift:** Schraffur, Spirale oder Punkte statt Flächen, Text in einer einzigen Linie.
- **Polyeder, Kuppeln und Gitter:** Körper bauen, glätten und als Gitter zeigen.
- **Kolonien, Inseln und kaputte Daten:** Wachstum am Rand, Perkolation, JPEG- und Datamosh-Effekte.
- **Körper, Schrift und Farbharmonien:** Kollisionen, Tücher im Raum, Ranken, passende Farben zu einer Farbe.
- **Beispiele 146 bis 162 und 180 bis 185.**

## 1.27.0 – Einbetten in Websites (28. Dezember 2026)

### Neu
- **Werke einbetten:** fertiger Code für die eigene Website, mit Vorschaubild und Start auf Klick.
- **React:** Komponente für das Werk und ein Startprojekt mit 3D-Szene.

## 1.26.0 – Bausteine, GPU-Partikel und Kotlin (28. Dezember 2026)

### Neu
- **Baustein-Editor:** Bilder und Animationen aus verbundenen Bausteinen statt aus Code, mit 107 Bausteinen.
- **GPU-Partikel:** Teilchen und Fraktal-Wolken auf der Grafikkarte.
- **Kotlin:** Programme mit gȧrt laufen im Studio, mit Reglern und Animationen.
- **Beispiele 120 bis 124 und 130 bis 139.**

## 1.25.0 – Landschaft, Glas und Plakat (28. Dezember 2026)

### Neu
- **Landschaft und Glas:** gerasterte Farben, Karten mit Schattierung und Glaslichter.
- **Beispiele 140 bis 145:** Pixellandschaft, Karten, Etikett, Plakat und Messgeräte.

## 1.24.0 – Textil, Gravur und Farbversatz (28. Dezember 2026)

### Neu
- **Textil:** Gewebe, Sashiko-Stickerei und Ziegelmuster.
- **Gravur und Raster:** Guillochen, Kupferstich-Linien, Halbton und ASCII-Bilder.
- **Technik:** Leiterplatten, isometrische Körper und Farbversatz wie im Druck.
- **Beispiele 100 bis 117.**

## 1.23.0 – Analog und Fläche (28. Dezember 2026)

### Neu
- **Fotogramm und Tusche:** Tiefenschärfe, Lichthof und Korn; Tuschestriche mit Druckkurve.
- **Wellenlinien und bewegte Fraktale:** Linien aus zwei Bildern, Fahrten durch Fraktale.
- **Flächen füllen:** Rechteck-Aufteilungen, Würmer im Raster, Punkte auf Körpern.
- **Beispiele 89 bis 99.**

## 1.22.0 – Bewegung und Struktur (28. Dezember 2026)

### Neu
- **Langtons Ameise und Verwandte:** Muster aus einfachen Regeln.
- **Ketten:** Tentakel, Schlangen und Arme, die einem Ziel folgen.
- **Entmischung:** Flecken und Adern wie bei Öl und Wasser.
- **Beispiele 86 bis 88.**

## 1.21.0 – 3D und organische Formen (28. Dezember 2026)

### Neu
- **Verschmelzende Kugeln und Formel-Flächen:** weiche Körper im Raum.
- **Wachsende Haut:** Flächen, die Falten werfen oder Knospen treiben.
- **Blattspiralen und Drehkörper:** Anordnungen wie bei Sonnenblumen, Vasen und Gefäße.
- **Beispiele 82 bis 85.**

## 1.20.0 – Wachstum und Physik (28. Dezember 2026)

### Neu
- **Blitze:** Entladungen und Lichtenberg-Figuren.
- **Flüssigkeit:** Tinte, Rauch und Wirbel.
- **Weiche Körper:** quetschen und stapeln sich.
- **Beispiele 79 bis 81.**

## 1.19.0 – Lebende Systeme, Ornament und Glitch (28. Dezember 2026)

### Neu
- **Lebende Systeme:** Teilchen und Zellen, die sich zu Wesen ordnen.
- **Ornament und Muster:** Parkettierungen, islamische Sterne, 17 Tapetengruppen, Klangfiguren.
- **Glitch und Bild:** Pixel sortieren, Farbkanäle verschieben, Bilder aus Punkten.
- **Beispiele 69 bis 78.**

## 1.18.0 – Farbe und Material (28. Dezember 2026)

### Neu
- **Aquarell und Marmorpapier:** Lasuren und gezogene Tinte.
- **Farben mischen wie Farbe:** natürliche Verläufe und Pigmentmischung.
- **Beispiele 65 bis 68.**

### Behoben
- **Browser-Version:** numpy und der Export als Web-Seite funktionieren wieder.

## 1.17.0 – Schleimpilz (28. Dezember 2026)

### Neu
- **Schleimpilz:** Netze aus Adern, Waben und Fäden, mit Futterstellen (Beispiel 64).

## 1.16.0 – R im Studio (21. Oktober 2026)

### Neu
- **R:** Skripte mit Reglern und Seed, am Computer und im Browser, auch mit ggplot2 und aRtsy.

## 1.15.0 – p5.js im Studio (21. Oktober 2026)

### Neu
- **p5.js:** JavaScript-Sketches direkt im Studio, mit Reglern, Bild- und Video-Export.

## 1.14.0 – Processing im Studio (21. Oktober 2026)

### Neu
- **Processing:** eigene Sketches ausführen und einfache nach plotart übertragen.

## 1.13.0 – Editionen und Großformat (20. Oktober 2026)

### Neu
- **Editionen:** Merkmale und Seltenheiten je Variante, Metadaten und Galerie-Seite.
- **Großformat:** ein Bild auf viele Blätter verteilen, mit Schnittmarken und PDF.
- **Beispiele 62 und 63.**

## 1.12.0 – Live und VJ (19. Oktober 2026)

### Neu
- **Live-Coding:** Code ändern, ohne dass die Animation neu beginnt.
- **Takt:** Tempo tippen oder mit Ableton Link gleichlaufen.
- **Ausgabe:** eigenes Fenster für den Beamer, Bild an andere Programme über NDI und Spout.
- **Beispiele 60 und 61.**

### Behoben
- **Windows:** das Studio antwortet deutlich schneller.

## 1.11.0 – Mathe-Kunst (19. Oktober 2026)

### Neu
- **Kurven und Formeln:** Lissajous, Rosen, Spirographen, Funktionen als Text.
- **Fraktale und Attraktoren:** Mandelbrot, Julia, Lorenz und viele mehr.
- **Integration als Bild:** Flächen unter Kurven sichtbar machen.
- **Beispiele 51 bis 59.**

### Behoben
- **Export als Web-Seite:** startet wieder.

## 1.10.0 – Algorithmen-Baukasten (13. Oktober 2026)

### Neu
- **Wachstum:** Korallen, Kristalle und Bäume.
- **Simulation:** Stoff, Schwärme, Zellautomaten und Turing-Muster.
- **Muster:** Truchet, Höhenlinien, Stromlinien, L-Systeme und Kreispackungen.
- **Beispiele 36 bis 50.**

## 1.9.0 – Shader (13. Oktober 2026)

### Neu
- **Shader:** Bilder direkt auf der Grafikkarte rechnen, auch als Filter über der Zeichnung.
- **Beispiele 33 bis 35.**

## 1.8.0 – 3D, Ton und Teilen (13. Oktober 2026)

### Neu
- **3D:** Körper, Kamera und Licht, Export als 3D-Modell, verdeckte Linien für den Plotter.
- **Ton und Interaktion:** Animationen reagieren auf Musik, Maus, Tastatur, MIDI und OSC.
- **TouchDesigner:** plotart-Skizzen als Bildquelle.
- **Web-Seite:** eine Skizze als einzelne Datei teilen.
- **Beispiele 25 bis 32.**

## 1.6.0 – Bilder, Filter und Serien (13. Oktober 2026)

### Neu
- **Bilder und Daten:** Fotos, Tabellen, SVG-Dateien und Schrift als Formen verwenden.
- **Filter:** 16 Bildfilter, darunter Körnung und Rasterung.
- **Kuration:** Varianten vergleichen, Favoriten merken, Serien exportieren, frühere Fassungen zurückholen.

## 1.3.0 – Animation und Blender (13. Oktober 2026)

### Neu
- **Animation:** Zeitleiste, Einzelbilder und Export als Video oder GIF.
- **Blender:** Erweiterung und Export als Szene, auch als Relief.

## 1.0.0 – Der Anfang (12. Oktober 2026)

### Neu
- **Skizzen-Sprache und Studio:** generative Kunst mit Python, ähnlich wie p5.js, mit Live-Vorschau und Reglern.
- **Sieben Generatoren:** fertige Muster für den Stiftplotter, ganz ohne Code.
- **Web-App:** plotart läuft ohne Installation im Browser, auch am iPad.
