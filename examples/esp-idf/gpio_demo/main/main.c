#include <stdio.h>
#include "esp_err.h"
#include "driver/gpio.h"

// Pin definitions
#define PIN_LED 4
#define PIN_BUTTON 5

static void gpio_outputs_init(void) {
    gpio_config_t cfg = {
        .pin_bit_mask = (1ULL << PIN_LED),
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    gpio_config(&cfg);
    gpio_set_level(PIN_LED, 0);
}

static void gpio_inputs_init(void) {
    gpio_config_t cfg = {
        .pin_bit_mask = (1ULL << PIN_BUTTON),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    gpio_config(&cfg);
}

void app_main(void) {
    printf("Starting %s\n", "gpio_demo");
    gpio_outputs_init();
    gpio_inputs_init();
}
