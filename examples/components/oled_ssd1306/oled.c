#include "oled.h"
#include "font5x7.h"

#include <string.h>

#include "driver/gpio.h"
#include "driver/i2c.h"
#include "esp_lcd_panel_dev.h"
#include "esp_lcd_panel_io.h"
#include "esp_lcd_panel_ssd1306.h"
#include "esp_check.h"\n#include "esp_log.h"

#define OLED_WIDTH 128
#define OLED_HEIGHT 64
#define OLED_SDA 1
#define OLED_SCL 2
#define OLED_ADDR 0x3C

static const char *TAG = "oled_ssd1306";
static uint8_t s_framebuffer[OLED_WIDTH * OLED_HEIGHT / 8];
static esp_lcd_panel_handle_t s_panel = NULL;

esp_err_t oled_init(void)
{
    i2c_config_t conf = {
        .mode = I2C_MODE_MASTER,
        .sda_io_num = OLED_SDA,
        .scl_io_num = OLED_SCL,
        .sda_pullup_en = GPIO_PULLUP_ENABLE,
        .scl_pullup_en = GPIO_PULLUP_ENABLE,
        .master.clk_speed = 400000,
    };
    ESP_RETURN_ON_ERROR(i2c_param_config(I2C_NUM_0, &conf), TAG, "i2c_param_config");
    ESP_RETURN_ON_ERROR(i2c_driver_install(I2C_NUM_0, conf.mode, 0, 0, 0), TAG, "i2c_driver_install");

    esp_lcd_panel_io_handle_t io = NULL;
    esp_lcd_panel_io_i2c_config_t io_config = {
        .dev_addr = OLED_ADDR,
        .control_phase_bytes = 1,
        .dc_bit_offset = 6,
        .lcd_cmd_bits = 8,
        .lcd_param_bits = 8,
    };
    ESP_RETURN_ON_ERROR(esp_lcd_new_panel_io_i2c(I2C_NUM_0, &io_config, &io), TAG, "panel_io");

    esp_lcd_panel_ssd1306_config_t ssd1306_config = {
        .height = OLED_HEIGHT,
    };
    esp_lcd_panel_dev_config_t panel_config = {
        .reset_gpio_num = -1,
        .bits_per_pixel = 1,
        .vendor_config = &ssd1306_config,
    };
    ESP_RETURN_ON_ERROR(esp_lcd_new_panel_ssd1306(io, &panel_config, &s_panel), TAG, "panel");
    ESP_RETURN_ON_ERROR(esp_lcd_panel_reset(s_panel), TAG, "reset");
    ESP_RETURN_ON_ERROR(esp_lcd_panel_init(s_panel), TAG, "init");
    ESP_RETURN_ON_ERROR(esp_lcd_panel_mirror(s_panel, true, true), TAG, "mirror");
    ESP_RETURN_ON_ERROR(esp_lcd_panel_disp_on_off(s_panel, true), TAG, "disp_on");

    oled_clear();
    oled_show();
    ESP_LOGI(TAG, "SSD1306 128x64 ready on I2C0 (SDA=%d SCL=%d addr=0x%02X)",
             OLED_SDA, OLED_SCL, OLED_ADDR);
    return ESP_OK;
}

void oled_clear(void)
{
    memset(s_framebuffer, 0, sizeof(s_framebuffer));
}

void oled_text(int x, int y, const char *text, int scale)
{
    if (scale < 1) {
        scale = 1;
    }
    int cursor_x = x;
    int cursor_y = y;
    for (const char *p = text; p != NULL && *p != '\0'; ++p) {
        unsigned char c = (unsigned char)*p;
        if (c == '\n') {
            cursor_x = x;
            cursor_y += 8 * scale;
            continue;
        }
        if (c < 32 || c > 126) {
            c = '?';
        }
        for (int col = 0; col < 5; ++col) {
            uint8_t bits = font5x7[c * 5 + col];
            for (int row = 0; row < 8; ++row) {
                if ((bits & (1 << row)) == 0) {
                    continue;
                }
                for (int dy = 0; dy < scale; ++dy) {
                    for (int dx = 0; dx < scale; ++dx) {
                        int px = cursor_x + col * scale + dx;
                        int py = cursor_y + row * scale + dy;
                        if (px < 0 || px >= OLED_WIDTH || py < 0 || py >= OLED_HEIGHT) {
                            continue;
                        }
                        s_framebuffer[(py / 8) * OLED_WIDTH + px] |=
                            (uint8_t)(1 << (py % 8));
                    }
                }
            }
        }
        cursor_x += 6 * scale;
    }
}

void oled_show(void)
{
    if (s_panel != NULL) {
        esp_lcd_panel_draw_bitmap(s_panel, 0, 0, OLED_WIDTH, OLED_HEIGHT, s_framebuffer);
    }
}

esp_lcd_panel_handle_t oled_panel(void)
{
    return s_panel;
}

