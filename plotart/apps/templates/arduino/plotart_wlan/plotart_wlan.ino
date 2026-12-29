// plotart über WLAN, für ESP32: LED-Streifen ohne Kabel und Sensoren, die von überall im Raum senden.
// Braucht die Bibliothek „Adafruit NeoPixel“ (Werkzeuge > Bibliotheken verwalten).
//
// LEDs: In plotart unter „Verbinden“ > „LED-Streifen“ die Adresse eintragen, die der serielle Monitor zeigt
//       (wled:192.168.…). Das Board versteht das UDP-Format von WLED, ein echtes WLED geht genauso.
// Sensoren: In plotart unter „Verbinden“ den OSC-Empfang auf Port __OSC_IN__ einschalten, in der Skizze sensor("licht").
#include <WiFi.h>
#include <WiFiUdp.h>
#include <Adafruit_NeoPixel.h>

const char* WLAN_NAME = "HIER DEIN WLAN";
const char* WLAN_PASSWORT = "HIER DEIN PASSWORT";
const char* COMPUTER = "192.168.1.10";     // Adresse des Computers, auf dem plotart läuft
const int OSC_PORT = __OSC_IN__;

const int LED_PIN = 16;
const int LED_COUNT = 60;
const int TASTER = 4;
const int LICHT = 34, DREHREGLER = 35;     // Eingänge 32 bis 39, die anderen stören sich mit dem WLAN

Adafruit_NeoPixel streifen(LED_COUNT, LED_PIN, NEO_GRB + NEO_KHZ800);
WiFiUDP ledUdp, oscUdp;
byte paket[1500];
unsigned long letzterSensor = 0, letztesBild = 0;
bool an = false;
byte pause = 2;                            // Sekunden ohne neue Daten, dann geht der Streifen aus

void setup() {
  Serial.begin(115200);
  pinMode(TASTER, INPUT_PULLUP);
  streifen.begin();
  streifen.show();
  WiFi.mode(WIFI_STA);
  WiFi.begin(WLAN_NAME, WLAN_PASSWORT);
  while (WiFi.status() != WL_CONNECTED) {
    delay(300);
    Serial.print(".");
  }
  Serial.print("\nIn plotart eintragen: wled:");
  Serial.println(WiFi.localIP());
  ledUdp.begin(21324);
}

// OSC: Adresse und ",f", jeweils mit Nullen auf ein Vielfaches von 4 aufgefüllt, dann der Wert
void sendeOsc(const char* adresse, float wert) {
  byte p[64] = {0};
  int n = strlen(adresse);
  memcpy(p, adresse, n);
  n = (n / 4 + 1) * 4;
  memcpy(p + n, ",f", 2);
  n += 4;
  uint32_t bits;
  memcpy(&bits, &wert, 4);
  for (int i = 0; i < 4; i++) p[n++] = bits >> (24 - 8 * i);
  oscUdp.beginPacket(COMPUTER, OSC_PORT);
  oscUdp.write(p, n);
  oscUdp.endPacket();
}

// WLED „DNRGB“: 4, Pause in Sekunden, erste LED (2 Bytes), dann R G B …
void empfangeLeds() {
  int n;
  while ((n = ledUdp.parsePacket()) > 0) {
    n = ledUdp.read(paket, sizeof(paket));
    if (n < 7 || paket[0] != 4) continue;
    pause = paket[1];
    int erste = (paket[2] << 8) | paket[3];
    for (int i = 0; 4 + i * 3 + 2 < n && erste + i < LED_COUNT; i++) {
      streifen.setPixelColor(erste + i, paket[4 + i * 3], paket[5 + i * 3], paket[6 + i * 3]);
    }
    an = true;
    letztesBild = millis();
    streifen.show();
  }
  if (an && pause != 255 && millis() - letztesBild > pause * 1000UL) {
    streifen.clear();
    streifen.show();
    an = false;
  }
}

void loop() {
  empfangeLeds();
  if (WiFi.status() == WL_CONNECTED && millis() - letzterSensor >= 33) {
    letzterSensor = millis();
    sendeOsc("/sensor/licht", analogRead(LICHT) / 4095.0);
    sendeOsc("/sensor/drehung", analogRead(DREHREGLER) / 4095.0);
    sendeOsc("/sensor/taste", digitalRead(TASTER) == LOW ? 1 : 0);
  }
}
