#include <stdio.h>
#include "esp_err.h"
#include "driver/gpio.h"
#include "driver/i2c.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

// Pin definitions
#define PIN_MPU6050_SDA 8
#define PIN_MPU6050_SCL 9

static int s_mpu6050_ready = 0;

static esp_err_t mpu6050_write_reg(uint8_t reg, uint8_t value) {
    i2c_cmd_handle_t cmd = i2c_cmd_link_create();
    i2c_master_start(cmd);
    i2c_master_write_byte(cmd, (0x68 << 1) | I2C_MASTER_WRITE, true);
    i2c_master_write_byte(cmd, reg, true);
    i2c_master_write_byte(cmd, value, true);
    i2c_master_stop(cmd);
    esp_err_t err = i2c_master_cmd_begin(I2C_NUM_0, cmd, pdMS_TO_TICKS(100));
    i2c_cmd_link_delete(cmd);
    return err;
}

static void mpu6050_init(void) {
    i2c_config_t conf = {
        .mode = I2C_MODE_MASTER,
        .sda_io_num = PIN_MPU6050_SDA,
        .scl_io_num = PIN_MPU6050_SCL,
        .sda_pullup_en = GPIO_PULLUP_ENABLE,
        .scl_pullup_en = GPIO_PULLUP_ENABLE,
        .master.clk_speed = 400000,
    };
    ESP_ERROR_CHECK(i2c_param_config(I2C_NUM_0, &conf));
    ESP_ERROR_CHECK(i2c_driver_install(I2C_NUM_0, conf.mode, 0, 0, 0));
    esp_err_t err = mpu6050_write_reg(0x6B, 0x00);  // wake up
    if (err != ESP_OK) {
        printf("MPU6050 not found: %s\n", esp_err_to_name(err));
        return;
    }
    err = mpu6050_write_reg(0x1C, 0x00);  // accelerometer +/-2g
    if (err != ESP_OK) {
        printf("MPU6050 init failed: %s\n", esp_err_to_name(err));
        return;
    }
    err = mpu6050_write_reg(0x1B, 0x00);  // gyroscope +/-250 dps
    if (err != ESP_OK) {
        printf("MPU6050 init failed: %s\n", esp_err_to_name(err));
        return;
    }
    s_mpu6050_ready = 1;
}

void app_main(void) {
    printf("Starting %s\n", "mpu6050_demo");
    mpu6050_init();
    if (s_mpu6050_ready) {
        uint8_t data[14];
        i2c_cmd_handle_t cmd = i2c_cmd_link_create();
        i2c_master_start(cmd);
        i2c_master_write_byte(cmd, (0x68 << 1) | I2C_MASTER_WRITE, true);
        i2c_master_write_byte(cmd, 0x3B, true);
        i2c_master_write_byte(cmd, (0x68 << 1) | I2C_MASTER_READ, true);
        i2c_master_read(cmd, data, sizeof(data), I2C_MASTER_LAST_NACK);
        i2c_master_stop(cmd);
        esp_err_t err = i2c_master_cmd_begin(I2C_NUM_0, cmd, pdMS_TO_TICKS(100));
        i2c_cmd_link_delete(cmd);
        if (err == ESP_OK) {
            int16_t ax = (int16_t)((data[0] << 8) | data[1]);
            int16_t ay = (int16_t)((data[2] << 8) | data[3]);
            int16_t az = (int16_t)((data[4] << 8) | data[5]);
            printf("MPU6050 ax=%.2f ay=%.2f az=%.2f\n",
                   ax / 16384.0f, ay / 16384.0f, az / 16384.0f);
        }
    }
    vTaskDelay(pdMS_TO_TICKS(500));
}
