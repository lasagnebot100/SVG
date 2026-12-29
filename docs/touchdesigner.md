# plotart und TouchDesigner

TouchDesigner (TD) ist eine knotenbasierte Echtzeit-Umgebung für Installationen, Projektionen und Live-Visuals. plotart ist codebasiert und auf Skizzen, Druck, Plotter und Video ausgerichtet. Beide ergänzen sich: **plotart erzeugt die Form, TouchDesigner spielt sie live aus** – oder umgekehrt.

## 1. Begriffe: TD-Operatoren ↔ plotart

| TouchDesigner | Was es ist | Gegenstück in plotart |
|---|---|---|
| **TOP** (Texture Operator) | Bilder/Texturen auf der GPU | gerendertes Bild einer Skizze (PNG, Video-Frame) |
| **CHOP** (Channel Operator) | Kanäle mit Zahlen über die Zeit (LFO, Audio, MIDI, OSC) | `param()`-Regler, `osc()`, `midi()`, `load_audio()` |
| **SOP** (Surface Operator) | 3D-Geometrie | `box()`, `sphere()`, `mesh()` → `.obj`/`.glb` |
| **DAT** (Data Operator) | Text, Tabellen, Python-Skripte | die Skizze selbst (`.py`), CSV/JSON über `load_csv()` |
| **COMP** | Container, 3D-Objekte, Bedienoberflächen | Studio mit Reglern |
| Timeline / `absTime.frame` | Zeit | `frame_count`, `t`, `time` |

## 2. Der Baustein „plotart“ (empfohlen)

Ein Skript baut in TouchDesigner einen fertigen Baustein, der sich mit plotart verbindet. In TouchDesigner muss dafür **nichts installiert** werden: plotart rendert, und das Ergebnis kommt über eine Verbindung auf demselben Computer an.

> **Ehrlicher Hinweis:** Das Skript ist nach der Dokumentation von Derivative geschrieben und an einer Nachbildung getestet, **noch nicht in TouchDesigner selbst**. Klappt ein Schritt nicht, macht es mit dem nächsten weiter und nennt ihn im Textport in einer Zeile, die mit „Nicht geklappt“ beginnt. Mit dieser Zeile lässt sich der Fehler beheben.

### Einrichten

1. plotart starten und im Studio eine Skizze öffnen, zum Beispiel **170**.
2. Rechts **Verbinden › TouchDesigner › Skript für TouchDesigner anlegen**, dann **Kopieren**.
3. In TouchDesigner im Menü **Dialogs** den **Textport** öffnen (oder F4 drücken).
4. Die Zeile einfügen und Enter drücken. Im Netzwerk erscheint der Baustein **plotart**.

Ohne Studio geht es auch:

```bash
python -m plotart live 170                 # Skizze läuft, Speichern übernimmt Änderungen
python -m plotart touchdesigner --live     # Skript und Zeile für den Textport
```

### Ausgänge und Eingänge

| Anschluss | Art | Inhalt |
|---|---|---|
| Ausgang 1 „bild“ | TOP | das Bild der laufenden Skizze |
| Ausgang 2 „werte“ | CHOP | alles aus `osc_send()`, dazu `connected`, `seed`, `frame`, `bpm`, `beat` |
| Ausgang 3 „linien“ | SOP | alle Linien als Geometrie (Schalter **Linien**) |
| Ausgang 4 „koerper“ | SOP | alle 3D-Körper mit Farben und Normalen (Schalter **Körper**) |
| Eingang „picture“ | TOP | ein Bild für `live_image("touchdesigner")` (Schalter **Bild an plotart senden**) |
| Eingang „values“ | CHOP | jeder Kanal kommt in der Skizze an: `maus_x` als `osc("/td/maus_x")` |

### Einstellungen des Bausteins

- **Skizze:** alle Regler der offenen Skizze, dazu Abspielen, Seed und Zufall. Jeder Regler lässt sich wie üblich mit einem CHOP verbinden. Bewegst du ihn im Studio, bewegt er sich hier mit.
- **Empfang:** Bildbreite, Format, Tempo, Linien und Körper ein oder aus, Größe der Geometrie.
- **Senden:** eigenes Bild an plotart schicken.
- **Verbindung:** Adresse, Port und Zugangs-Token, falls plotart auf einem anderen Computer läuft.

