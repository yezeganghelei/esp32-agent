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
#include "lvgl.h"
#include "oled.h"
#include "secrets.h"
#include "wifi_http.h"

static const char *TAG = "lvgl_weather";
static const char *API_URL =
    "https://api.open-meteo.com/v1/forecast"
    "?latitude=52.520&longitude=13.405"
    "&current=temperature_2m,relative_humidity_2m,weather_code"
    "&timezone=Europe%2FBerlin";

static lv_disp_draw_buf_t s_draw_buf;
static lv_color_t s_draw_buf_mem[128 * 64];
static uint8_t s_fb[128 * 64 / 8];

static lv_obj_t *s_temp_label;
static lv_obj_t *s_hum_label;
static lv_obj_t *s_updated_label;
static lv_obj_t *s_sun;
static lv_obj_t *s_cloud;
static lv_obj_t *s_rain;

static bool g_have = false;
static int64_t g_last_fetch = 0;
static int64_t g_last_attempt = 0;

static void flush_cb(lv_disp_drv_t *drv, const lv_area_t *area, lv_color_t *color_p)
{
    memset(s_fb, 0, sizeof(s_fb));
    int32_t w = area->x2 - area->x1 + 1;
    for (int32_t y = area->y1; y <= area->y2; ++y) {
        for (int32_t x = area->x1; x <= area->x2; ++x) {
            lv_color_t c = color_p[(y - area->y1) * w + (x - area->x1)];
            if (c.full > 127) {
                s_fb[(y / 8) * 128 + x] |= (uint8_t)(1 << (y % 8));
            }
        }
    }
    esp_lcd_panel_draw_bitmap(oled_panel(), 0, 0, 128, 64, s_fb);
    lv_disp_flush_ready(drv);
}

static lv_obj_t *circle(lv_obj_t *parent, int x, int y, int d)
{
    lv_obj_t *obj = lv_obj_create(parent);
    lv_obj_set_size(obj, d, d);
    lv_obj_set_pos(obj, x, y);
    lv_obj_set_style_radius(obj, LV_RADIUS_CIRCLE, 0);
    lv_obj_set_style_bg_color(obj, lv_color_white(), 0);
    lv_obj_set_style_bg_opa(obj, LV_OPA_COVER, 0);
    lv_obj_set_style_border_width(obj, 0, 0);
    return obj;
}

static lv_obj_t *rect(lv_obj_t *parent, int x, int y, int w, int h)
{
    lv_obj_t *obj = lv_obj_create(parent);
    lv_obj_set_size(obj, w, h);
    lv_obj_set_pos(obj, x, y);
    lv_obj_set_style_radius(obj, 0, 0);
    lv_obj_set_style_bg_color(obj, lv_color_white(), 0);
    lv_obj_set_style_bg_opa(obj, LV_OPA_COVER, 0);
    lv_obj_set_style_border_width(obj, 0, 0);
    return obj;
}

static lv_obj_t *icon_container(lv_obj_t *parent)
{
    lv_obj_t *obj = lv_obj_create(parent);
    lv_obj_set_size(obj, 32, 32);
    lv_obj_set_pos(obj, 94, 0);
    lv_obj_set_style_bg_opa(obj, LV_OPA_TRANSP, 0);
    lv_obj_set_style_border_width(obj, 0, 0);
    lv_obj_set_style_pad_all(obj, 0, 0);
    return obj;
}

static void build_icons(lv_obj_t *scr)
{
    s_sun = icon_container(scr);
    circle(s_sun, 8, 8, 16);
    rect(s_sun, 14, 0, 4, 6);
    rect(s_sun, 14, 26, 4, 6);
    rect(s_sun, 0, 14, 6, 4);
    rect(s_sun, 26, 14, 6, 4);

    s_cloud = icon_container(scr);
    circle(s_cloud, 2, 8, 12);
    circle(s_cloud, 10, 4, 14);
    circle(s_cloud, 18, 8, 12);
    rect(s_cloud, 2, 16, 28, 8);

    s_rain = icon_container(scr);
    circle(s_rain, 2, 4, 12);
    circle(s_rain, 10, 0, 14);
    circle(s_rain, 18, 4, 12);
    rect(s_rain, 2, 12, 28, 8);
    rect(s_rain, 6, 24, 2, 6);
    rect(s_rain, 14, 24, 2, 6);
    rect(s_rain, 22, 24, 2, 6);

    lv_obj_add_flag(s_sun, LV_OBJ_FLAG_HIDDEN);
    lv_obj_add_flag(s_cloud, LV_OBJ_FLAG_HIDDEN);
    lv_obj_add_flag(s_rain, LV_OBJ_FLAG_HIDDEN);
}

static void show_icon(int code)
{
    lv_obj_add_flag(s_sun, LV_OBJ_FLAG_HIDDEN);
    lv_obj_add_flag(s_cloud, LV_OBJ_FLAG_HIDDEN);
    lv_obj_add_flag(s_rain, LV_OBJ_FLAG_HIDDEN);
    if (code == 0) {
        lv_obj_clear_flag(s_sun, LV_OBJ_FLAG_HIDDEN);
    } else if (code >= 51 && code <= 82) {
        lv_obj_clear_flag(s_rain, LV_OBJ_FLAG_HIDDEN);
    } else {
        lv_obj_clear_flag(s_cloud, LV_OBJ_FLAG_HIDDEN);
    }
}

