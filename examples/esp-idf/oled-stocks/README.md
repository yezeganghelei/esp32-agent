# oled-stocks (ESP-IDF)

Eastmoney global indices + 0.96" I2C OLED (SDA=GPIO1, SCL=GPIO2, 0x3C),
ESP32-S3 16R8N. Shared components: `oled_ssd1306`, `wifi_http`.

- US: SPX / DJIA / NDX
- DE: DAX
- CN: SSE / SZSE
- Display 1 s; fetch 5 s; page rotate 5 s

## Setup

`main/secrets.h` (ignored) contains local Wi-Fi credentials.

## Build / flash / test

```powershell
docker run --rm -v "${PWD}\examples\esp-idf\oled-stocks:/project" -w /project `
  espressif/idf:release-v5.3 idf.py set-target esp32s3 build
esp32-agent flash examples\esp-idf\oled-stocks --framework espidf --port COM7 --yes
esp32-agent monitor --port COM7 --framework espidf --path examples\esp-idf\oled-stocks
```

OLED page 1: US MARKETS; page 2: DE / CN MARKETS.

## Verified (2026-11-22, COM7)

- Wi-Fi connected: `192.168.3.231`
- `SPX=7297.5 DJIA=50774.9 NDX=24129.5 DAX=25441.2 SSE=3606.5 SZSE=10814.0`
- Fetch repeated every 5 s; screen visual confirmation pending.
