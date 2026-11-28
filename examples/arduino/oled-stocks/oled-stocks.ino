/*
 * Global stock indices on a 0.96" I2C OLED (128x64).
 * ESP32-S3 16R8N, SDA=GPIO1, SCL=GPIO2, OLED 0x3C.
 *
 * Data: Eastmoney global indices (S&P 500, Dow, Nasdaq 100, DAX,
 * Shanghai Composite, Shenzhen Component).
 * Display refresh: 1 s; network fetch: 5 s; page rotation: 5 s.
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
    "https://push2.eastmoney.com/api/qt/ulist.np/get"
    "?fltt=2&secids=100.SPX,100.DJIA,100.NDX,100.GDAXI,1.000001,0.399001"
    "&fields=f2,f3,f12,f14";

static const unsigned long FETCH_INTERVAL_MS = 5000UL;
static const unsigned long DISPLAY_INTERVAL_MS = 1000UL;
static const unsigned long PAGE_INTERVAL_MS = 5000UL;
static const unsigned long WIFI_RETRY_MS = 5000UL;

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

struct Quote {
    const char *code;
    const char *label;
    float price;
    float percent;
    bool valid;
};

static Quote g_quotes[] = {
    {"SPX", "SPX", NAN, NAN, false},
    {"DJIA", "DJIA", NAN, NAN, false},
    {"NDX", "NDX", NAN, NAN, false},
    {"GDAXI", "DAX", NAN, NAN, false},
    {"000001", "SSE", NAN, NAN, false},
    {"399001", "SZSE", NAN, NAN, false},
};
static const int QUOTE_COUNT = sizeof(g_quotes) / sizeof(g_quotes[0]);

static unsigned long g_last_fetch = 0;
static unsigned long g_last_fetch_attempt = 0;
static unsigned long g_last_display = 0;
static unsigned long g_last_page = 0;
static unsigned long g_last_wifi_attempt = 0;
static int g_page = 0;
static String g_status = "starting";

static float extract_number(const String &object, const char *key) {
    String needle = String("\"") + key + "\":";
    int k = object.indexOf(needle);
    if (k < 0) {
        return NAN;
    }
    int start = k + needle.length();
    int end = object.indexOf(',', start);
    if (end < 0) {
        end = object.indexOf('}', start);
    }
    if (end < 0) {
        return NAN;
    }
    String value = object.substring(start, end);
    value.trim();
    if (value.length() == 0 || value == "-" || value == "null") {
        return NAN;
    }
    return value.toFloat();
}

static bool fetch_quotes() {
    if (WiFi.status() != WL_CONNECTED) {
        g_status = "WiFi offline";
        return false;
    }

    g_status = "fetching";
    WiFiClientSecure client;
    client.setInsecure();  // Demo only; pin a CA for production.

    HTTPClient https;
    https.setConnectTimeout(5000);
    https.setTimeout(10000);
    https.addHeader("User-Agent", "ESP32-S3-OledStocks");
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

    bool any = false;
    for (int i = 0; i < QUOTE_COUNT; ++i) {
        Quote &quote = g_quotes[i];
        quote.valid = false;
        String code_key = String("\"f12\":\"") + quote.code + "\"";
        int pos = payload.indexOf(code_key);
        if (pos < 0) {
            continue;
        }
        int obj_start = payload.lastIndexOf('{', pos);
        int obj_end = payload.indexOf('}', pos);
        if (obj_start < 0 || obj_end <= obj_start) {
            continue;
        }
        String object = payload.substring(obj_start, obj_end + 1);
        float price = extract_number(object, "f2");
        float percent = extract_number(object, "f3");
        if (!isnan(price)) {
            quote.price = price;
            quote.percent = percent;
            quote.valid = true;
            any = true;
        }
    }

    if (any) {
        g_status = "eastmoney";
        Serial.print("Stocks:");
        for (int i = 0; i < QUOTE_COUNT; ++i) {
            if (g_quotes[i].valid) {
                Serial.printf(" %s=%.1f(%+.1f%%)", g_quotes[i].label,
                              g_quotes[i].price, g_quotes[i].percent);
            } else {
                Serial.printf(" %s=--", g_quotes[i].label);
            }
        }
        Serial.println();
        return true;
    }

    g_status = "no data";
    return false;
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

static void draw_row(int y, const Quote &quote) {
    display.setCursor(0, y);
    display.print(quote.label);

    char price[16];
    char pct[16];
    if (quote.valid && !isnan(quote.price)) {
        snprintf(price, sizeof(price), "%.1f", quote.price);
        if (isnan(quote.percent)) {
            snprintf(pct, sizeof(pct), "--");
        } else {
            snprintf(pct, sizeof(pct), "%+.1f%%", quote.percent);
        }
    } else {
        snprintf(price, sizeof(price), "--");
        snprintf(pct, sizeof(pct), "--");
    }

    display.setCursor(40, y);
    display.print(price);
    display.setCursor(95, y);
    display.print(pct);
}

static void draw_screen() {
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);

    display.setCursor(0, 0);
    display.print(g_page == 0 ? "US MARKETS" : "DE / CN MARKETS");

    int first = g_page == 0 ? 0 : 3;
    draw_row(12, g_quotes[first + 0]);
    draw_row(24, g_quotes[first + 1]);
    draw_row(36, g_quotes[first + 2]);

    display.setCursor(0, 48);
    display.print(updated_text());
    display.setCursor(0, 56);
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
        configTzTime("CST-8", "ntp.aliyun.com", "pool.ntp.org");
        g_last_fetch_attempt = millis();
        if (fetch_quotes()) {
            g_last_fetch = millis();
        }
    } else {
        g_status = "WiFi timeout";
        Serial.println("WiFi connection failed");
    }

    g_last_display = millis();
    g_last_page = millis();
}

void loop() {
    unsigned long now = millis();

    if (WiFi.status() != WL_CONNECTED) {
        if (now - g_last_wifi_attempt >= WIFI_RETRY_MS) {
            g_last_wifi_attempt = now;
            WiFi.reconnect();
            g_status = "WiFi reconnect";
        }
    } else if (now - g_last_fetch_attempt >= FETCH_INTERVAL_MS) {
        g_last_fetch_attempt = now;
        if (fetch_quotes()) {
            g_last_fetch = now;
        }
    }

    if (now - g_last_page >= PAGE_INTERVAL_MS) {
        g_last_page = now;
        g_page ^= 1;
    }

    if (now - g_last_display >= DISPLAY_INTERVAL_MS) {
        g_last_display = now;
        draw_screen();
    }

    delay(50);
}