static float extract_number(const char *object, const char *key)
{
    const char *p = strstr(object, key);
    if (p == NULL) return NAN;
    p += strlen(key);
    return strtof(p, NULL);
}

static void set_updated_text(void)
{
    time_t now = time(NULL);
    if (now < 1700000000) {
        lv_label_set_text(s_updated_label, "Updated --:--");
        return;
    }
    struct tm local;
    localtime_r(&now, &local);
    char buf[32];
    strftime(buf, sizeof(buf), "Updated %H:%M:%S", &local);
    lv_label_set_text(s_updated_label, buf);
}

static void clock_cb(lv_timer_t *timer)
{
    (void)timer;
    set_updated_text();
}

static bool fetch_weather(void)
{
    static char payload[4096];
    int status = http_get(API_URL, payload, sizeof(payload));
    if (status != 200) {
        ESP_LOGW(TAG, "HTTP %d", status);
        return false;
    }
    const char *current = strstr(payload, "\"current\":");
    if (current == NULL) return false;
    float t = extract_number(current, "\"temperature_2m\":");
    float h = extract_number(current, "\"relative_humidity_2m\":");
    float code = extract_number(current, "\"weather_code\":");
    if (isnan(t)) return false;
    char buf[32];
    snprintf(buf, sizeof(buf), "%.1f C", t);
    lv_label_set_text(s_temp_label, buf);
    snprintf(buf, sizeof(buf), "Humidity %d %%", isnan(h) ? -1 : (int)h);
    lv_label_set_text(s_hum_label, buf);
    show_icon(isnan(code) ? 3 : (int)code);
    g_have = true;
    ESP_LOGI(TAG, "Weather: %.1f C, %d %%, code=%d", t, isnan(h) ? -1 : (int)h,
             isnan(code) ? -1 : (int)code);
    return true;
}

static void build_ui(void)
{
    lv_obj_t *scr = lv_scr_act();
    lv_obj_set_style_bg_color(scr, lv_color_black(), 0);

    lv_obj_t *city = lv_label_create(scr);
    lv_label_set_text(city, "Berlin");
    lv_obj_set_style_text_color(city, lv_color_white(), 0);
    lv_obj_set_pos(city, 0, 0);

    s_temp_label = lv_label_create(scr);
    lv_label_set_text(s_temp_label, "--.- C");
    lv_obj_set_style_text_color(s_temp_label, lv_color_white(), 0);
    lv_obj_set_style_text_font(s_temp_label, &lv_font_montserrat_14, 0);
    lv_obj_set_pos(s_temp_label, 0, 14);

    s_hum_label = lv_label_create(scr);
    lv_label_set_text(s_hum_label, "Humidity -- %");
    lv_obj_set_style_text_color(s_hum_label, lv_color_white(), 0);
    lv_obj_set_pos(s_hum_label, 0, 36);

    s_updated_label = lv_label_create(scr);
    lv_label_set_text(s_updated_label, "Updated --:--");
    lv_obj_set_style_text_color(s_updated_label, lv_color_white(), 0);
    lv_obj_set_pos(s_updated_label, 0, 48);

    build_icons(scr);
    lv_timer_create(clock_cb, 1000, NULL);
}

void app_main(void)
{
    ESP_ERROR_CHECK(oled_init());

    lv_init();
    lv_disp_draw_buf_init(&s_draw_buf, s_draw_buf_mem, NULL, 128 * 64);
    lv_disp_drv_t disp_drv;
    lv_disp_drv_init(&disp_drv);
    disp_drv.hor_res = 128;
    disp_drv.ver_res = 64;
    disp_drv.flush_cb = flush_cb;
    disp_drv.draw_buf = &s_draw_buf;
    disp_drv.full_refresh = 1;
    lv_disp_drv_register(&disp_drv);

    build_ui();
    lv_timer_handler();

    esp_err_t wifi = wifi_connect(WIFI_SSID, WIFI_PASS, 20);
    if (wifi == ESP_OK) {
        time_sync("CET-1CEST,M3.5.0,M10.5.0/3");
        set_updated_text();
        if (fetch_weather()) g_last_fetch = esp_timer_get_time();
        g_last_attempt = esp_timer_get_time();
    } else {
        lv_label_set_text(s_updated_label, "WiFi timeout");
    }
    lv_timer_handler();

    while (true) {
        int64_t now = esp_timer_get_time();
        if (wifi == ESP_OK) {
            bool due = !g_have ? (now - g_last_attempt >= 30000000)
                               : (now - g_last_fetch >= 600000000);
            if (due) {
                g_last_attempt = now;
                if (fetch_weather()) g_last_fetch = now;
            }
        }
        lv_tick_inc(5);
        lv_timer_handler();
        vTaskDelay(pdMS_TO_TICKS(5));
    }
}
