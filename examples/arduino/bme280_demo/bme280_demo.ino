#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_BME280.h>

// Pin definitions
#define PIN_BME280_SDA 8
#define PIN_BME280_SCL 9

Adafruit_BME280 bme;

void setup() {
    Serial.begin(115200);
    delay(200);

    Wire.begin(PIN_BME280_SDA, PIN_BME280_SCL);
    if (!bme.begin(0x76)) {
    Serial.println("BME280 not found");
}
    Serial.println("Initialized");
}

void loop() {
    Serial.printf("BME280 T=%.2f C H=%.2f %% P=%.2f hPa\n", bme.readTemperature(), bme.readHumidity(), bme.readPressure() / 100.0F);
    delay(2000);
}
