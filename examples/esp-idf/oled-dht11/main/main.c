#include <math.h>
#include <stdio.h>

#include "driver/gpio.h"
#include "esp_err.h"
#include "esp_log.h"
#include "esp_rom_sys.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "oled.h"

#define DHT_PIN 40

static const char *TAG = "oled_dht11";
static float g_temp = NAN;
static float g_hum = NAN;
static bool g_ok = false;
static uint32_t g_reads = 0;
static uint32_t g_fails = 0;
static int64_t g_boot_us = 0;

static bool wait_level(int level, int64_t timeout_us)
{
    int64_t start = esp_timer_get_time();
    while (gpio_get_level(DHT_PIN) != level) {
        if (esp_timer_get_time() - start > timeout_us) {
            return false;
        }
    }
    return true;
}

static bool read_dht11(float *temperature, float *humidity)
{
    uint8_t data[5] = {0};
    gpio_set_direction(DHT_PIN, GPIO_MODE_OUTPUT);
    gpio_set_level(DHT_PIN, 0);
    vTaskDelay(pdMS_TO_TICKS(20));
    gpio_set_direction(DHT_PIN, GPIO_MODE_INPUT);
    gpio_set_pull_mode(DHT_PIN, GPIO_PULLUP_ONLY);
    esp_rom_delay_us(30);

    if (!wait_level(0, 1000)) return false;
    if (!wait_level(1, 1000)) return false;
    if (!wait_level(0, 1000)) return false;

    for (int i = 0; i < 40; ++i) {
        if (!wait_level(1, 1000)) return false;
        int64_t start = esp_timer_get_time();
        while (gpio_get_level(DHT_PIN) == 1) {
            if (esp_timer_get_time() - start > 100) break;
        }
        int64_t duration = esp_timer_get_time() - start;
        data[i / 8] = (uint8_t)((data[i / 8] << 1) | (duration > 50 ? 1 : 0));
        if (i < 39 && !wait_level(0, 1000)) return false;
    }

    uint8_t checksum = (uint8_t)(data[0] + data[1] + data[2] + data[3]);
    if (checksum != data[4]) return false;

    *humidity = data[0] + data[1] * 0.1f;
    if (data[2] & 0x80) {
        *temperature = -((data[2] & 0x7F) + data[3] * 0.1f);
    } else {
        *temperature = data[2] + data[3] * 0.1f;
    }
    return true;
}

static void draw_screen(void)
{
    char buf[32];
    oled_clear();
    oled_text(0, 0, "DHT11  GPIO40", 1);
    if (isnan(g_temp)) {
        oled_text(0, 12, "--.- C", 2);
    } else {
        snprintf(buf, sizeof(buf), "%.1f C", g_temp);
        oled_text(0, 12, buf, 2);
    }
    if (isnan(g_hum)) {
        oled_text(0, 34, "Humidity --.- %", 1);
    } else {
        snprintf(buf, sizeof(buf), "Humidity %.1f %%", g_hum);
        oled_text(0, 34, buf, 1);
    }
    oled_text(0, 46, g_ok ? "Read: OK" : "Read: FAILED", 1);
    snprintf(buf, sizeof(buf), "OK %lu  Fail %lu", (unsigned long)g_reads, (unsigned long)g_fails);
    oled_text(0, 56, buf, 1);
    oled_show();
}

void app_main(void)
{
    ESP_ERROR_CHECK(oled_init());

    gpio_config_t cfg = {
        .pin_bit_mask = 1ULL << DHT_PIN,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    ESP_ERROR_CHECK(gpio_config(&cfg));

    g_boot_us = esp_timer_get_time();
    vTaskDelay(pdMS_TO_TICKS(1200));
    draw_screen();
    ESP_LOGI(TAG, "DHT11 ready on GPIO%d", DHT_PIN);

    int64_t last_read = esp_timer_get_time() - 2500000;
    int64_t last_draw = 0;
    while (true) {
        int64_t now = esp_timer_get_time();
        if (now - last_read >= 2500000) {
            last_read = now;
            float t = NAN;
            float h = NAN;
            if (read_dht11(&t, &h)) {
                g_temp = t;
                g_hum = h;
                g_ok = true;
                ++g_reads;
                ESP_LOGI(TAG, "DHT11 OK: T=%.1f C H=%.1f %%", t, h);
            } else {
                g_ok = false;
                ++g_fails;
                ESP_LOGW(TAG, "DHT11 read failed (check wiring/pull-up/GPIO%d)", DHT_PIN);
            }
        }
        if (now - last_draw >= 500000) {
            last_draw = now;
            draw_screen();
        }
        vTaskDelay(pdMS_TO_TICKS(20));
    }
}
