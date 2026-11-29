# lvgl-weather (ESP-IDF)

German weather (Berlin) with an **LVGL** UI and a weather icon on a 0.96"
128x64 I2C SSD1306 (SDA=GPIO1, SCL=GPIO2, 0x3C), ESP32-S3 16R8N.

- Data: Open-Meteo (temperature, humidity, weather_code)
- LVGL 8.3, color depth 8 thresholded to 1bpp
- Icon: sun (clear) / cloud / rain
- Display clock every 1 s; weather fetch every 10 min
- Shared components: `oled_ssd1306`, `wifi_http`

## Setup

`main/secrets.h` (ignored) contains local Wi-Fi credentials.

## Build / flash / test

```powershell
docker run --rm -v "${PWD}\examples\esp-idf\lvgl-weather:/project" -w /project `
  espressif/idf:release-v5.3 idf.py set-target esp32s3 build
esp32-agent flash examples\esp-idf\lvgl-weather --framework espidf --port COM7 --yes
esp32-agent monitor --port COM7 --framework espidf --path examples\esp-idf\lvgl-weather
```

OLED: `Berlin`, large temperature, humidity, updated time and a sun/cloud/rain
icon (top-right). The panel is monochrome; complex LVGL graphics are not
recommended.
