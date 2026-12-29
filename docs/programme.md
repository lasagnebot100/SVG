# plotart mit anderen Programmen verbinden

Eingerichtet wird jedes Programm einmal: im Studio das **Zahnrad** öffnen, dann **Verbindungen**. Dort legt plotart die nötigen Dateien an und zeigt die Schritte. Der Bereich **Verbinden** rechts neben dem Bild führt auch dorthin. Ohne Studio geht es mit `python -m plotart verbinden <programm>`.

| Programm | Was geht | Geprüft |
|---|---|---|
| [Inkscape](#inkscape-illustrator-affinity) | Zeichnung bearbeiten, Änderungen zurück in die Skizze | mit Inkscape 1.2 |
| [Illustrator, Affinity](#inkscape-illustrator-affinity) | dasselbe | nur nachgestellt |
| [Figma](#figma) | Vektoren einsetzen, Regler, Änderungen zurück | Verbindung im Browser, nicht in Figma |
| [Ableton Live](#ableton-live) | Pegel, Tempo, Makros, Clips | nur nachgestellt |
| [Max/MSP](#maxmsp) | Regler, Pegel, Noten | nur der Aufbau des Patches |
| [Godot](#godot) | Bild, 3D-Körper, Regler live | mit Godot 4.5 |
| [Unity](#unity) | Bild, 3D-Körper, Regler live | Code übersetzt und verbunden, nicht in Unity |
| [Unreal Engine](#unreal-engine) | Bild und 3D-Körper als Assets | nur nachgestellt |
| [VS Code](#vs-code) | Skizzen schreiben, Vorschau und Regler daneben | mit code-server 4.151 (VS Code im Browser) |
| [Arduino, ESP32](#arduino-esp32-und-led-streifen) | LED-Streifen, Sensoren | Code für den Uno übersetzt, nicht mit einem Board |

„Nachgestellt“ heißt: Der Code läuft in Tests gegen Attrappen. Ob das echte Programm genauso reagiert, zeigt erst der Versuch damit.

## Inkscape, Illustrator, Affinity

1. Skizze öffnen, etwa Beispiel **220**, dann „In Inkscape öffnen“.
2. Formen verschieben, drehen, umfärben, löschen, dazuzeichnen. Mit Strg+S speichern, Dateiname und Ort beibehalten.
3. plotart merkt es und schreibt `apply_edits("…_aenderungen.json")` ans Ende der Skizze.

- **Die Skizze bleibt das Original.** Gemerkt wird „Form 12 um 30 nach rechts“ und nicht das fertige Bild. Deshalb funktionieren Regler danach weiter.
- **Wenn ein Regler die Anzahl der Formen ändert,** kann eine Änderung an der falschen Form landen, denn gezählt wird der Reihe nach.
- **Nicht übernommen** werden neue Texte, Bilder und Verläufe. Text vorher in Pfade umwandeln.
- **Nur stehende Bilder:** Bewegte Skizzen lassen sich öffnen, aber nicht zurückholen.
- **Illustrator** kennt in SVG-Dateien keine Ebenen. Die Ebenen erscheinen dort als benannte Gruppen in „Ebene 1“ ([Adobe Community](https://community.adobe.com/questions-652/how-to-create-g-elements-in-svg-that-are-recognized-as-layers-in-illustrator-817756)). Beim Speichern als SVG unter „Objekt-IDs“ die Ebenennamen wählen, sonst muss plotart die Formen an ihrer Lage erkennen.
- **Affinity** speichert nicht direkt als SVG: Datei > Exportieren > SVG und die Datei im Ordner `daten` ersetzen.

## Figma

- **Schnell:** „Zeichnung als Vektoren kopieren“, in Figma Strg+V.
- **Mit Plugin:** Es bleibt auf deinem Computer und wird nirgends veröffentlicht. Eigene Plugins lädt nur die Desktop-App von Figma.

Im Plugin bewegst du die Regler der Skizze, der Rahmen in Figma zeichnet sich neu. „Änderungen an plotart schicken“ holt zurück, was du am Rahmen geändert hast. Ist etwas anderes ausgewählt, landet es als SVG im Ordner `daten`.

Das Plugin enthält einen Schlüssel für deinen Skizzen-Ordner. Gib den Ordner `plotart-figma` deshalb nicht weiter. Technik: [Manifest](https://developers.figma.com/docs/plugins/manifest), [Netzwerk](https://developers.figma.com/docs/plugins/making-network-requests).

## Ableton Live

Ein eigenes „Remote Script“, ohne Max for Live. Es braucht Live 11 oder neuer. Wohin der Ordner gehört, steht bei [Ableton](https://help.ableton.com/hc/en-us/articles/209072009).

| In der Skizze | Bedeutung |
|---|---|
| `osc("/ableton/pegel", 0)` | Pegel der Summe, 0 bis 1 |
| `osc("/ableton/spur/1/pegel", 0)` | Pegel einer Spur, bis Spur 16 |
| `osc("/ableton/tempo", 120)`, `/ableton/schlag`, `/ableton/zeit`, `/ableton/laeuft` | Takt |
| `osc("/ableton/makro/1", 0)` | die ersten acht Regler des ausgewählten Geräts |
| `osc_send("/ableton/clip", 2, 1)` | Clip starten: Spur 2, Platz 1 |
| `osc_send("/ableton/szene", 3)`, `/ableton/start`, `/ableton/stop`, `/ableton/tempo` | Szene und Transport |
| `osc_send("/ableton/spur/2/lautstaerke", 0.5)`, `/ableton/spur/2/stumm`, `/ableton/makro/1` | Mischpult und Gerät |

**Regler ohne Code:** Ein Makro in Live in „plotart Ringe“ umbenennen, schon bewegt es den Regler „Ringe“. Live gibt die Werte etwa zehnmal je Sekunde weiter. Beispiel **221** zeigt das Zusammenspiel.

`osc_send` schickt bei jedem Bild. Einen Clip deshalb nur in dem Moment starten, in dem etwas passiert, wie im Beispiel.

## Max/MSP

`plotart.maxpat` öffnen. Vier Drehregler bewegen die ersten vier Regler der Skizze, das Mikrofon schickt `/max/pegel`, und `osc_send("/max/note", 60)` spielt eine MIDI-Note. Alles ist normales OSC und geht genauso in Pure Data:

- **`/regler/<Name oder Nummer>`** mit 0 bis 1 bewegt einen Regler zwischen seinen Grenzen
- **`/param/<Name>`** setzt den Wert direkt

## Godot

Der Ordner ist ein fertiges Projekt für Godot 4: importieren, F5 drücken. Für ein eigenes Spiel genügt `plotart.gd`:

```gdscript
$Plotart.texture                        # laufendes Bild
$Plotart.mesh                           # 3D-Körper mit Farben
$Plotart.set_slider("Stufen", 7)
$Plotart.send_value("/spieler/x", x)    # in der Skizze: osc("/spieler/x")
```

## Unity

Ordner `plotart` auf „Assets“ ziehen, die Komponente „Plotart Live“ auf ein Quad legen, Play drücken. „Bodies“ holt die 3D-Körper; ihre Farben zeigt der Shader `plotart/Farben` (Built-in- und Universal-Pipeline). Knöpfe im Inspector behalten Bild und Körper als Assets, damit das fertige Spiel ohne plotart läuft.

## Unreal Engine

Braucht das „Python Editor Script Plugin“. Danach stehen im Menü Tools zwei Einträge: Bild holen, 3D-Körper holen. Erneut holen ersetzt das Asset. Der Import läuft über [AssetImportTask](https://docs.unrealengine.com/PythonAPI/class/AssetImportTask.html). Die Leinwand wird 2 Meter groß.

## VS Code

`plotart.vsix` installieren, eine Skizze öffnen, Strg+Alt+P. Die Skizze läuft beim Tippen mit, Fehler sind im Text unterstrichen, alle Funktionen von plotart werden vorgeschlagen und beim Zeigen erklärt. Über „plotart: Beispiel öffnen“ (Strg+Umschalt+P) kommen alle Beispiele. Läuft kein plotart, startet die Erweiterung eines.

## Arduino, ESP32 und LED-Streifen

```python
leds([hsb(i * 6, 90, 100) for i in range(60)], brightness=0.4)   # eine Farbe je LED
licht = sensor("licht", default=0.5)                              # vom Board, 0 bis 1
```

| Ziel | Wofür |
|---|---|
| `usb:COM5` (Mac: `usb:/dev/cu.usbmodem…`) | Board mit `plotart_usb.ino`, LEDs und Sensoren über ein Kabel; braucht `pip install pyserial` |
| `wled:192.168.1.50` | ESP32 mit `plotart_wlan.ino` oder ein Streifen mit [WLED](https://kno.wled.ge/interfaces/udp-realtime/) |

- **Strom:** Eine LED braucht bei vollem Weiß bis zu 60 mA. Ab etwa zehn LEDs ein eigenes 5-V-Netzteil nehmen und dessen GND mit dem Board verbinden. Mit wenig Helligkeit anfangen.
- **USB gehört immer nur einem Programm.** Für LEDs verbindet sich plotart selbst mit dem Board, dann nicht zusätzlich unter „Eingänge“ verbinden. Den seriellen Monitor der Arduino IDE schließen.
- **Sensoren über WLAN** brauchen den OSC-Empfang auf Port 9000. Windows fragt beim ersten Mal, ob die Firewall das erlauben darf.
- **Ohne Studio:** `python -m plotart live 222 --leds usb:COM5`

Nur Sensoren, ohne LEDs? Dann ist [sensoren.md](sensoren.md) der kürzere Weg.

## Sicherheit

Kein verbundenes Programm kann Code ausführen. Es sieht Bild und Regler der offenen Skizze, bewegt Regler und schickt Werte oder Zeichnungen. Der OSC-Empfang hört auf das ganze Netzwerk und kennt kein Passwort, deshalb in fremden WLANs ausschalten.
