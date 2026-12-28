# Plotter selbst bauen und in plotart eintragen

**Kurz:** Nimm eine Steuerung mit **GRBL 1.1**, einen Aufbau mit zwei Achsen und einen Stifthub. Den Rest stellst du in plotart mit einer kleinen Gerätedatei ein.

> **Stand der Prüfung:** Die Ansteuerung wurde bisher nur an simulierten Steuerungen getestet, noch nie an einem echten Gerät. Mach den ersten Lauf daher ohne Stift und mit der Hand am Netzschalter.

## Was die Steuerung können muss

| Teil | Empfehlung |
|---|---|
| **Firmware** | GRBL 1.1 ([Quelle](https://github.com/gnea/grbl)). plotart fragt beim Verbinden mit `$I` nach und lehnt andere Versionen ab, auch FluidNC. |
| **Platine** | Arduino Uno oder Nano mit ATmega328p und Schrittmotor-Treibern (z. B. ein „CNC Shield“) |
| **Achsen** | zwei Schrittmotoren, Bewegung frei zwischen 0 und der vollen Arbeitsfläche |
| **Stifthub** | Schrittmotor an der **Z-Achse** oder ein kleiner **Servo** |
| **Anschluss** | USB, wird am PC zu einem Anschluss wie `COM3` |
| **Notaus** | ein Schalter, der die Motoren vom Strom trennt, gut erreichbar |

**Achtung beim Servo:** Unverändertes GRBL liefert am Spindel-Ausgang ein Signal mit rund 1 kHz ([Quelle](https://github.com/gnea/grbl/blob/master/grbl/cpu_map.h)), damit kann ein Servo nichts anfangen. Du brauchst eine angepasste Fassung, etwa [grbl-servo](https://github.com/vankesteren/grbl-servo) (Grundlage GRBL 1.1h, von uns nicht ausprobiert). Mit der Z-Achse genügt das normale GRBL.

## GRBL einstellen

Die Werte gibst du einmal in einem seriellen Monitor ein. Alle Einstellungen: [GRBL-Dokumentation](https://github.com/gnea/grbl/blob/master/doc/markdown/settings.md).

| Einstellung | Bedeutung |
|---|---|
| `$100`, `$101`, `$102` | Schritte pro Millimeter für X, Y, Z |
| `$110`, `$111` | Höchsttempo in mm **pro Minute** (60 mm/s = 3600) |
| `$120`, `$121` | Beschleunigung in mm/s² |
| `$3` | Drehrichtung umkehren, falls eine Achse verkehrt läuft |
| `$32` | `0` beim Stift, `1` beim Laser (ohne `$32=1` startet plotart keinen Laser) |

**Schritte pro Millimeter** bei Zahnriemen: Schritte je Umdrehung × Mikroschritte ÷ (Zähne × Riementeilung).
Beispiel: 200 × 16 ÷ (20 × 2 mm) = **80**.

## In plotart eintragen

Befehle einzeln eingeben.

1. **Anschluss finden:**
   ```powershell
   pip install pyserial
   ```
   ```powershell
   plotart plot --anschluesse
   ```
2. **Gerätedatei anlegen**, hier für einen Servo und 420 × 300 mm Arbeitsfläche:
   ```powershell
   plotart plot --geraet grbl-servo --breite 420 --hoehe 300 --tempo 30 --stift-oben 0 --stift-unten 500 --geraet-speichern mein-plotter.json
   ```
   Für die Z-Achse nimmst du `grbl-stift`; „oben“ und „unten“ sind dann Millimeter, z. B. 5 und 0.
3. **Probelauf ohne Gerät:**
   ```powershell
   plotart plot 180 --geraet mein-plotter.json --anschluss simulation
   ```
4. **Rahmen abfahren**, der Stift bleibt oben:
   ```powershell
   plotart plot 180 --geraet mein-plotter.json --anschluss COM3 --rahmen
   ```
5. **Testblatt zeichnen:**
   ```powershell
   plotart plot 180 --geraet mein-plotter.json --anschluss COM3
   ```

Vor jedem Start schiebst du den Kopf von Hand an den **Nullpunkt vorne links**. plotart nimmt an, dass er dort steht.

## Das Testblatt auswerten

| Beobachtung | Abhilfe |
|---|---|
| Das Quadrat hat nicht 50 mm | `$100` bzw. `$101` × 50 ÷ gemessene Länge |
| Das Bild ist gespiegelt | `$3` ändern oder einen Motorstecker umdrehen (nur stromlos) |
| Kreis oder Quadrat schließen sich nicht | Riemen spannen, Tempo oder Beschleunigung senken |
| Striche beginnen zu spät | `pen_time` in der Gerätedatei erhöhen (Sekunden je Hub, z. B. `0.5`) |
| Der Stift hebt nicht ganz ab | `pen_up` und `pen_down` anpassen |

## Alle Felder der Gerätedatei

```json
{
  "basis": "grbl-servo",
  "title": "Mein Plotter",
  "width": 420,
  "height": 300,
  "draw_speed": 30,
  "travel_speed": 60,
  "accel": 300,
  "pen_up": 0,
  "pen_down": 500,
  "pen_time": 0.3
}
```

Tempo in mm/s, Beschleunigung in mm/s², Maße in mm. Nur `basis` ist Pflicht.

## Beim Laser zusätzlich

- **Schutzbrille** für die Wellenlänge des Lasers, geschlossenes Gehäuse, Absaugung, Löschmittel.
- **Nie unbeaufsichtigt** laufen lassen.
- **Kein PVC oder Vinyl:** Dabei entsteht giftiges, ätzendes Gas.
- plotart verwendet `M4`: Die Leistung folgt dem Tempo, und im Stillstand ist der Strahl aus ([GRBL-Dokumentation](https://github.com/gnea/grbl/blob/master/doc/markdown/laser_mode.md)). Der Stopp in der Software ersetzt keinen Not-Aus-Schalter.
