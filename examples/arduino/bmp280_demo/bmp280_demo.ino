#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_BMP280.h>

// Pin definitions
#define PIN_BMP280_SDA 8
#define PIN_BMP280_SCL 9

Adafruit_BMP280 bmp;

void setup() {
    Serial.begin(115200);
    delay(200);

    Wire.begin(PIN_BMP280_SDA, PIN_BMP280_SCL);
    if (!bmp.begin(0x76)) {
    Serial.println("BMP280 not found");
}
    Serial.println("Initialized");
}

void loop() {
    Serial.printf("BMP280 T=%.2f C P=%.2f hPa\n", bmp.readTemperature(), bmp.readPressure() / 100.0F);
    delay(2000);
}
