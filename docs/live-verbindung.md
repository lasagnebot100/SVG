# Live-Verbindung: das Protokoll

Für alle, die ein eigenes Programm mit plotart verbinden wollen. Für cables und TouchDesigner ist alles fertig: [cables.md](cables.md), [touchdesigner.md](touchdesigner.md).

- **Adresse:** `ws://127.0.0.1:8765` (WebSocket nach [RFC 6455](https://www.rfc-editor.org/rfc/rfc6455)), jeder Pfad geht
- **Text** ist JSON mit dem Feld `type`, **binäre Nachrichten** sind Bilder
- **Größe:** eine Nachricht an plotart darf höchstens 16 MB haben

## Anmelden

Die erste Nachricht muss `hello` sein. Später darf sie wiederholt werden, um etwas anderes zu bestellen.

```json
{"type": "hello", "name": "meinprogramm", "want": ["image", "lines", "mesh", "osc"],
 "format": "png", "width": 1024, "fps": 30, "token": ""}
```

- `want`: was plotart schicken soll. Fehlt es, kommt nur der Zustand.
- `format`: `png`, `jpeg` oder `webp`
- `token`: nur nötig, wenn plotart mit `--host 0.0.0.0` läuft. Es steht dann beim Start im Terminal und in den Einstellungen unter „Verbindungen“.

## An plotart

| Nachricht | Wirkung |
|---|---|
| `{"type": "param", "name": "Ringe", "value": 12}` | einen Regler setzen (Werte bleiben im erlaubten Bereich) |
| `{"type": "params", "values": {"Ringe": 12, "Palette": "eis"}}` | mehrere Regler |
| `{"type": "values", "values": {"/ich/pegel": 0.5}}` | Werte für `osc("/ich/pegel")` |
| `{"type": "seed", "value": 7}` · `{"type": "random"}` | Seed setzen oder würfeln |
| `{"type": "play"}` · `{"type": "pause"}` | abspielen, anhalten |
| `{"type": "get", "what": "svg", "id": 1}` | die offene Skizze als Datei: `svg` (Ebenen, benannte Formen), `png` (mit `width`) oder `glb` (3D-Körper); Antwort `file` |
| `{"type": "svg", "title": "Logo", "data": "<svg …>"}` | eine Zeichnung schicken; Antwort `taken` |
| binär: PNG, JPEG oder WebP | Bild für `live_image("meinprogramm")` |

## Von plotart

| Nachricht | Inhalt |
|---|---|
| `hello` | `program`, `version` |
| `sketch` | `title`, `seed`, `playing`, `width`, `height`, `unit`, `animated`, `fps` und `params` mit `name`, `label`, `kind`, `min`, `max`, `step`, `choices`, `value` |
| `param` | ein Regler wurde anderswo bewegt: `name`, `value` |
| `frame` | `index`, `bpm`, `beat`; danach folgt das Bild als binäre Nachricht |
| `lines` | `points` (x, y, z hintereinander), `counts` (Punkte je Linie), `colors` (r, g, b, a je Linie), `widths`, `background`, `cut` |
| `mesh` | Dreiecke: `vertices`, `normals` (3 Zahlen je Ecke), `colors` (4 je Ecke), `cut` |
| `osc` | `address`, `values` aus `osc_send()` |
| `file` | `id`, `what`, `title`, `seed`, `data` (bei `png` und `glb` Base64) oder `error` |
| `taken` | `file` (neue Datei) oder `summary` (Änderungen an der eigenen Zeichnung) oder `error` |
| `error` | Fehler in der Skizze; ein leerer Text heißt: behoben |

**Koordinaten:** Mitte der Leinwand ist 0, x nach rechts, y nach oben, z zum Betrachter. Die längere Seite reicht von −1 bis 1. `cut` ist wahr, wenn etwas fehlt (mehr als 200.000 Punkte oder 60.000 Dreiecke).

**Langsame Programme** bekommen weniger Bilder statt alter: Wartet noch eines, ersetzt das neue es.

## Wer sich verbinden darf

- Programme auf demselben Computer und Seiten, die dort als Datei geöffnet sind
- Fremde Web-Seiten werden abgewiesen, `cables.gl` nur nach ausdrücklicher Erlaubnis
- Seiten ohne eigene Herkunft (`Origin: null`, etwa Figma-Plugins) nur, wenn `hello` im Feld `key` den Schlüssel aus `.plotart/verbindung.key` im Skizzen-Ordner enthält
- Mit `--host 0.0.0.0` alle im Netz, die das Token kennen

Code ausführen kann über diese Verbindung niemand.

**Ohne WebSocket:** `GET /live/file?what=svg|png|glb&width=1600` liefert die offene Skizze als Datei, der Titel steht in `X-Plotart-Title`. Es gelten dieselben Regeln, das Token kommt als `&token=…`.

## Kleinstes Beispiel (Node ab Version 22)

```js
const ws = new WebSocket("ws://127.0.0.1:8765");
ws.onopen = () => ws.send(JSON.stringify({ type: "hello", name: "probe", want: ["osc"] }));
ws.onmessage = (e) => console.log(e.data);
```

Aufbau im Code: `plotart/live/websocket.py` (Protokoll), `hub.py` (Vermittlung), `stream.py` (Bild, Linien, Körper), `kit.py` (Ordner für die Programme).
