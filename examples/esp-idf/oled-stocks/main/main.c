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

static const char *TAG = "oled_stocks";
static const char *API_URL =
    "https://push2.eastmoney.com/api/qt/ulist.np/get"
    "?fltt=2&secids=100.SPX,100.DJIA,100.NDX,100.GDAXI,1.000001,0.399001"
    "&fields=f2,f3,f12,f14";

typedef struct {
    const char *code;
    const char *label;
    float price;
    float percent;
    bool valid;
} quote_t;

static quote_t g_quotes[] = {
    {"SPX", "SPX", NAN, NAN, false},
    {"DJIA", "DJIA", NAN, NAN, false},
    {"NDX", "NDX", NAN, NAN, false},
    {"GDAXI", "DAX", NAN, NAN, false},
    {"000001", "SSE", NAN, NAN, false},
    {"399001", "SZSE", NAN, NAN, false},
};
static const int QUOTE_COUNT = sizeof(g_quotes) / sizeof(g_quotes[0]);

static const char *g_status = "starting";
static int g_page = 0;
static int64_t g_last_fetch = 0;
static int64_t g_last_attempt = 0;

static float extract_number(const char *object, const char *key)
{
    const char *p = strstr(object, key);
    if (p == NULL) return NAN;
    p += strlen(key);
    if (*p == '-' || (*p >= '0' && *p <= '9')) {
        return strtof(p, NULL);
    }
    return NAN;
}

static bool parse_quote(const char *payload, const char *code, float *price, float *percent)
{
    char key[40];
    snprintf(key, sizeof(key), "\"f12\":\"%s\"", code);
    const char *p = strstr(payload, key);
    if (p == NULL) return false;
    const char *start = p;
    while (start > payload && *start != '{') --start;
    const char *end = strchr(p, '}');
    if (start == NULL || end == NULL || end <= start) return false;
    size_t len = (size_t)(end - start + 1);
    if (len >= 512) return false;
    char obj[512];
    memcpy(obj, start, len);
    obj[len] = '\0';
    float f2 = extract_number(obj, "\"f2\":");
    float f3 = extract_number(obj, "\"f3\":");
    if (isnan(f2)) return false;
    *price = f2;
    *percent = f3;
    return true;
}

static bool fetch_quotes(void)
{
    static char payload[4096];
    g_status = "fetching";
    int status = http_get(API_URL, payload, sizeof(payload));
    if (status != 200) {
        ESP_LOGW(TAG, "HTTP %d", status);
        g_status = "HTTP error";
        return false;
    }
    bool any = false;
    for (int i = 0; i < QUOTE_COUNT; ++i) {
        quote_t *q = &g_quotes[i];
        q->valid = parse_quote(payload, q->code, &q->price, &q->percent);
        any = any || q->valid;
    }
    if (any) {
        g_status = "eastmoney";
        ESP_LOGI(TAG, "SPX=%.1f DJIA=%.1f NDX=%.1f DAX=%.1f SSE=%.1f SZSE=%.1f",
                 g_quotes[0].price, g_quotes[1].price, g_quotes[2].price,
                 g_quotes[3].price, g_quotes[4].price, g_quotes[5].price);
        return true;
    }
    g_status = "no data";
    return false;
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

static void draw_row(int y, const quote_t *q)
{
    char price[16];
    char pct[16];
    if (q->valid && !isnan(q->price)) {
        snprintf(price, sizeof(price), "%.1f", q->price);
        if (isnan(q->percent)) snprintf(pct, sizeof(pct), "--");
        else snprintf(pct, sizeof(pct), "%+.1f%%", q->percent);
    } else {
        snprintf(price, sizeof(price), "--");
        snprintf(pct, sizeof(pct), "--");
    }
    oled_text(0, y, q->label, 1);
    oled_text(40, y, price, 1);
    oled_text(95, y, pct, 1);
}

static void draw_screen(void)
{
    char buf[40];
    oled_clear();
    oled_text(0, 0, g_page == 0 ? "US MARKETS" : "DE / CN MARKETS", 1);
    int first = g_page == 0 ? 0 : 3;
    draw_row(12, &g_quotes[first + 0]);
    draw_row(24, &g_quotes[first + 1]);
    draw_row(36, &g_quotes[first + 2]);
    updated_text(buf, sizeof(buf));
    oled_text(0, 48, buf, 1);
    oled_text(0, 56, g_status, 1);
    oled_show();
}

void app_main(void)
{
    ESP_ERROR_CHECK(oled_init());
    esp_err_t wifi = wifi_connect(WIFI_SSID, WIFI_PASS, 20);
    if (wifi == ESP_OK) {
        time_sync("CST-8");
        if (fetch_quotes()) g_last_fetch = esp_timer_get_time();
        g_last_attempt = esp_timer_get_time();
    } else {
        g_status = "WiFi timeout";
        ESP_LOGE(TAG, "WiFi failed");
    }
    draw_screen();

    int64_t last_draw = 0;
    int64_t last_page = 0;
    while (true) {
        int64_t now = esp_timer_get_time();
        if (wifi == ESP_OK && now - g_last_attempt >= 5000000) {
            g_last_attempt = now;
            if (fetch_quotes()) g_last_fetch = now;
        }
        if (now - last_page >= 5000000) {
            last_page = now;
            g_page ^= 1;
        }
        if (now - last_draw >= 1000000) {
            last_draw = now;
            draw_screen();
        }
        vTaskDelay(pdMS_TO_TICKS(50));
    }
}