**Neue Version von plotart?** Dieselbe Zeile noch einmal ausführen. Das erneuert nur das Programm im Baustein, Kabel und Einstellungen bleiben.

**Grenzen:** Die kostenlose Version von TouchDesigner zeigt Bilder bis [1280 × 1280 Pixel](https://derivative.ca/UserGuide/TouchDesigner_Non-Commercial). plotart rechnet auf dem Prozessor: einfache Skizzen laufen flüssig, aufwendige mit wenigen Bildern pro Sekunde. Linien und Körper baut Python Punkt für Punkt auf, deshalb begrenzt **Höchstens Punkte** ihre Zahl.

## 3. Andere Wege

### A) Nur Werte, per OSC

Das Studio spricht **OSC** (Open Sound Control) über UDP, genau wie TD.

```bash
python -m plotart studio --osc-in 9000 --osc-out 127.0.0.1:9001
```

**TouchDesigner → plotart**
- **OSC Out CHOP** anlegen: Network Address `127.0.0.1`, Port `9000`.
- Kanal `td/level` wird zur Adresse `/td/level` und ist in der Skizze mit `osc("/td/level", 0)` lesbar.
- Sonderadressen steuern das Studio selbst:
  - `/param/<Reglername>` setzt einen Regler,
  - `/seed`, `/random`, `/play`, `/pause` und `/live 1` steuern Seed, Wiedergabe und Interaktiv-Modus.

**plotart → TouchDesigner**
- In der Skizze `osc_send("/plotart/x", wert)` aufrufen.
- In TD einen **OSC In CHOP** auf Port `9001` anlegen; für vollständige Nachrichten (auch Text) einen **OSC In DAT**.
- Gesendet wird im Interaktiv-Modus, einmal pro Bild.

Beispiel: `31_osc_touchdesigner.py` (im Studio unter „Beispiele“).

### B) plotart als Textur in TouchDesigner (Script TOP)

TD bringt sein eigenes Python 3.11 samt numpy mit. Ein **Script TOP** kann in seinem `onCook()`-Callback ein numpy-Array als Bild ausgeben (`copyNumpyArray`, Form *Höhe × Breite × Kanäle*, uint8/uint16/float32). `plotart.touchdesigner.TDRenderer` liefert genau so ein Array – Bild für Bild, mit Animation, `osc()`-Werten aus einem CHOP und Maus.

1. **Pillow für Python 3.11 installieren** (plotart braucht es zum Rastern). Zum Beispiel in einen eigenen Ordner:
   ```bash
   py -3.11 -m pip install --target C:\td-python Pillow        # Windows
   python3.11 -m pip install --target ~/td-python Pillow       # macOS
   ```
   Diesen Ordner in TD unter **Edit › Preferences › Python 64-bit Module Path** eintragen.
2. **Callbacks-Datei erzeugen** – der Pfad zu plotart wird automatisch eingetragen:
   ```bash
   python -m plotart touchdesigner        # → output/plotart_script_top.py
   ```
3. **In TD einrichten:**
   - Einen **Script TOP** anlegen.
   - Dessen Callbacks-DAT (Text DAT) mit der Datei verknüpfen (Parameter *File*).
   - Auf der Parameter-Seite **plotart** die Skizze wählen.
4. **Arbeiten:** Speichern im Studio lädt die Skizze in TD neu.
   - Werte-CHOP (z. B. OSC In, Audio-Analyse, LFO) → `osc("/kanalname")`.
   - Maus-CHOP mit `u`, `v`, `select` (z. B. Panel CHOP) → `mouse_x`, `mouse_y`.

> **Ehrlicher Hinweis:** Die Callbacks-Vorlage ist gegen einen nachgebauten Script TOP getestet, **nicht in TouchDesigner selbst**.
> - Steht das Bild auf dem Kopf, den Schalter „Vertikal spiegeln“ umlegen.
> - Ruckelt es: Skalierung verkleinern. Das Rastern läuft auf der CPU – für 4K in Echtzeit ist plotart nicht gebaut.

### C) Dateiaustausch (am robustesten)

| Von plotart | Nach TD |
|---|---|
| PNG-Sequenz (ZIP) oder MP4 aus „Animation exportieren“ | **Movie File In TOP** |
| 3D-Formen als `.obj` (Studio: ⇧ + Knopf „3D“, CLI `--3d obj`) | **File In SOP** |
| 3D-Formen als `.glb` (Studio: Knopf „3D“) | Import in neueren TD-Builds; sicher in Blender, three.js |
| Plotter-SVG | als Vorlage (TD arbeitet nicht vektorbasiert) |
| CSV/JSON aus `daten/` | **Table DAT** / **File In DAT** |

Umgekehrt landen TD-Aufnahmen (Movie File Out TOP → PNG) in `skizzen/daten/` und sind dort mit `load_image()` nutzbar.

## 4. TouchDesigner lernen, von null

### Installieren

1. [TouchDesigner herunterladen](https://derivative.ca/download) und installieren.
2. Beim ersten Start mit einem kostenlosen Konto anmelden und den Schlüssel für diesen Computer anlegen.

Die Version **Non-Commercial** ist [gratis für private, nicht bezahlte Arbeit](https://derivative.ca/UserGuide/TouchDesigner_Non-Commercial). Sobald du mit einer Arbeit Geld verdienst, brauchst du eine bezahlte Lizenz.

### Die wichtigsten Tasten ([Liste](https://docs.derivative.ca/Application_Shortcuts))

| Taste | Wirkung |
|---|---|
| **Tab** | neuen Baustein einfügen |
| **I** / **U** | in einen Container hinein / wieder hinaus |
| **Leertaste** | Zeit anhalten und weiterlaufen lassen |
| **F1** / **Esc** | Vollbild für den Auftritt / zurück |
| **F4** | Textport (Meldungen und Python) |

### Fünf erste Schritte

1. **Ein Bild.** Tab, bei TOP „Noise“ wählen. Rechts oben die Einstellungen verändern.
2. **Eine Kette.** Vom Ausgang des Noise TOP ein Kabel ziehen, „Level“ wählen, Helligkeit verändern.
3. **Bewegung.** Bei CHOP einen „LFO“ einfügen und ihn auf die Drehung eines „Transform“ TOP ziehen (CHOP-Referenz).
4. **plotart dazu.** Den Baustein von oben einrichten. Ausgang 1 in ein „Composite“ TOP stecken, das Noise-Bild als zweiten Eingang.
5. **Zurück.** Den LFO mit dem Eingang „values“ verbinden und in Beispiel 170 zusehen, wie sich die Blüte verformt.

### Weiter

- **Offizieller Kurs, gratis:** [TouchDesigner Curriculum](http://learn.derivative.ca), laut Derivative der richtige Ort zum Anfangen
- **Überblick:** [First Things to Know about TouchDesigner](https://docs.derivative.ca/First_Things_to_Know_about_TouchDesigner) · [Learning TouchDesigner](https://docs.derivative.ca/Learning_TouchDesigner)
- **Zu jedem Baustein ein Beispiel:** [OP Snippets](https://docs.derivative.ca/OP_Snippets) im Menü Help

**Faustregel:**
- Was **Echtzeit, GPU, Projektion, Sensoren** braucht → TouchDesigner.
- Was **reproduzierbar, druck-/plotterfertig, seed-basiert, versioniert** sein soll → plotart.

## Quellen

- WebSocket DAT: https://docs.derivative.ca/WebSocket_DAT · Klasse: https://docs.derivative.ca/WebsocketDAT_Class
- Script TOP: https://derivative.ca/UserGuide/Script_TOP
- ScriptTOP Class (`copyNumpyArray`, nur in `onCook`, Form h × w × c, uint8/uint16/float32): https://derivative.ca/UserGuide/ScriptTOP_Class
- NumPy in TouchDesigner: https://derivative.ca/UserGuide/NumPy
- OSC In CHOP: https://derivative.ca/UserGuide/OSC_In_CHOP · OSC Out CHOP: https://derivative.ca/UserGuide/OSC_Out_CHOP
- TouchDesigner Curriculum: https://derivative.ca/community-post/introducing-touchdesigner-curriculum/67560
- OSC-1.0-Spezifikation: https://opensoundcontrol.stanford.edu/spec-1_0.html
