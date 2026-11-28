/*
 * 0.96" I2C OLED (128x64) Hello World for ESP32-S3 16R8N.
 * SDA=GPIO1, SCL=GPIO2, address 0x3C.
 */

#include <stdio.h>
#include <string.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/gpio.h"
#include "driver/i2c.h"
#include "esp_err.h"
#include "esp_log.h"
#include "esp_lcd_panel_io.h"
#include "esp_lcd_panel_ops.h"
#include "esp_lcd_panel_dev.h"
#include "esp_lcd_panel_ssd1306.h"

#define OLED_SDA 1
#define OLED_SCL 2
#define OLED_ADDR 0x3C
#define OLED_WIDTH 128
#define OLED_HEIGHT 64

static const char *TAG = "oled_hello";
static uint8_t framebuffer[OLED_WIDTH * OLED_HEIGHT / 8];

static const uint8_t *glyph_for(char c)
{
    static const uint8_t H[5] = {0x7F, 0x08, 0x08, 0x08, 0x7F};
    static const uint8_t e[5] = {0x38, 0x54, 0x54, 0x54, 0x18};
    static const uint8_t l[5] = {0x00, 0x41, 0x7F, 0x40, 0x00};
    static const uint8_t o[5] = {0x38, 0x44, 0x44, 0x44, 0x38};
    static const uint8_t W[5] = {0x7F, 0x20, 0x18, 0x20, 0x7F};
    static const uint8_t r[5] = {0x7C, 0x08, 0x04, 0x04, 0x08};
    static const uint8_t d[5] = {0x38, 0x44, 0x44, 0x48, 0x7F};
    static const uint8_t h[5] = {0x7F, 0x08, 0x08, 0x08, 0x07};
    static const uint8_t t[5] = {0x04, 0x3F, 0x44, 0x40, 0x20};
    static const uint8_t s[5] = {0x48, 0x54, 0x54, 0x54, 0x24};

    switch (c) {
    case 'H': return H;
    case 'e': return e;
    case 'l': return l;
    case 'o': return o;
    case 'W': return W;
    case 'r': return r;
    case 'd': return d;
    case 'h': return h;
    case 't': return t;
    case 's': return s;
    default: return NULL;
    }
}

static void draw_char(int x, int y, char c, int scale)
{
    if (c == ' ') {
        return;
    }
    const uint8_t *glyph = glyph_for(c);
    if (glyph == NULL) {
        return;
    }
    for (int col = 0; col < 5; ++col) {
        for (int row = 0; row < 7; ++row) {
            if ((glyph[col] & (1 << row)) == 0) {
                continue;
            }
            for (int dy = 0; dy < scale; ++dy) {
                for (int dx = 0; dx < scale; ++dx) {
                    int px = x + col * scale + dx;
                    int py = y + row * scale + dy;
                    if (px < 0 || px >= OLED_WIDTH || py < 0 || py >= OLED_HEIGHT) {
                        continue;
                    }
                    framebuffer[(py / 8) * OLED_WIDTH + px] |= (uint8_t)(1 << (py % 8));
                }
            }
        }
    }
}

static void draw_text(int x, int y, const char *text, int scale)
{
    int cursor = x;
    for (const char *p = text; *p != '\0'; ++p) {
        draw_char(cursor, y, *p, scale);
        cursor += 6 * scale;
    }
}

static void oled_init(void)
{
    i2c_config_t conf = {
        .mode = I2C_MODE_MASTER,
        .sda_io_num = OLED_SDA,
        .scl_io_num = OLED_SCL,
        .sda_pullup_en = GPIO_PULLUP_ENABLE,
        .scl_pullup_en = GPIO_PULLUP_ENABLE,
        .master.clk_speed = 400000,
    };
    ESP_ERROR_CHECK(i2c_param_config(I2C_NUM_0, &conf));
    ESP_ERROR_CHECK(i2c_driver_install(I2C_NUM_0, conf.mode, 0, 0, 0));

    esp_lcd_panel_io_handle_t io = NULL;
    esp_lcd_panel_io_i2c_config_t io_config = {
        .dev_addr = OLED_ADDR,
        .control_phase_bytes = 1,
        .dc_bit_offset = 6,
        .lcd_cmd_bits = 8,
        .lcd_param_bits = 8,
    };
    ESP_ERROR_CHECK(esp_lcd_new_panel_io_i2c(I2C_NUM_0, &io_config, &io));

    esp_lcd_panel_handle_t panel = NULL;
    esp_lcd_panel_ssd1306_config_t ssd1306_config = {
        .height = OLED_HEIGHT,
    };
    esp_lcd_panel_dev_config_t panel_config = {
        .reset_gpio_num = -1,
        .bits_per_pixel = 1,
        .vendor_config = &ssd1306_config,
    };
    ESP_ERROR_CHECK(esp_lcd_new_panel_ssd1306(io, &panel_config, &panel));
    ESP_ERROR_CHECK(esp_lcd_panel_reset(panel));
    ESP_ERROR_CHECK(esp_lcd_panel_init(panel));
    /* Typical 0.96" modules need both axes mirrored relative to the driver default. */
    ESP_ERROR_CHECK(esp_lcd_panel_mirror(panel, true, true));
    ESP_ERROR_CHECK(esp_lcd_panel_disp_on_off(panel, true));

    memset(framebuffer, 0, sizeof(framebuffer));
    draw_text(4, 24, "hello test", 2);
    ESP_ERROR_CHECK(esp_lcd_panel_draw_bitmap(panel, 0, 0, OLED_WIDTH, OLED_HEIGHT, framebuffer));
}

void app_main(void)
{
    ESP_LOGI(TAG, "Starting oled_hello");
    oled_init();
    ESP_LOGI(TAG, "OLED: hello test");

    while (true) {
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}
