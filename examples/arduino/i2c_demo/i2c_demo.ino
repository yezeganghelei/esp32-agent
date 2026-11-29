#include <Arduino.h>
#include <Wire.h>

// Pin definitions
#define PIN_SDA 8
#define PIN_SCL 9

void setup() {
    Serial.begin(115200);
    delay(200);

    Wire.begin(PIN_SDA, PIN_SCL);
    Serial.println("Initialized");
}

void loop() {
    // Application logic goes here.
    delay(1000);
}
