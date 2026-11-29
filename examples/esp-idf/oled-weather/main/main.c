#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include "esp_err.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "oled.h"
#include "secrets.h"
#include "wifi_http.h"

static const char *TAG = "oled_weather";
static const char *API_URL =
    "https://api.open-meteo.com/v1/forecast"
    "?latitude=52.520&longitude=13.405"
    "&current=temperature_2m,relative_humidity_2m"
    "&timezone=Europe%2FBerlin";

static float g_temp = NAN;
static int g_hum = -1;
static bool g_have = false;
static const char *g_status = "starting";
static int64_t g_last_fetch = 0;
static int64_t g_last_attempt = 0;

static float extract_number(const char *object, const char *key)
{
    const char *p = strstr(object, key);
    if (p == NULL) return NAN;
    p += strlen(key);
    return strtof(p, NULL);
}

static bool fetch_weather(void)
{
    static char payload[4096];
    g_status = "fetching";
    int status = http_get(API_URL, payload, sizeof(payload));
    if (status != 200) {
        ESP_LOGW(TAG, "HTTP %d", status);
        g_status = "HTTP error";
        return false;
    }
    const char *current = strstr(payload, "\"current\":");
    if (current == NULL) {
        g_status = "JSON error";
        return false;
    }
    float t = extract_number(current, "\"temperature_2m\":");
    float h = extract_number(current, "\"relative_humidity_2m\":");
    if (isnan(t)) {
        g_status = "no temp";
        return false;
    }
    g_temp = t;
    g_hum = isnan(h) ? -1 : (int)h;
    g_have = true;
    g_status = "Open-Meteo";
    ESP_LOGI(TAG, "Weather: %.1f C, %d %%", g_temp, g_hum);
    return true;
}

static void updated_text(char *buf, size_t len)
{
    time_t now = time(NULL);
    if (now < 1700000000) {
        snprintf(buf, len, "Updated --:--:--");
        return;
    }
    struct tm local;
    localtime_r(&now, &local);
    strftime(buf, len, "Updated %H:%M:%S", &local);
}

static void draw_screen(void)
{
    char buf[40];
    oled_clear();
    oled_text(0, 0, "Berlin, Germany", 1);
    if (g_have && !isnan(g_temp)) {
        snprintf(buf, sizeof(buf), "%.1f C", g_temp);
    } else {
        snprintf(buf, sizeof(buf), "--.- C");
    }
    oled_text(0, 12, buf, 2);
    if (g_have && g_hum >= 0) {
        snprintf(buf, sizeof(buf), "Humidity %d %%", g_hum);
    } else {
        snprintf(buf, sizeof(buf), "Humidity -- %%");
    }
    oled_text(0, 34, buf, 1);
    updated_text(buf, sizeof(buf));
    oled_text(0, 46, buf, 1);
    oled_text(0, 56, g_status, 1);
    oled_show();
}

void app_main(void)
{
    ESP_ERROR_CHECK(oled_init());
    esp_err_t wifi = wifi_connect(WIFI_SSID, WIFI_PASS, 20);
    if (wifi == ESP_OK) {
        time_sync("CET-1CEST,M3.5.0,M10.5.0/3");
        if (fetch_weather()) {
            g_last_fetch = esp_timer_get_time();
        }
        g_last_attempt = esp_timer_get_time();
    } else {
        g_status = "WiFi timeout";
        ESP_LOGE(TAG, "WiFi failed");
    }
    draw_screen();

    int64_t last_draw = 0;
    while (true) {
        int64_t now = esp_timer_get_time();
        if (wifi == ESP_OK) {
            bool due = !g_have ? (now - g_last_attempt >= 30000000)
                               : (now - g_last_fetch >= 600000000);
            if (due) {
                g_last_attempt = now;
                if (fetch_weather()) {
                    g_last_fetch = now;
                }
            }
        }
        if (now - last_draw >= 1000000) {
            last_draw = now;
            draw_screen();
        }
        vTaskDelay(pdMS_TO_TICKS(100));
    }
}
