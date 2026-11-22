/*
 * Arduino-ESP32 WS2812 orange on GPIO48.
 * Board: ESP32-S3 DevKitC-1 (16MB flash, 8MB octal PSRAM).
 */

#include <Arduino.h>

#define LED_PIN 48
#define ORANGE_R 255
#define ORANGE_G 165
#define ORANGE_B 0

static uint32_t last_log = 0;
static uint32_t uptime_s = 0;

void setup() {
    Serial.begin(115200);
    delay(1000);

    neopixelWrite(LED_PIN, ORANGE_R, ORANGE_G, ORANGE_B);
    Serial.printf("GPIO%d WS2812 set to orange RGB(%d,%d,%d)\n",
                  LED_PIN, ORANGE_R, ORANGE_G, ORANGE_B);
    last_log = millis();
}

void loop() {
    if (millis() - last_log >= 2000) {
        last_log = millis();
        Serial.printf("LED=orange RGB(%d,%d,%d) uptime=%us\n",
                      ORANGE_R, ORANGE_G, ORANGE_B, (unsigned)uptime_s);
        uptime_s += 2;
    }
}
