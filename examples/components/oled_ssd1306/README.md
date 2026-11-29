# oled_ssd1306 (shared example component)

Small ESP-IDF component for the 0.96" 128x64 I2C SSD1306 used by the OLED
examples.

- I2C0, SDA=GPIO1, SCL=GPIO2, address 0x3C, 400 kHz
- 1bpp framebuffer + `esp_lcd_panel_draw_bitmap`
- 5x7 ASCII font vendored from Adafruit-GFX (BSD)
- Exposes `oled_panel()` for LVGL/custom flush

Requires `driver` and `esp_lcd`.
