/*
 * HC-SR501 PIR motion sensor on GPIO40 + 0.96" I2C OLED (128x64).
 * ESP32-S3 16R8N, SDA=GPIO1, SCL=GPIO2, OLED 0x3C.
 *
 * HC-SR501: VCC=5V, GND=GND, OUT=GPIO40 (3.3V HIGH on motion).
 * Note: the sensor needs 30-60 s warm-up; motion events are counted after boot.
 */

#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define PIR_PIN 40
#define OLED_SDA 1
#define OLED_SCL 2
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET -1

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

static bool g_last_raw = false;
static bool g_motion = false;
static unsigned long g_events = 0;
static unsigned long g_boot_ms = 0;
static unsigned long g_last_draw = 0;

static void draw_screen() {
    display.clearDisplay();
    display.setTextColor(SSD1306_WHITE);

    display.setTextSize(1);
    display.setCursor(0, 0);
    display.print("HC-SR501 PIR  GPIO40");

    display.setTextSize(2);
    display.setCursor(0, 12);
    display.print(g_motion ? "MOTION" : "CLEAR");

    display.setTextSize(1);
    display.setCursor(0, 34);
    display.print("Raw: ");
    display.print(g_last_raw ? "HIGH" : "LOW");

    display.setCursor(0, 44);
    display.print("Events: ");
    display.print(g_events);

    display.setCursor(0, 54);
    display.print("Uptime: ");
    display.print((millis() - g_boot_ms) / 1000UL);
    display.print("s");

    display.display();
}

static void oled_init() {
    Wire.begin(OLED_SDA, OLED_SCL);
    Wire.setClock(400000);
    for (uint8_t addr : {0x3C, 0x3D}) {
        if (display.begin(SSD1306_SWITCHCAPVCC, addr)) {
            Serial.printf("SSD1306 init OK at 0x%02X\n", addr);
            display.clearDisplay();
            display.display();
            return;
        }
    }
    Serial.println("SSD1306 init failed");
}

void setup() {
    Serial.begin(115200);
    delay(500);

    pinMode(PIR_PIN, INPUT);
    g_boot_ms = millis();
    g_last_raw = digitalRead(PIR_PIN);
    g_motion = g_last_raw;

    oled_init();
    draw_screen();

    Serial.printf("PIR ready on GPIO%d (raw=%d)\n", PIR_PIN, g_last_raw ? 1 : 0);
}

void loop() {
    bool raw = digitalRead(PIR_PIN);
    if (raw != g_last_raw) {
        g_last_raw = raw;
        g_motion = raw;
        if (raw) {
            ++g_events;
        }
        Serial.printf("PIR %s (events=%lu)\n", raw ? "MOTION" : "CLEAR", g_events);
        draw_screen();
        g_last_draw = millis();
    }

    unsigned long now = millis();
    if (now - g_last_draw >= 250) {
        g_last_draw = now;
        draw_screen();
    }

    delay(20);
}
