/*
 * Photoresistor (light sensor) module on GPIO40 + 0.96" I2C OLED.
 * ESP32-S3 16R8N, SDA=GPIO1, SCL=GPIO2, OLED 0x3C.
 *
 * Typical LM393 photoresistor module: DO is LOW when bright (adjustable).
 * Set LIGHT_ACTIVE_LOW to 0 if your module is active-high.
 * GPIO40 is a digital GPIO, not an ADC pin; this uses DO, not AO.
 */

#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define LIGHT_PIN 40
#define LIGHT_ACTIVE_LOW 1
#define OLED_SDA 1
#define OLED_SCL 2
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET -1

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

static bool g_raw = false;
static bool g_bright = false;
static unsigned long g_events = 0;
static unsigned long g_boot_ms = 0;
static unsigned long g_last_draw = 0;

static bool is_bright(bool raw) {
#if LIGHT_ACTIVE_LOW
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
    display.print("LIGHT SENSOR  GPIO40");

    display.setTextSize(2);
    display.setCursor(0, 12);
    display.print(g_bright ? "BRIGHT" : "DARK");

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

    pinMode(LIGHT_PIN, INPUT_PULLUP);
    g_boot_ms = millis();
    g_raw = digitalRead(LIGHT_PIN);
    g_bright = is_bright(g_raw);

    oled_init();
    draw_screen();

    Serial.printf("Light sensor ready on GPIO%d (raw=%d, bright=%d)\n",
                  LIGHT_PIN, g_raw ? 1 : 0, g_bright ? 1 : 0);
}

void loop() {
    bool raw = digitalRead(LIGHT_PIN);
    if (raw != g_raw) {
        g_raw = raw;
        bool bright = is_bright(raw);
        if (bright && !g_bright) {
            ++g_events;
        }
        g_bright = bright;
        Serial.printf("Light %s (raw=%s, events=%lu)\n",
                      g_bright ? "BRIGHT" : "DARK",
                      g_raw ? "HIGH" : "LOW", g_events);
    }

    unsigned long now = millis();
    if (now - g_last_draw >= 250) {
        g_last_draw = now;
        draw_screen();
    }

    delay(10);
}
