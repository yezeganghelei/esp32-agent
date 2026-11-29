#include <Arduino.h>

// Pin definitions
#define PIN_TX 17
#define PIN_RX 18

void setup() {
    Serial.begin(115200);
    delay(200);

    Serial1.begin(115200, SERIAL_8N1, PIN_RX, PIN_TX);
    Serial.println("Initialized");
}

void loop() {
    // Application logic goes here.
    delay(1000);
}
