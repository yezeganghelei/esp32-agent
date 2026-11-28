/*
 * 0.96" I2C OLED (128x64) - Hello World.
 * Board: ESP32-S3 16R8N, SDA=GPIO1, SCL=GPIO2, address 0x3C/0x3D.
 */

#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET -1
#define SDA_PIN 1
#define SCL_PIN 2

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

static void scan_i2c() {
    Serial.println("I2C scan:");
    for (uint8_t addr = 1; addr < 127; ++addr) {
        Wire.beginTransmission(addr);
        if (Wire.endTransmission() == 0) {
            Serial.printf("  found 0x%02X\n", addr);
        }
    }
}

void setup() {
    Serial.begin(115200);
    delay(500);

    Wire.begin(SDA_PIN, SCL_PIN);
    Wire.setClock(400000);
    scan_i2c();

    bool ok = false;
    for (uint8_t addr : {0x3C, 0x3D}) {
        if (display.begin(SSD1306_SWITCHCAPVCC, addr)) {
            Serial.printf("SSD1306 init OK at 0x%02X\n", addr);
            ok = true;
            break;
        }
    }
    if (!ok) {
        Serial.println("SSD1306 init failed (check wiring/address)");
        return;
    }

    display.clearDisplay();
    display.setTextColor(SSD1306_WHITE);
    display.setTextSize(2);
    display.setCursor(4, 24);
    display.print("hello test");
    display.display();
    Serial.println("OLED: hello test");
}

void loop() {
    delay(1000);
}
