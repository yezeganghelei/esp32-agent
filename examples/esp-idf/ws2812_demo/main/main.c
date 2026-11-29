#include <stdio.h>
#include "esp_err.h"
#include "driver/gpio.h"
#include "led_strip.h"
#include "driver/rmt_types.h"

// Pin definitions
#define PIN_WS2812_DATA 48

static void ws2812_init(void) {
    led_strip_config_t strip_config = {
        .strip_gpio_num = PIN_WS2812_DATA,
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
    led_strip_handle_t strip = NULL;
    ESP_ERROR_CHECK(led_strip_new_rmt_device(&strip_config, &rmt_config, &strip));
    ESP_ERROR_CHECK(led_strip_clear(strip));
    ESP_ERROR_CHECK(led_strip_set_pixel(strip, 0, 0, 255, 0));
    ESP_ERROR_CHECK(led_strip_refresh(strip));
}

void app_main(void) {
    printf("Starting %s\n", "ws2812_demo");
    ws2812_init();
}
