// plotart über USB: LED-Streifen zeigen, was leds() in der Skizze schickt, Sensoren schicken Werte zurück.
// Für Arduino Uno, Nano, Leonardo, Mega, ESP32 und Pico. Braucht die Bibliothek „Adafruit NeoPixel“
// (Werkzeuge > Bibliotheken verwalten).
//
// LEDs: WS2812B („NeoPixel“), Dateneingang mit 330 Ohm an LED_PIN, GND von Netzteil und Board verbinden.
//       Ab etwa 10 LEDs ein eigenes 5-V-Netzteil nehmen: Eine LED braucht bei vollem Weiß bis zu 60 mA.
// Sensoren: Drehregler an A1, Lichtsensor an A0, Taster zwischen Pin 2 und GND.
#include <Adafruit_NeoPixel.h>

const int LED_PIN = 6;
const int LED_COUNT = 60;            // so viele LEDs hat dein Streifen (Uno: höchstens etwa 400)
const int TASTER = 2;
#if defined(ESP32)
const float HOECHSTWERT = 4095.0;
#else
const float HOECHSTWERT = 1023.0;
#endif

Adafruit_NeoPixel streifen(LED_COUNT, LED_PIN, NEO_GRB + NEO_KHZ800);

// Adalight: 'A' 'd' 'a', Anzahl der LEDs minus 1 (2 Bytes), Prüfbyte, dann R G B für jede LED
byte schritt = 0, hoch = 0, tief = 0, farbe[3];
long rest = 0;                       // Farbbytes, die noch kommen
long stelle = 0;
unsigned long letzterSensor = 0, letztesByte = 0;

void setup() {
  Serial.begin(115200);
  pinMode(TASTER, INPUT_PULLUP);
  streifen.begin();
  streifen.show();                   // alles aus
}

void nimm(byte b) {
  switch (schritt) {
    case 0: schritt = b == 'A' ? 1 : 0; break;
    case 1: schritt = b == 'd' ? 2 : b == 'A' ? 1 : 0; break;
    case 2: schritt = b == 'a' ? 3 : b == 'A' ? 1 : 0; break;
    case 3: hoch = b; schritt = 4; break;
    case 4: tief = b; schritt = 5; break;
    case 5:
      if (b == (byte)(hoch ^ tief ^ 0x55)) {
        rest = (((long)hoch << 8) + tief + 1) * 3;
        stelle = 0;
        schritt = 6;
      } else {
        schritt = 0;
      }
      break;
    case 6:
      farbe[stelle % 3] = b;
      if (stelle % 3 == 2 && stelle / 3 < LED_COUNT) {
        streifen.setPixelColor(stelle / 3, farbe[0], farbe[1], farbe[2]);
      }
      stelle++;
      if (--rest == 0) {
        streifen.show();
        schritt = 0;
      }
      break;
  }
}

void loop() {
  while (Serial.available()) {
    nimm(Serial.read());
    letztesByte = millis();
  }
  if (schritt && millis() - letztesByte > 200) schritt = 0;    // Kabel war weg: neu anfangen

  // Sensoren etwa 30-mal je Sekunde, aber nicht mitten in einem Bild
  if (schritt == 0 && millis() - letzterSensor >= 33) {
    letzterSensor = millis();
    Serial.print("licht:");
    Serial.print(analogRead(A0) / HOECHSTWERT, 3);
    Serial.print(", drehung:");
    Serial.print(analogRead(A1) / HOECHSTWERT, 3);
    Serial.print(", taste:");
    Serial.println(digitalRead(TASTER) == LOW ? 1 : 0);
  }
}
