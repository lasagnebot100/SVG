# Sensoren mit Arduino, ESP32 oder Raspberry Pi Pico

Ein Board schickt Messwerte über das USB-Kabel, das Studio gibt sie als `sensor("name")` an die Skizze weiter.
Getestet ist das bisher nur mit den eingebauten Testwerten, noch nicht mit einem echten Board.

## Was du brauchst

- ein Board mit USB-Anschluss, z. B. Arduino Uno
- einen Drehregler (Potentiometer, 10 kΩ), einen Lichtsensor (LDR) mit Widerstand 10 kΩ, einen Taster
- **Chrome oder Edge** am Computer (Safari und Firefox können keine Boards verbinden)

## Schaltung (Arduino Uno)

| Bauteil | Anschluss |
|---|---|
| Drehregler | außen an 5V und GND, Mitte an **A1** |
| Lichtsensor | zwischen 5V und **A0**, Widerstand zwischen A0 und GND |
| Taster | zwischen **Pin 2** und GND |

Bei Boards mit 3,3 V (ESP32, Pico) statt 5V den Anschluss **3V3** nehmen, sonst kann das Board Schaden nehmen. Pins und
Höchstwert unterscheiden sich dort: Der ESP32 misst bis 4095 statt 1023.

## Programm für das Board

In die Arduino IDE kopieren und hochladen:

```cpp
void setup() {
  Serial.begin(115200);
  pinMode(2, INPUT_PULLUP);
}

void loop() {
  Serial.print("licht:");
  Serial.print(analogRead(A0));                 // 0 bis 1023
  Serial.print(", drehung:");
  Serial.print(analogRead(A1) / 1023.0, 3);     // 0 bis 1
  Serial.print(", taste:");
  Serial.println(digitalRead(2) == LOW ? 1 : 0);
  delay(30);                                    // rund 30 Zeilen je Sekunde
}
```

## Im Studio verbinden

1. In der Arduino IDE den **seriellen Monitor schließen**. Nur ein Programm kann das Board gleichzeitig verwenden.
2. Beispiel **165** öffnen.
3. Rechts **„Eingänge“** öffnen, die Geschwindigkeit **115200** wählen, **„Board verbinden“** anklicken.
4. Unter dem Bild **„Interaktiv“** einschalten.

## In der Skizze

```python
licht = sensor("licht", default=0.5, low=0, high=1023)   # auf 0–1 umgerechnet, ohne Board 0.5
roh = sensor("licht")                                    # so, wie das Board es schickt
erster = sensor(0)                                       # der erste Wert der Zeile
```

Messwerte zittern. Weicher wird es, wenn du jedes Bild nur ein Stück mitgehst: `wert = lerp(wert, licht, 0.15)`.

## Andere Formate

Jede Zeile ist ein Satz Messwerte. Diese Schreibweisen gehen auch:

- `512, 0.4, 1` (dann mit `sensor(0)`, `sensor(1)` …)
- `licht=512 drehung=0.4`
- `{"licht": 512, "drehung": 0.4}`

## Quellen

- [Web Serial API, MDN](https://developer.mozilla.org/en-US/docs/Web/API/Web_Serial_API)
- [Arduino: analogRead()](https://docs.arduino.cc/language-reference/en/functions/analog-io/analogRead/)
