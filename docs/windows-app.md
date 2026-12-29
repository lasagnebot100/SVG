# plotart als Windows-App

Für Windows 10 (ab Version 1809) und Windows 11, 64 Bit.

## Installieren

1. `plotart-setup.exe` von der [neuesten Version](https://github.com/lasagnebot100/SVG/releases/latest) laden.
2. Die Datei doppelklicken.
3. **Windows warnt wahrscheinlich** („Der Computer wurde durch Windows geschützt“), weil das Programm keine gekaufte Signatur hat. Auf **Weitere Informationen** und dann auf **Trotzdem ausführen** klicken. Die Warnung heißt nur, dass Windows den Herausgeber nicht kennt. Lade die Datei deshalb nur von der Seite oben.
4. „Weiter“ und „Installieren“ klicken. Administratorrechte sind nicht nötig.

**Kommt kein „Trotzdem ausführen“?** Dann ist unter Windows 11 vermutlich die [intelligente App-Steuerung](https://support.microsoft.com/de-DE/Windows/Security/threat-malware-protection/smart-app-control-frequently-asked-questions) aktiv, die Programme ohne Signatur sperrt. Schalte sie nicht nur für plotart ab, ohne die Folgen gelesen zu haben: Sie schützt den ganzen Computer.

## Wo was liegt

| Was | Wo |
|---|---|
| Skizzen | `Dokumente\plotart\skizzen`, änderbar in den Einstellungen unter „Updates und Ordner“ |
| Exporte | `Dokumente\plotart\output` |
| Programm | `%LOCALAPPDATA%\Programs\plotart` |
| Einstellungen, Protokoll, nachgeladene Pakete | `%LOCALAPPDATA%\plotart` |

Update und Deinstallation löschen nie Skizzen oder Exporte.

**Schon mit der alten Version gearbeitet?** In den Einstellungen unter „Updates und Ordner“ bei „Skizzen“ auf „Anderer Ordner …“ klicken und den bisherigen Ordner `SVG` angeben. plotart nimmt darin von selbst `skizzen`.

## Aktualisieren

Das Programm fragt beim Start und dann alle sechs Stunden bei GitHub nach der neuesten Version; dabei wird nichts über dich oder deine Skizzen gesendet. Gibt es eine, erscheint unten rechts ein gelber Knopf. Von Hand: auf die Versionsnummer klicken, dann „Nach Updates suchen“.

## Was die App nicht mitbringt

- **Eigene Programme** für Processing, R, Blender, OpenSCAD, openFrameworks und Java (Kotlin). Der Abschnitt „Einrichtung“ zeigt, was fehlt, und installiert es auf Wunsch.
- **NDI und Ableton Link** dürfen wegen ihrer Lizenzen nicht dabei sein. Nachladen: Einstellungen, „Python-Pakete“, `ndi-python` bzw. `LinkPython-extern`.

## Testliste

Automatisch geprüft sind Installation, Start, Bild, Video-Export, zweites Fenster, Projektdatei, Paket, Update und Deinstallation. Folgendes braucht einen echten Computer:

| Nr. | Was | So geht’s | Gut, wenn |
|---|---|---|---|
| 1 | GPU-Partikel | Beispiel 120 öffnen, abspielen | Die Konsole nennt deine Grafikkarte, es läuft flüssig |
| 2 | Shader | Beispiel 33 öffnen | Farbiges Plasma statt Fehlermeldung |
| 3 | Kotlin | Oben „Python“ auf „Kotlin“ stellen, Beispiel ausführen. Braucht Java ab Version 21, der erste Start lädt rund 75 MB | Ein Bild erscheint |
| 4 | Webcam | Beispiele, „Webcam“; Zugriff erlauben | Das Kamerabild steuert die Skizze |
| 5 | TouchDesigner | Zahnrad, „Verbindungen“, TouchDesigner, die angezeigte Zeile dort einfügen | Bild und Regler erscheinen. Sonst: Zeilen mit „Nicht geklappt“ aus dem Textport kopieren |
| 6 | Andere Programme | Zahnrad, „Verbindungen“; nur die, die du hast: Illustrator, Affinity, Figma, Ableton, Max, Unity, Unreal | Siehe [programme.md](programme.md) |
| 7 | Arduino, ESP32, LED-Streifen | „Eingänge“, „Board verbinden“ | Messwerte bewegen das Bild |
| 8 | Plotter oder Laser | Erst simulieren, dann Export, Plotter | Der Rahmen stimmt, bevor der Stift aufsetzt |

Geht etwas nicht: Bildschirmfoto machen und die Datei `%LOCALAPPDATA%\plotart\plotart.log` dazulegen (in die Adresszeile des Explorers kopieren).
