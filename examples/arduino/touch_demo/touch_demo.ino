#include <Arduino.h>

// Pin definitions

void setup() {
    Serial.begin(115200);
    delay(200);

    Serial.println("Initialized");
}

void loop() {
    // Capacitive touch channels: 4, 5, 6
    Serial.printf("touch CH4 raw=%d\n", touchRead(4));
    Serial.printf("touch CH5 raw=%d\n", touchRead(5));
    Serial.printf("touch CH6 raw=%d\n", touchRead(6));
    delay(500);
}
