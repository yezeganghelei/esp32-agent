#include <stdio.h>
#include "esp_err.h"
#include "driver/gpio.h"
#include <string.h>
#include "bmp280.h"
#include "i2cdev.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

// Pin definitions
#define PIN_BMP280_SDA 8
#define PIN_BMP280_SCL 9

static bmp280_t s_bmp280;
static int s_bmp280_ready = 0;

static void bmp280_sensor_init(void) {
    ESP_ERROR_CHECK(i2cdev_init());
    bmp280_params_t params;
    bmp280_init_default_params(&params);
    memset(&s_bmp280, 0, sizeof(s_bmp280));
    esp_err_t err = bmp280_init_desc(&s_bmp280, 0x76, I2C_NUM_0, PIN_BMP280_SDA, PIN_BMP280_SCL);
    if (err != ESP_OK) {
        printf("BMP280 bus init failed: %s\n", esp_err_to_name(err));
        return;
    }
    err = bmp280_init(&s_bmp280, &params);
    if (err != ESP_OK) {
        printf("BMP280 init failed (sensor not found?): %s\n", esp_err_to_name(err));
        return;
    }
    s_bmp280_ready = 1;
}

void app_main(void) {
    printf("Starting %s\n", "bmp280_demo");
    bmp280_sensor_init();
    if (s_bmp280_ready) {
        float bmp_t = 0, bmp_p = 0;
        if (bmp280_read_float(&s_bmp280, &bmp_t, &bmp_p, NULL) == ESP_OK) {
            printf("BMP280 T=%.2f C P=%.2f Pa\n", bmp_t, bmp_p);
        }
    }
    vTaskDelay(pdMS_TO_TICKS(2000));
}
