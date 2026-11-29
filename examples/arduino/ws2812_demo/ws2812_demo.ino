#include <Arduino.h>

// Pin definitions
#define PIN_WS2812_DATA 48

void setup() {
    Serial.begin(115200);
    delay(200);

    neopixelWrite(PIN_WS2812_DATA, 0, 255, 0);
    Serial.println("WS2812 orange RGB(0,255,0)");
    Serial.println("Initialized");
}

void loop() {
    // Application logic goes here.
    delay(1000);
}
