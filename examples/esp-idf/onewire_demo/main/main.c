#include <stdio.h>
#include "esp_err.h"
#include "driver/gpio.h"

// Pin definitions
#define PIN_ONEWIRE 7

static void onewire_init(void) {
    gpio_config_t cfg = {
        .pin_bit_mask = (1ULL << PIN_ONEWIRE),
        .mode = GPIO_MODE_INPUT_OUTPUT_OD,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    gpio_config(&cfg);
    // Use a 1-Wire component for the bus protocol.
}

void app_main(void) {
    printf("Starting %s\n", "onewire_demo");
    onewire_init();
}
