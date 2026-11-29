#include <Arduino.h>
#include <SPI.h>

// Pin definitions
#define PIN_MOSI 11
#define PIN_MISO 13
#define PIN_SCLK 12
#define PIN_CS 10

void setup() {
    Serial.begin(115200);
    delay(200);

    SPI.begin(PIN_SCLK, PIN_MISO, PIN_MOSI, PIN_CS);
    pinMode(PIN_CS, OUTPUT);
    digitalWrite(PIN_CS, HIGH);
    Serial.println("Initialized");
}

void loop() {
    // Application logic goes here.
    delay(1000);
}
