#include <stdio.h>
#include "esp_err.h"
#include "driver/gpio.h"
#include "driver/touch_sensor.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

// Pin definitions

static void touch_init(void) {
    touch_pad_config((touch_pad_t)4);
    touch_pad_config((touch_pad_t)5);
    touch_pad_config((touch_pad_t)6);
    touch_pad_fsm_start();
}

static void touch_read_test(void) {
    for (int i = 0; i < 5; i++) {
        uint32_t raw_4 = 0;
        touch_pad_read_raw_data((touch_pad_t)4, &raw_4);
        printf("touch CH4 raw=%lu\n", (unsigned long)raw_4);
        uint32_t raw_5 = 0;
        touch_pad_read_raw_data((touch_pad_t)5, &raw_5);
        printf("touch CH5 raw=%lu\n", (unsigned long)raw_5);
        uint32_t raw_6 = 0;
        touch_pad_read_raw_data((touch_pad_t)6, &raw_6);
        printf("touch CH6 raw=%lu\n", (unsigned long)raw_6);
        vTaskDelay(pdMS_TO_TICKS(500));
    }
}

void app_main(void) {
    printf("Starting %s\n", "touch_demo");
    touch_init();
    touch_read_test();
}
