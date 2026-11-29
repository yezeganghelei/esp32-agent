/*
 * DHT11 temperature/humidity on GPIO40 + 0.96" I2C OLED (128x64).
 * ESP32-S3 16R8N, SDA=GPIO1, SCL=GPIO2, OLED 0x3C.
 *
 * DHT11: VCC=3.3V (3.3-5V), GND=GND, DATA=GPIO40.
 * Most DHT11 modules include the 10k pull-up; bare sensors need one.
 */

#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define DHT_PIN 40
#define OLED_SDA 1
#define OLED_SCL 2
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET -1

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

static float g_temperature = NAN;
static float g_humidity = NAN;
static bool g_ok = false;
static unsigned long g_reads = 0;
static unsigned long g_failures = 0;
static unsigned long g_last_read = 0;
static unsigned long g_last_draw = 0;

static bool wait_level(int level, uint32_t timeout_us) {
    uint32_t start = micros();
    while (digitalRead(DHT_PIN) != level) {
        if (micros() - start > timeout_us) {
            return false;
        }
    }
    return true;
}

static bool read_dht11(float &temperature, float &humidity) {
    uint8_t data[5] = {0, 0, 0, 0, 0};

    pinMode(DHT_PIN, OUTPUT);
    digitalWrite(DHT_PIN, LOW);
    delay(20);
    pinMode(DHT_PIN, INPUT_PULLUP);
    delayMicroseconds(30);

    if (!wait_level(LOW, 1000)) return false;
    if (!wait_level(HIGH, 1000)) return false;
    if (!wait_level(LOW, 1000)) return false;

    for (int i = 0; i < 40; ++i) {
        if (!wait_level(HIGH, 1000)) return false;
        uint32_t start = micros();
        while (digitalRead(DHT_PIN) == HIGH) {
            if (micros() - start > 100) {
                break;
            }
        }
        uint32_t duration = micros() - start;
        data[i / 8] = (uint8_t)((data[i / 8] << 1) | (duration > 50 ? 1 : 0));
        if (i < 39 && !wait_level(LOW, 1000)) {
            return false;
        }
    }

    uint8_t checksum = (uint8_t)(data[0] + data[1] + data[2] + data[3]);
    if (checksum != data[4]) {
        return false;
    }

    humidity = data[0] + data[1] * 0.1f;
    if (data[2] & 0x80) {
        temperature = -((data[2] & 0x7F) + data[3] * 0.1f);
    } else {
        temperature = data[2] + data[3] * 0.1f;
    }
    return true;
}

static void draw_screen() {
    display.clearDisplay();
    display.setTextColor(SSD1306_WHITE);

    display.setTextSize(1);
    display.setCursor(0, 0);
    display.print("DHT11  GPIO40");

    display.setTextSize(2);
    display.setCursor(0, 12);
    if (!isnan(g_temperature)) {
        char buf[16];
        snprintf(buf, sizeof(buf), "%.1f C", g_temperature);
        display.print(buf);
    } else {
        display.print("--.- C");
    }

    display.setTextSize(1);
    display.setCursor(0, 34);
    if (!isnan(g_humidity)) {
        char buf[24];
        snprintf(buf, sizeof(buf), "Humidity %.1f %%", g_humidity);
        display.print(buf);
    } else {
        display.print("Humidity --.- %");
    }

    display.setCursor(0, 46);
    display.print(g_ok ? "Read: OK" : "Read: FAILED");
    display.setCursor(0, 56);
    display.print("OK ");
    display.print(g_reads);
    display.print("  Fail ");
    display.print(g_failures);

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

    pinMode(DHT_PIN, INPUT_PULLUP);
    oled_init();
    delay(1200);  // DHT11 needs ~1 s after power-on before the first read.

    g_last_read = millis() - 2500;
    g_last_draw = millis() - 500;
    Serial.println("DHT11 ready on GPIO40");
}

void loop() {
    unsigned long now = millis();

    if (now - g_last_read >= 2500) {
        g_last_read = now;
        float t = NAN;
        float h = NAN;
        if (read_dht11(t, h)) {
            g_temperature = t;
            g_humidity = h;
            g_ok = true;
            ++g_reads;
            Serial.printf("DHT11 OK: T=%.1f C H=%.1f %%\n", t, h);
        } else {
            g_ok = false;
            ++g_failures;
            Serial.println("DHT11 read failed (check wiring/pull-up/GPIO40)");
        }
    }

    if (now - g_last_draw >= 500) {
        g_last_draw = now;
        draw_screen();
    }

    delay(20);
}


