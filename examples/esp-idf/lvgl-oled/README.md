# lvgl-oled (ESP-IDF)

LVGL 8.3 on a 0.96" 128x64 I2C SSD1306 (SDA=GPIO1, SCL=GPIO2, 0x3C),
ESP32-S3 16R8N.

- Shared `oled_ssd1306` panel + custom 1bpp flush
- LVGL color depth 8 (greyscale buffer), thresholded to 1bpp
- UI: title, counter, progress bar
- No touch (0.96" display only)

## Build / flash / test

```powershell
docker run --rm -v "${PWD}\examples\esp-idf\lvgl-oled:/project" -w /project `
  espressif/idf:release-v5.3 idf.py set-target esp32s3 build
esp32-agent flash examples\esp-idf\lvgl-oled --framework espidf --port COM7 --yes
esp32-agent monitor --port COM7 --framework espidf --path examples\esp-idf\lvgl-oled
```

Expected: OLED shows `LVGL OLED`, a counting label and a bar; serial
`lvgl_oled: LVGL UI started on 128x64 SSD1306`.

LVGL is monochrome on this panel; avoid images/anti-aliased complex UI.

## Verified (2026-11-22, COM7)

- `SSD1306 128x64 ready ...`
- `LVGL UI started on 128x64 SSD1306`
- Runtime stable for the test window; screen visual confirmation pending.
- Uses LVGL 8.3.x from the component registry (`lv_conf.h`, color depth 8,
  thresholded to 1bpp).
