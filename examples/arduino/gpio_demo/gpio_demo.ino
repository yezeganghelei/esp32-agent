#include <Arduino.h>

// Pin definitions
#define PIN_LED 4
#define PIN_BUTTON 5

void setup() {
    Serial.begin(115200);
    delay(200);

    pinMode(PIN_LED, OUTPUT);
    digitalWrite(PIN_LED, LOW);
    pinMode(PIN_BUTTON, INPUT);
    Serial.println("Initialized");
}

void loop() {
    // Application logic goes here.
    delay(1000);
}
