#include <Arduino.h>

// Pin definitions
#define PIN_ADC 1

void setup() {
    Serial.begin(115200);
    delay(200);

    analogReadResolution(12);  // 12-bit, 0-4095
    // analogSetAttenuation(ADC_11db);  // full 0-3.3V range
    Serial.println("Initialized");
}

void loop() {
    // Application logic goes here.
    delay(1000);
}
