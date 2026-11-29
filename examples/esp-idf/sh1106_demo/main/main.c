#include <stdio.h>
#include "esp_err.h"
#include "driver/gpio.h"
#include "driver/i2c.h"
#include "esp_lcd_panel_io.h"
#include "esp_lcd_panel_ops.h"
#include "esp_lcd_panel_dev.h"
#include "esp_lcd_panel_ssd1306.h"

// Pin definitions
#define PIN_SH1106_SDA 8
#define PIN_SH1106_SCL 9

/* SH1106: SSD1306-compatible driver + 2-column gap */
static void sh1106_init(void) {
    i2c_config_t conf = {
        .mode = I2C_MODE_MASTER,
        .sda_io_num = PIN_SH1106_SDA,
        .scl_io_num = PIN_SH1106_SCL,
        .sda_pullup_en = GPIO_PULLUP_ENABLE,
        .scl_pullup_en = GPIO_PULLUP_ENABLE,
        .master.clk_speed = 400000,
    };
    ESP_ERROR_CHECK(i2c_param_config(I2C_NUM_0, &conf));
    ESP_ERROR_CHECK(i2c_driver_install(I2C_NUM_0, conf.mode, 0, 0, 0));

    esp_lcd_panel_io_handle_t io = NULL;
    esp_lcd_panel_io_i2c_config_t io_config = {
        .dev_addr = 0x3C,
        .control_phase_bytes = 1,
        .dc_bit_offset = 6,
        .lcd_cmd_bits = 8,
        .lcd_param_bits = 8,
    };
    ESP_ERROR_CHECK(esp_lcd_new_panel_io_i2c(I2C_NUM_0, &io_config, &io));

    esp_lcd_panel_handle_t panel = NULL;
    esp_lcd_panel_ssd1306_config_t ssd1306_config = { .height = 64 };
    esp_lcd_panel_dev_config_t panel_config = {
        .reset_gpio_num = -1,
        .bits_per_pixel = 1,
        .vendor_config = &ssd1306_config,
    };
    ESP_ERROR_CHECK(esp_lcd_new_panel_ssd1306(io, &panel_config, &panel));
    ESP_ERROR_CHECK(esp_lcd_panel_reset(panel));
    esp_err_t err = esp_lcd_panel_init(panel);
    if (err != ESP_OK) {
        printf("SH1106 init failed: %s\n", esp_err_to_name(err));
        return;
    }
    err = esp_lcd_panel_set_gap(panel, 2, 0);
    if (err != ESP_OK) {
        printf("SH1106 set_gap failed: %s\n", esp_err_to_name(err));
    }
    err = esp_lcd_panel_disp_on_off(panel, true);
    if (err != ESP_OK) {
        printf("SH1106 display on failed: %s\n", esp_err_to_name(err));
    }
}

void app_main(void) {
    printf("Starting %s\n", "sh1106_demo");
    sh1106_init();
}
