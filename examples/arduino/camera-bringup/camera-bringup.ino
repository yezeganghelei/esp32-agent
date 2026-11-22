/*
 * ESP32-S3 camera bring-up (Arduino-ESP32).
 * OV2640 on the ESP32-S3 camera board: SCCB probe, init, sensor ID, 5 frames.
 */

#include <Arduino.h>
#include <Wire.h>
#include "esp_camera.h"

#define PIN_PWDN -1
#define PIN_RESET -1
#define PIN_XCLK 15
#define PIN_SIOD 4
#define PIN_SIOC 5
#define PIN_D7 16
#define PIN_D6 17
#define PIN_D5 18
#define PIN_D4 12
#define PIN_D3 10
#define PIN_D2 8
#define PIN_D1 9
#define PIN_D0 11
#define PIN_VSYNC 6
#define PIN_HREF 7
#define PIN_PCLK 13

static void sccb_probe() {
    Wire.begin(PIN_SIOD, PIN_SIOC);
    Wire.setClock(100000);
    const uint8_t addrs[] = {0x21, 0x30, 0x3C};
    for (uint8_t addr : addrs) {
        Wire.beginTransmission(addr);
        Wire.write(0x0A);
        uint8_t err = Wire.endTransmission(false);
        uint8_t pid = 0;
        if (err == 0 && Wire.requestFrom(addr, (uint8_t)1) == 1) {
            pid = Wire.read();
        }
        Serial.printf("I camera: sccb probe 0x%02X reg0x0A: err=%u pid=0x%02X\n",
                      addr, err, pid);
    }
    Wire.end();
    delay(100);
}

void setup() {
    Serial.begin(115200);
    delay(1000);

    Serial.println();
    Serial.println("camera bring-up (Arduino-ESP32)");
    sccb_probe();

    camera_config_t config = {};
    config.ledc_channel = LEDC_CHANNEL_0;
    config.ledc_timer = LEDC_TIMER_0;
    config.pin_pwdn = PIN_PWDN;
    config.pin_reset = PIN_RESET;
    config.pin_xclk = PIN_XCLK;
    config.pin_sccb_sda = PIN_SIOD;
    config.pin_sccb_scl = PIN_SIOC;
    config.pin_d7 = PIN_D7;
    config.pin_d6 = PIN_D6;
    config.pin_d5 = PIN_D5;
    config.pin_d4 = PIN_D4;
    config.pin_d3 = PIN_D3;
    config.pin_d2 = PIN_D2;
    config.pin_d1 = PIN_D1;
    config.pin_d0 = PIN_D0;
    config.pin_vsync = PIN_VSYNC;
    config.pin_href = PIN_HREF;
    config.pin_pclk = PIN_PCLK;
    config.xclk_freq_hz = 20000000;
    config.pixel_format = PIXFORMAT_JPEG;
    config.frame_size = FRAMESIZE_QVGA;
    config.jpeg_quality = 12;
    config.fb_count = 1;
    config.fb_location = CAMERA_FB_IN_PSRAM;
    config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;

    esp_err_t err = esp_camera_init(&config);
    if (err != ESP_OK) {
        Serial.printf("camera init failed: 0x%x\n", err);
        return;
    }

    sensor_t *sensor = esp_camera_sensor_get();
    Serial.printf("I camera: sensor: PID=0x%02X VER=0x%02X MIDH=0x%02X MIDL=0x%02X\n",
                  sensor->id.PID, sensor->id.VER, sensor->id.MIDH, sensor->id.MIDL);

    for (int i = 0; i < 5; ++i) {
        camera_fb_t *fb = esp_camera_fb_get();
        if (fb == nullptr) {
            Serial.printf("I camera: frame %d: capture failed\n", i);
        } else {
            Serial.printf("I camera: frame %d: %ux%u len=%u bytes fmt=%d\n",
                          i, fb->width, fb->height, (unsigned)fb->len, (int)fb->format);
            esp_camera_fb_return(fb);
        }
        delay(1000);
    }
    Serial.println("I camera: camera bring-up OK");
}

void loop() {
    delay(1000);
}
