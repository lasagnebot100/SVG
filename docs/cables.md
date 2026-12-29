# plotart und cables

[cables](https://cables.gl) ist ein visueller Baukasten für Grafik im Browser (WebGL): Bausteine („Ops“) werden mit Kabeln verbunden, das Ergebnis läuft als Web-Seite oder als Installation. Der Kern ist [quelloffen (MIT)](https://github.com/cables-gl/cables).

- **plotart** zeichnet die Form: Algorithmen, Linien, reproduzierbar mit Seed.
- **cables** macht daraus eine Szene in Echtzeit: Licht, Kamera, Shader, Effekte, Interaktion.

Die Verbindung, die fünf Patches und die Bausteine wurden mit der Desktop-Version cables 0.9.0 unter Linux ausprobiert.

## 1. In fünf Minuten zum ersten Bild

1. [cables für den Computer herunterladen](https://cables.gl/standalone) und installieren.
2. plotart starten und im Studio eine Skizze öffnen, zum Beispiel **170**.
3. Rechts **Verbinden › cables › Ordner für cables anlegen**. plotart nennt den Pfad.
4. In cables **Open patch** wählen und in diesem Ordner **1-bild.cables** öffnen.

Rechts oben in cables läuft jetzt deine Skizze. Ändere im Studio einen Regler, und das Bild ändert sich mit.

Ohne Studio geht es auch:

```bash
python -m plotart live 170        # Skizze läuft, Speichern übernimmt Änderungen
python -m plotart cables          # Ordner anlegen: output/plotart-cables
```

## 2. Die fünf Patches

| Datei | Zeigt | Passende Skizze |
|---|---|---|
| `1-bild.cables` | das Bild als Textur | jede |
| `2-regler.cables` | Regler mit einer Schwingung bewegen, Maus an die Skizze senden | 170 |
| `3-linien.cables` | alle Linien als Geometrie im Raum | 171 |
| `4-koerper.cables` | die 3D-Körper der Skizze | 172 |
| `5-bild-an-plotart.cables` | eine Szene aus cables wird in plotart zu Linien | 173 |

Du kannst die Patches verändern und speichern. Legst du den Ordner noch einmal an, werden nur die Bausteine erneuert, deine veränderten Patches bleiben.

## 3. Die acht Bausteine

Im Ordner liegt neben den Patches `ops/`. Jeder Patch in diesem Ordner findet die Bausteine von selbst (Esc drücken, „Plotart“ tippen).

| Baustein | Aufgabe |
|---|---|
| **PlotartLive** | die Verbindung; gibt das Bild als Textur aus, dazu Seed, Bildnummer, Takt |
| **PlotartSlider** | bewegt einen Regler der Skizze; „0-1“ nutzt den ganzen Bereich |
| **PlotartControl** | Seed setzen oder würfeln, abspielen, anhalten |
| **PlotartSendValue** | schickt einen Wert, die Skizze liest ihn mit `osc("/cables/wert")` |
| **PlotartReceiveValue** | empfängt, was die Skizze mit `osc_send()` schickt (Beispiel 174) |
| **PlotartLines** | alle Linien: „Segments“ für SimpleSpline, „Splines“ für dicke Linien |
| **PlotartMesh** | alle 3D-Körper als eine Geometrie mit Farben |
| **PlotartSendTexture** | schickt eine Textur, die Skizze holt sie mit `live_image("cables")` |

Alle anderen Bausteine hängen am Ausgang **Connection** von PlotartLive.

**Eigene Patches:** Speichere sie im selben Ordner. Für andere Ordner den Unterordner `ops` dorthin kopieren.

## 4. cables lernen, von null

### Tasten ([Liste](https://cables.gl/docs/0_howtouse/keys/keys))

| Taste | Wirkung |
|---|---|
| **Esc** | Baustein einfügen |
| **Strg + F** | Bausteine im Patch suchen |
| **Strg + S** | speichern |
| **Strg + Z** | rückgängig |

### Fünf erste Schritte

1. **Ein Kreis.** Neuer Patch. Esc, „MainLoop“, Enter. Vom gelben Ausgang ein Kabel ins Leere ziehen, „Circle“ wählen.
2. **Farbe und Lage.** Auf den Punkt in der Mitte des Kabels klicken und „Transform“ einfügen, danach „BasicMaterial“.
3. **Bewegung.** „Timer“ und „LFO“ einfügen, Timer in „Time“, das Ergebnis des LFO in „rotZ“ des Transform.
4. **plotart dazu.** `1-bild.cables` öffnen und „Texture“ statt an das FullscreenRectangle an „texture“ eines BasicMaterial über einem Würfel hängen.
5. **Zurück.** `2-regler.cables` öffnen, bei PlotartSlider unter „Slider“ einen Regler wählen und **Send** einschalten. Die Schwingung bewegt nun diesen Regler.

Gelbe Kabel bestimmen die Reihenfolge des Zeichnens, grüne tragen Zahlen, violette Texturen, Listen und Objekte ([Erklärung](https://cables.gl/docs/5_writing_ops/dev_creating_ports/dev_creating_ports)).

### Weiter

- Offizielle Anfänger-Reihe: [Teil 1, ein Kreis](https://cables.gl/docs/1_beginner/beginner1_circle/beginner1_circle) bis Teil 4
- [Rundgang durch die Oberfläche](https://cables.gl/docs/0_howtouse/ui_walkthrough/ui_walkthrough)
- [Patch als Web-Seite einbetten](https://cables.gl/docs/4_export_embed/embedding/embedding)

## 5. cables im Browser (cables.gl)

Auch Patches auf der Website können sich mit plotart auf deinem Computer verbinden. Das ist aufwendiger und wurde **nicht getestet**:

1. Im Studio unter **Verbinden › cables** den Schalter „Auch Patches auf der Website cables.gl zulassen“ einschalten (oder plotart mit `--live-web` starten).
2. Auf cables.gl eigene Ops mit denselben Namen anlegen und den Code aus den `.js`-Dateien in `ops/` hineinkopieren.
3. Der Browser fragt nach dem [Zugriff auf Geräte im lokalen Netz](https://developer.chrome.com/blog/local-network-access). Ohne Erlaubnis kommt keine Verbindung zustande.

## 6. Wenn etwas nicht geht

- **„plotart antwortet nicht“:** Läuft das Studio? Stimmt die Adresse, meist `ws://127.0.0.1:8765`? Danach verbindet sich der Baustein von selbst.
- **Es ruckelt:** Bei PlotartLive „Picture Width“ verkleinern oder „Format“ auf JPEG stellen. Aufwendige Skizzen schafft plotart nur mit wenigen Bildern pro Sekunde. Linien und Körper dreht cables trotzdem flüssig.
- **Studio und cables zeigen verschiedene Momente:** Im Studio **Interaktiv** einschalten (Taste I).
- **„Diese Skizze enthält keine 3D-Körper“:** PlotartMesh braucht Skizzen mit `box()`, `sphere()`, `mesh()` und Ähnlichem.

Wie die Verbindung technisch aussieht: [live-verbindung.md](live-verbindung.md)

## Quellen

- cables Standalone: https://cables.gl/docs/6_2_standalone/0_general/general
- Eigene Ops in der Desktop-Version: https://cables.gl/docs/6_2_standalone/1_coding_ops/coding_ops
- Quellcode und Lizenz: https://github.com/cables-gl/cables
