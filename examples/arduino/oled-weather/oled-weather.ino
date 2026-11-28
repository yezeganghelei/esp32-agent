/*
 * Open-Meteo weather on a 0.96" I2C OLED (128x64).
 * ESP32-S3 16R8N, SDA=GPIO1, SCL=GPIO2, OLED 0x3C.
 *
 * Display refreshes every 1 s; weather is fetched every 10 min.
 */

#include <Arduino.h>
#include <math.h>
#include <string.h>
#include <Wire.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <time.h>

#include "secrets.h"

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET -1
#define OLED_SDA 1
#define OLED_SCL 2

static const char *API_URL =
    "https://api.open-meteo.com/v1/forecast"
    "?latitude=52.520&longitude=13.405"
    "&current=temperature_2m,relative_humidity_2m"
    "&timezone=Europe%2FBerlin";

static const unsigned long FETCH_INTERVAL_MS = 10UL * 60UL * 1000UL;
static const unsigned long DISPLAY_INTERVAL_MS = 1000UL;
static const unsigned long WIFI_RETRY_MS = 5000UL;
static const unsigned long FETCH_RETRY_MS = 30000UL;

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

static float g_temperature = NAN;
static int g_humidity = -1;
static bool g_have_weather = false;
static unsigned long g_last_fetch = 0;
static unsigned long g_last_fetch_attempt = 0;
static unsigned long g_last_display = 0;
static unsigned long g_last_wifi_attempt = 0;
static String g_status = "starting";

static bool fetch_weather() {
    if (WiFi.status() != WL_CONNECTED) {
        g_status = "WiFi offline";
        return false;
    }

    g_status = "fetching";
    WiFiClientSecure client;
    client.setInsecure();  // Demo only; use a CA for production.

    HTTPClient https;
    https.setConnectTimeout(5000);
    https.setTimeout(10000);
    if (!https.begin(client, API_URL)) {
        g_status = "HTTP begin failed";
        return false;
    }

    int code = https.GET();
    if (code != HTTP_CODE_OK) {
        g_status = "HTTP " + String(code);
        https.end();
        return false;
    }

    String payload = https.getString();
    https.end();

    int current_pos = payload.indexOf("\"current\":");
    if (current_pos < 0) {
        g_status = "JSON: no current";
        return false;
    }
    String current = payload.substring(current_pos);

    int t_key = current.indexOf("\"temperature_2m\":");
    if (t_key < 0) {
        g_status = "JSON: no temp";
        return false;
    }
    int t_start = t_key + strlen("\"temperature_2m\":");
    int t_end = current.indexOf(',', t_start);
    if (t_end < 0) {
        t_end = current.indexOf('}', t_start);
    }
    if (t_end < 0) {
        g_status = "JSON: temp end";
        return false;
    }
    String temp_str = current.substring(t_start, t_end);
    temp_str.trim();
    g_temperature = temp_str.toFloat();

    int h_key = current.indexOf("\"relative_humidity_2m\":");
    if (h_key >= 0) {
        int h_start = h_key + strlen("\"relative_humidity_2m\":");
        int h_end = current.indexOf(',', h_start);
        if (h_end < 0) {
            h_end = current.indexOf('}', h_start);
        }
        if (h_end > h_start) {
            String hum_str = current.substring(h_start, h_end);
            hum_str.trim();
            g_humidity = hum_str.toInt();
        }
    }

    g_have_weather = true;
    g_status = "Open-Meteo";
    Serial.printf("Weather: %.1f C, %d %%\n", g_temperature, g_humidity);
    return true;
}

static String updated_text() {
    time_t now = time(nullptr);
    if (now < 1700000000) {
        return "Updated --:--:--";
    }
    struct tm local;
    localtime_r(&now, &local);
    char buf[32];
    strftime(buf, sizeof(buf), "Updated %H:%M:%S", &local);
    return String(buf);
}

static void draw_screen() {
    display.clearDisplay();
    display.setTextColor(SSD1306_WHITE);

    display.setTextSize(1);
    display.setCursor(0, 0);
    display.print("Berlin, Germany");

    display.setTextSize(2);
    display.setCursor(0, 10);
    if (g_have_weather && !isnan(g_temperature)) {
        char buf[16];
        snprintf(buf, sizeof(buf), "%.1f C", g_temperature);
        display.print(buf);
    } else {
        display.print("--.- C");
    }

    display.setTextSize(1);
    display.setCursor(0, 30);
    if (g_have_weather && g_humidity >= 0) {
        char buf[24];
        snprintf(buf, sizeof(buf), "Humidity %d%%", g_humidity);
        display.print(buf);
    } else {
        display.print("Humidity --%");
    }

    display.setCursor(0, 42);
    display.print(updated_text());

    display.setCursor(0, 54);
    display.print(g_status);

    display.display();
}

void setup() {
    Serial.begin(115200);
    delay(500);

    Wire.begin(OLED_SDA, OLED_SCL);
    Wire.setClock(400000);

    bool oled_ok = false;
    for (uint8_t addr : {0x3C, 0x3D}) {
        if (display.begin(SSD1306_SWITCHCAPVCC, addr)) {
            Serial.printf("SSD1306 init OK at 0x%02X\n", addr);
            oled_ok = true;
            break;
        }
    }
    if (!oled_ok) {
        Serial.println("SSD1306 init failed");
    }

    WiFi.mode(WIFI_STA);
    WiFi.setAutoReconnect(true);
    WiFi.begin(WIFI_SSID, WIFI_PASS);
    Serial.printf("Connecting to WiFi %s", WIFI_SSID);
    unsigned long start = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - start < 20000) {
        delay(500);
        Serial.print(".");
    }
    Serial.println();
    if (WiFi.status() == WL_CONNECTED) {
        Serial.print("WiFi connected: ");
        Serial.println(WiFi.localIP());
        configTzTime("CET-1CEST,M3.5.0,M10.5.0/3", "pool.ntp.org", "ntp.aliyun.com");
        g_last_fetch_attempt = millis();
        fetch_weather();
        g_last_fetch = millis();
    } else {
        g_status = "WiFi timeout";
        Serial.println("WiFi connection failed");
    }

    g_last_display = millis();
}

void loop() {
    unsigned long now = millis();

    if (WiFi.status() != WL_CONNECTED) {
        if (now - g_last_wifi_attempt >= WIFI_RETRY_MS) {
            g_last_wifi_attempt = now;
            WiFi.reconnect();
            g_status = "WiFi reconnect";
        }
    } else {
        unsigned long interval = g_have_weather ? FETCH_INTERVAL_MS : FETCH_RETRY_MS;
        if (now - g_last_fetch_attempt >= interval && now - g_last_fetch >= interval) {
            g_last_fetch_attempt = now;
            if (fetch_weather()) {
                g_last_fetch = now;
            }
        }
    }

    if (now - g_last_display >= DISPLAY_INTERVAL_MS) {
        g_last_display = now;
        draw_screen();
    }

    delay(50);
}
