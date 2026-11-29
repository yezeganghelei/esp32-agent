#include <stdio.h>
#include "esp_err.h"
#include "driver/gpio.h"
#include "driver/i2c.h"

// Pin definitions
#define PIN_SDA 8
#define PIN_SCL 9

static esp_err_t i2c_init(void) {
    i2c_config_t conf = {
        .mode = I2C_MODE_MASTER,
        .sda_io_num = PIN_SDA,
        .scl_io_num = PIN_SCL,
        .sda_pullup_en = GPIO_PULLUP_ENABLE,
        .scl_pullup_en = GPIO_PULLUP_ENABLE,
        .master.clk_speed = 400000,
    };
    ESP_ERROR_CHECK(i2c_param_config(I2C_NUM_0, &conf));
    return i2c_driver_install(I2C_NUM_0, conf.mode, 0, 0, 0);
}

void app_main(void) {
    printf("Starting %s\n", "i2c_demo");
    ESP_ERROR_CHECK(i2c_init());
}
