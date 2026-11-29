#include <stdio.h>
#include "esp_err.h"
#include "driver/gpio.h"
#include "esp_adc/adc_oneshot.h"

// Pin definitions
#define PIN_ADC 1

static void adc_init(void) {
    adc_oneshot_chan_cfg_t chan_cfg = {
        .atten = ADC_ATTEN_DB_12,
        .bitwidth = ADC_BITWIDTH_12,
    };
    adc_oneshot_unit_handle_t unit1 = NULL;
    adc_oneshot_unit_init_cfg_t unit1_cfg = { .unit_id = ADC_UNIT_1 };
    adc_oneshot_new_unit(&unit1_cfg, &unit1);
    // GPIO1: ADC_UNIT_1 channel 0
    adc_oneshot_config_channel(unit1, ADC_CHANNEL_0, &chan_cfg);
}

void app_main(void) {
    printf("Starting %s\n", "adc_demo");
    adc_init();
}
