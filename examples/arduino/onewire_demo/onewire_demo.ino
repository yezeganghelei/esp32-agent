#include <Arduino.h>
#include <OneWire.h>
#include <DallasTemperature.h>

// Pin definitions
#define PIN_ONEWIRE 7

OneWire oneWire(PIN_ONEWIRE);
DallasTemperature sensors(&oneWire);

void setup() {
    Serial.begin(115200);
    delay(200);

    sensors.begin();
    Serial.println("Initialized");
}

void loop() {
    // Application logic goes here.
    delay(1000);
}
