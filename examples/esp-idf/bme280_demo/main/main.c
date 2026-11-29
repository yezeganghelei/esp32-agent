#include <stdio.h>
#include "esp_err.h"
#include "driver/gpio.h"
#include "i2c_bus.h"
#include "bme280.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

// Pin definitions
#define PIN_BME280_SDA 8
#define PIN_BME280_SCL 9

static bme280_handle_t s_bme280 = NULL;
static int s_bme280_ready = 0;

static void bme280_init(void) {
    i2c_config_t conf = {
        .mode = I2C_MODE_MASTER,
        .sda_io_num = PIN_BME280_SDA,
        .scl_io_num = PIN_BME280_SCL,
        .sda_pullup_en = GPIO_PULLUP_ENABLE,
        .scl_pullup_en = GPIO_PULLUP_ENABLE,
        .master.clk_speed = 400000,
    };
    i2c_bus_handle_t bus = i2c_bus_create(I2C_NUM_0, &conf);
    if (!bus) {
        printf("BME280 i2c bus init failed\n");
        return;
    }
    s_bme280 = bme280_create(bus, 0x76);
    if (!s_bme280) {
        printf("BME280 not found\n");
        return;
    }
    esp_err_t err = bme280_default_init(s_bme280);
    if (err != ESP_OK) {
        printf("BME280 init failed: %s\n", esp_err_to_name(err));
        return;
    }
    s_bme280_ready = 1;
}

void app_main(void) {
    printf("Starting %s\n", "bme280_demo");
    bme280_init();
    if (s_bme280_ready) {
        float t, p, h;
        bme280_read_temperature(s_bme280, &t);
        bme280_read_pressure(s_bme280, &p);
        bme280_read_humidity(s_bme280, &h);
        printf("BME280 T=%.2f C H=%.2f %% P=%.2f hPa\n", t, h, p / 100.0f);
    }
    vTaskDelay(pdMS_TO_TICKS(2000));
}
