#include <stdio.h>

#include "driver/gpio.h"
#include "esp_err.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "oled.h"

#define SIGNAL_PIN 40
#define ACTIVE_LOW 1

static const char *TAG = "oled_obstacle";
static bool g_raw = false;
static bool g_active = false;
static uint32_t g_events = 0;
static int64_t g_boot_us = 0;

static bool is_active(bool raw)
{
#if ACTIVE_LOW
    return !raw;
#else
    return raw;
#endif
}

static void draw_screen(void)
{
    char buf[32];
    oled_clear();
    oled_text(0, 0, "IR OBSTACLE GPIO40", 1);
    oled_text(0, 14, g_active ? "OBSTACLE" : "CLEAR", 2);
    snprintf(buf, sizeof(buf), "Raw: %s", g_raw ? "HIGH" : "LOW");
    oled_text(0, 36, buf, 1);
    snprintf(buf, sizeof(buf), "Events: %lu", (unsigned long)g_events);
    oled_text(0, 46, buf, 1);
    snprintf(buf, sizeof(buf), "Uptime: %llds", (long long)((esp_timer_get_time() - g_boot_us) / 1000000));
    oled_text(0, 56, buf, 1);
    oled_show();
}

void app_main(void)
{
    ESP_ERROR_CHECK(oled_init());

    gpio_config_t cfg = {
        .pin_bit_mask = 1ULL << SIGNAL_PIN,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    ESP_ERROR_CHECK(gpio_config(&cfg));

    g_boot_us = esp_timer_get_time();
    g_raw = gpio_get_level(SIGNAL_PIN) != 0;
    g_active = is_active(g_raw);
    draw_screen();
    ESP_LOGI(TAG, "ready on GPIO%d (raw=%d active=%d)", SIGNAL_PIN, g_raw ? 1 : 0, g_active ? 1 : 0);

    int64_t last_draw = 0;
    while (true) {
        bool raw = gpio_get_level(SIGNAL_PIN) != 0;
        if (raw != g_raw) {
            g_raw = raw;
            bool active = is_active(raw);
            if (active && !g_active) {
                ++g_events;
            }
            g_active = active;
            ESP_LOGI(TAG, "%s (raw=%s, events=%lu)", g_active ? "OBSTACLE" : "CLEAR",
                     g_raw ? "HIGH" : "LOW", (unsigned long)g_events);
            draw_screen();
            last_draw = esp_timer_get_time();
        }

        int64_t now = esp_timer_get_time();
        if (now - last_draw >= 250000) {
            last_draw = now;
            draw_screen();
        }
        vTaskDelay(pdMS_TO_TICKS(20));
    }
}
