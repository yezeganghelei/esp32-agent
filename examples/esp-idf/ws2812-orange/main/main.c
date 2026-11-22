/*
 * ESP32-S3 DevKitC-1 on-board WS2812 on GPIO48.
 * Sets the single RGB LED to orange and keeps it there.
 */

#include <stdio.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_err.h"
#include "esp_log.h"
#include "led_strip.h"

#define WS2812_GPIO 48
#define ORANGE_R 255
#define ORANGE_G 165
#define ORANGE_B 0

static const char *TAG = "ws2812_orange";
static led_strip_handle_t s_strip;

void app_main(void)
{
    led_strip_config_t strip_config = {
        .strip_gpio_num = WS2812_GPIO,
        .max_leds = 1,
        .led_pixel_format = LED_PIXEL_FORMAT_GRB,
        .led_model = LED_MODEL_WS2812,
        .flags.invert_out = false,
    };
    led_strip_rmt_config_t rmt_config = {
        .clk_src = RMT_CLK_SRC_DEFAULT,
        .resolution_hz = 10 * 1000 * 1000,
        .mem_block_symbols = 64,
        .flags.with_dma = false,
    };

    ESP_ERROR_CHECK(led_strip_new_rmt_device(&strip_config, &rmt_config, &s_strip));
    ESP_ERROR_CHECK(led_strip_clear(s_strip));
    ESP_ERROR_CHECK(led_strip_set_pixel(s_strip, 0, ORANGE_R, ORANGE_G, ORANGE_B));
    ESP_ERROR_CHECK(led_strip_refresh(s_strip));

    ESP_LOGI(TAG, "GPIO%d WS2812 set to orange RGB(%d,%d,%d)",
             WS2812_GPIO, ORANGE_R, ORANGE_G, ORANGE_B);

    uint32_t seconds = 0;
    while (1) {
        ESP_LOGI(TAG, "LED=orange RGB(%d,%d,%d) uptime=%us",
                 ORANGE_R, ORANGE_G, ORANGE_B, (unsigned)seconds);
        seconds += 2;
        vTaskDelay(pdMS_TO_TICKS(2000));
    }
}
