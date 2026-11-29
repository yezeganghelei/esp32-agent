# oled-weather (ESP-IDF)

Open-Meteo Berlin weather + 0.96" I2C OLED (SDA=GPIO1, SCL=GPIO2, 0x3C),
ESP32-S3 16R8N. Shared components: `oled_ssd1306`, `wifi_http`.

- Display refresh: 1 s
- Weather fetch: 10 min
- Timezone: Europe/Berlin

## Setup

`main/secrets.h` (ignored) is created with local Wi-Fi credentials:
```cpp
#define WIFI_SSID "your-2.4GHz-ssid"
#define WIFI_PASS "your-password"
```

## Build / flash / test

```powershell
docker run --rm -v "${PWD}\examples\esp-idf\oled-weather:/project" -w /project `
  espressif/idf:release-v5.3 idf.py set-target esp32s3 build
esp32-agent flash examples\esp-idf\oled-weather --framework espidf --port COM7 --yes
esp32-agent monitor --port COM7 --framework espidf --path examples\esp-idf\oled-weather
```

Expected:
```text
oled_ssd1306: SSD1306 128x64 ready ...
wifi_http: Wi-Fi connected ...
oled_weather: Weather: 12.3 C, 70 %
```
OLED shows `Berlin, Germany`, temperature, humidity, updated time and source.

## Verified (2026-11-22, COM7)

- Wi-Fi connected: `192.168.3.231`
- Open-Meteo: `Weather: -2.3 C, 67 %`
- Screen visual confirmation pending.
