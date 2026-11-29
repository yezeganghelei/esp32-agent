#pragma once

#include "esp_err.h"
#include "esp_lcd_panel_ops.h"

#ifdef __cplusplus
extern "C" {
#endif

/** Initialize the on-board 128x64 SSD1306 on I2C0 (SDA=GPIO1, SCL=GPIO2, 0x3C). */
esp_err_t oled_init(void);

/** Clear the internal 1bpp framebuffer (does not push to the panel). */
void oled_clear(void);

/** Draw ASCII text into the framebuffer using the 5x7 font. */
void oled_text(int x, int y, const char *text, int scale);

/** Push the 1024-byte framebuffer to the SSD1306. */
void oled_show(void);

/** Underlying esp_lcd panel handle (for LVGL or custom drawing). */
esp_lcd_panel_handle_t oled_panel(void);

#ifdef __cplusplus
}
#endif
