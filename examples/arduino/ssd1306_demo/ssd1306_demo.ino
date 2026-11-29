#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

// Pin definitions
#define PIN_SSD1306_SDA 8
#define PIN_SSD1306_SCL 9

Adafruit_SSD1306 display(128, 64, &Wire, -1);

void setup() {
    Serial.begin(115200);
    delay(200);

    Wire.begin(PIN_SSD1306_SDA, PIN_SSD1306_SCL);
    if (!display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    Serial.println("SSD1306 init failed");
} else {
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);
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
