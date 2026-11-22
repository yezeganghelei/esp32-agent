/*
 * ESP32-S3 camera bring-up.
 *
 * Initializes the on-board DVP camera (ESP32-S3-EYE compatible wiring), prints
 * the sensor id and captures a few JPEG frames to prove the camera works.
 *
 * Pin map from the board profile (esp32s3-camera-coreboard-v1.0).
 */

#include <inttypes.h>
#include <stdio.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "esp_camera.h"
#include "driver/ledc.h"
#include "driver/i2c.h"

static const char *TAG = "camera";

#define CAM_PIN_PWDN  -1
#define CAM_PIN_RESET -1
#define CAM_PIN_XCLK  15
#define CAM_PIN_SIOD  4
#define CAM_PIN_SIOC  5

#define CAM_PIN_D7 16
#define CAM_PIN_D6 17
#define CAM_PIN_D5 18
#define CAM_PIN_D4 12
#define CAM_PIN_D3 10
#define CAM_PIN_D2 8
#define CAM_PIN_D1 9
#define CAM_PIN_D0 11

#define CAM_PIN_VSYNC 6
#define CAM_PIN_HREF  7
#define CAM_PIN_PCLK  13

static const char *sensor_name(uint8_t pid)
{
    switch (pid) {
    case 0x26:
        return "OV2640";
    case 0x21:
        return "OV7670";
    case 0x77:
        return "OV7725";
    default:
        return "unknown";
    }
}

static void sccb_probe(void)
{
    ledc_timer_config_t timer = {
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .duty_resolution = LEDC_TIMER_1_BIT,
        .timer_num = LEDC_TIMER_1,
        .freq_hz = 20000000,
        .clk_cfg = LEDC_AUTO_CLK,
    };
    ledc_timer_config(&timer);
    ledc_channel_config_t channel = {
        .gpio_num = CAM_PIN_XCLK,
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .channel = LEDC_CHANNEL_1,
        .timer_sel = LEDC_TIMER_1,
        .duty = 1,
        .hpoint = 0,
    };
    ledc_channel_config(&channel);

    i2c_config_t conf = {
        .mode = I2C_MODE_MASTER,
        .sda_io_num = CAM_PIN_SIOD,
        .scl_io_num = CAM_PIN_SIOC,
        .sda_pullup_en = GPIO_PULLUP_ENABLE,
        .scl_pullup_en = GPIO_PULLUP_ENABLE,
        .master.clk_speed = 100000,
    };
    if (i2c_param_config(I2C_NUM_0, &conf) == ESP_OK &&
        i2c_driver_install(I2C_NUM_0, I2C_MODE_MASTER, 0, 0, 0) == ESP_OK) {
        const uint8_t addrs[] = {0x21, 0x30, 0x3C};
        for (int i = 0; i < 3; i++) {
            uint8_t reg = 0x0A;
            uint8_t pid = 0;
            esp_err_t res = i2c_master_write_read_device(
                I2C_NUM_0, addrs[i], &reg, 1, &pid, 1, pdMS_TO_TICKS(100));
            ESP_LOGI(TAG, "sccb probe 0x%02x reg0x0A: %s pid=0x%02x",
                     addrs[i], esp_err_to_name(res), pid);
        }
        i2c_driver_delete(I2C_NUM_0);
    }
    ledc_stop(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_1, 0);
}

void app_main(void)
{
    camera_config_t config = {
        .pin_pwdn = CAM_PIN_PWDN,
        .pin_reset = CAM_PIN_RESET,
        .pin_xclk = CAM_PIN_XCLK,
        .pin_sccb_sda = CAM_PIN_SIOD,
        .pin_sccb_scl = CAM_PIN_SIOC,
        .pin_d7 = CAM_PIN_D7,
        .pin_d6 = CAM_PIN_D6,
        .pin_d5 = CAM_PIN_D5,
        .pin_d4 = CAM_PIN_D4,
        .pin_d3 = CAM_PIN_D3,
        .pin_d2 = CAM_PIN_D2,
        .pin_d1 = CAM_PIN_D1,
        .pin_d0 = CAM_PIN_D0,
        .pin_vsync = CAM_PIN_VSYNC,
        .pin_href = CAM_PIN_HREF,
        .pin_pclk = CAM_PIN_PCLK,
        .xclk_freq_hz = 20000000,
        .ledc_timer = LEDC_TIMER_0,
        .ledc_channel = LEDC_CHANNEL_0,
        .pixel_format = PIXFORMAT_JPEG,
        .frame_size = FRAMESIZE_QVGA,
        .jpeg_quality = 12,
        .fb_count = 1,
        .fb_location = CAMERA_FB_IN_PSRAM,
        .grab_mode = CAMERA_GRAB_WHEN_EMPTY,
    };

    sccb_probe();

    ESP_LOGI(TAG, "initializing camera (XCLK=%d MHz, QVGA JPEG)", CAM_PIN_XCLK);
    esp_err_t err = esp_camera_init(&config);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "esp_camera_init failed: 0x%x", err);
        return;
    }

    sensor_t *sensor = esp_camera_sensor_get();
    if (sensor != NULL) {
        ESP_LOGI(TAG, "sensor: %s PID=0x%02x VER=0x%02x MIDH=0x%02x MIDL=0x%02x",
                 sensor_name(sensor->id.PID), sensor->id.PID, sensor->id.VER,
                 sensor->id.MIDH, sensor->id.MIDL);
    }

    for (int i = 0; i < 5; i++) {
        camera_fb_t *fb = esp_camera_fb_get();
        if (fb == NULL) {
            ESP_LOGE(TAG, "frame %d: capture failed", i);
            vTaskDelay(pdMS_TO_TICKS(1000));
            continue;
        }
        ESP_LOGI(TAG, "frame %d: %ux%u len=%u bytes fmt=%d",
                 i, (unsigned)fb->width, (unsigned)fb->height,
                 (unsigned)fb->len, (int)fb->format);
        esp_camera_fb_return(fb);
        vTaskDelay(pdMS_TO_TICKS(1000));
    }

    ESP_LOGI(TAG, "camera bring-up OK");
}
