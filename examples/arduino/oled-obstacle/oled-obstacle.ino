/*
 * IR obstacle avoidance module on GPIO40 + 0.96" I2C OLED (128x64).
 * ESP32-S3 16R8N, SDA=GPIO1, SCL=GPIO2, OLED 0x3C.
 *
 * Typical FC-51 module: OUT is LOW when an obstacle is detected.
 * Set OBSTACLE_ACTIVE_LOW to 0 for active-high modules.
 */

#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define OBSTACLE_PIN 40
#define OBSTACLE_ACTIVE_LOW 1
#define OLED_SDA 1
#define OLED_SCL 2
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET -1

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

static bool g_raw = false;
static bool g_obstacle = false;
static unsigned long g_events = 0;
static unsigned long g_boot_ms = 0;
static unsigned long g_last_draw = 0;

static bool is_obstacle(bool raw) {
#if OBSTACLE_ACTIVE_LOW
    return !raw;
#else
    return raw;
#endif
}

static void draw_screen() {
    display.clearDisplay();
    display.setTextColor(SSD1306_WHITE);

    display.setTextSize(1);
    display.setCursor(0, 0);
    display.print("IR OBSTACLE  GPIO40");

    display.setTextSize(2);
    display.setCursor(0, 12);
    display.print(g_obstacle ? "OBSTACLE" : "CLEAR");

    display.setTextSize(1);
    display.setCursor(0, 34);
    display.print("Raw: ");
    display.print(g_raw ? "HIGH" : "LOW");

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

    pinMode(OBSTACLE_PIN, INPUT_PULLUP);
    g_boot_ms = millis();
    g_raw = digitalRead(OBSTACLE_PIN);
    g_obstacle = is_obstacle(g_raw);

    oled_init();
    draw_screen();

    Serial.printf("Obstacle sensor ready on GPIO%d (raw=%d, obstacle=%d)\n",
                  OBSTACLE_PIN, g_raw ? 1 : 0, g_obstacle ? 1 : 0);
}

void loop() {
    bool raw = digitalRead(OBSTACLE_PIN);
    if (raw != g_raw) {
        g_raw = raw;
        bool obstacle = is_obstacle(raw);
        if (obstacle && !g_obstacle) {
            ++g_events;
        }
        g_obstacle = obstacle;
        Serial.printf("Obstacle %s (raw=%s, events=%lu)\n",
                      g_obstacle ? "DETECTED" : "CLEAR",
                      g_raw ? "HIGH" : "LOW", g_events);
    }

    unsigned long now = millis();
    if (now - g_last_draw >= 250) {
        g_last_draw = now;
        draw_screen();
    }

    delay(10);
}
