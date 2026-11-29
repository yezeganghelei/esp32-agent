#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SH110X.h>

// Pin definitions
#define PIN_SH1106_SDA 8
#define PIN_SH1106_SCL 9

Adafruit_SH1106G display(128, 64, &Wire, -1);

void setup() {
    Serial.begin(115200);
    delay(200);

    Wire.begin(PIN_SH1106_SDA, PIN_SH1106_SCL);
    if (!display.begin(0x3C, true)) {
    Serial.println("SH1106 not found");
} else {
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SH110X_WHITE);
    display.setCursor(0, 0);
    display.println("ESP32-Agent");
    display.display();
}
    Serial.println("Initialized");
}

void loop() {
    // Application logic goes here.
    delay(1000);
}
