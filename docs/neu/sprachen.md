### Neu

- **Bibliotheken für Processing:** Im Bereich „Bibliotheken“ kannst du das ganze Verzeichnis von Processing durchsuchen, mit einem Klick einbauen und die mitgelieferten Beispiele öffnen. Fehlt einer Skizze eine Bibliothek, bietet das Studio sie von selbst an.
- **Ton, Physik und Spielfiguren in p5.js:** Klänge, fallende Körper, Figuren mit Tastatursteuerung, Pinselstriche und Filmkorn sind eingebaut und werden geladen, sobald du ihre Befehle verwendest.
- **Hydra:** Live-Visuals mit kurzen Befehlsketten schreiben, mit Reglern, Ton vom Mikrofon und Videoaufnahme, auch im Browser.
- **OpenSCAD:** 3D-Modelle als Code schreiben. Zahlen am Anfang werden zu Reglern, das Modell lässt sich mit der Maus drehen und als STL für den 3D-Druck speichern. Läuft auch im Browser, ohne Installation.
- **openFrameworks:** Programme in C++ schreiben und die Bilder samt Reglern im Studio sehen. Braucht ein installiertes openFrameworks; unter Linux getestet, unter Windows noch nicht.
- **3D-Modelle laden:** load_mesh() holt STL-, OBJ- und OFF-Dateien in die Skizze (Beispiel 200).
- **Elf neue Beispiele in den anderen Sprachen:** darunter ein kleines Hüpfspiel, Klangscheiben, Zahnräder und eine Vase zum Drucken.

### Verbessert

- **Dateien in p5.js:** loadImage(), loadTable() und andere finden jetzt die Dateien aus dem Bereich „Daten“.

### Behoben

- **Processing-Skizzen ohne draw():** Sie blieben bis zum Zeitlimit hängen und zeigen ihr Bild jetzt sofort.
- **Regler in p5.js:** Bei schnellen Skizzen erschienen sie manchmal nicht, und alte Regler blieben nach dem Wechsel der Skizze stehen.
- **Übertragung von Processing nach plotart:** Zeilen mit import machten das Ergebnis unbrauchbar. Jetzt steht dort ein Hinweis, welche Bibliothek fehlt.
