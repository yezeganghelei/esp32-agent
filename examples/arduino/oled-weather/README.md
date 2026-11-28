# oled-weather (Arduino)

Open-Meteo current weather for **Berlin, Germany** on a 0.96" I2C OLED
(ESP32-S3 16R8N, SDA=GPIO1, SCL=GPIO2, 0x3C).

- Display refresh: every **1 s**
- Weather fetch: every **10 min** (Open-Meteo data updates slowly)
- API: `https://api.open-meteo.com` (free, no API key)

## Setup

Create `secrets.h` (ignored by git) from `secrets.example.h`:

```cpp
#define WIFI_SSID "your-2.4GHz-ssid"
#define WIFI_PASS "your-password"
```

The ESP32-S3 supports **2.4 GHz Wi-Fi only**; a 5 GHz-only SSID will fail.

## Build / upload

```powershell
$fqbn = "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app,CDCOnBoot=default,USBMode=hwcdc"
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --fqbn $fqbn examples\arduino\oled-weather
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --upload --fqbn $fqbn -p COM7 examples\arduino\oled-weather
esp32-agent monitor --port COM7 --framework arduino --path examples\arduino\oled-weather
```

## Expected

```text
SSD1306 init OK at 0x3C
WiFi connected: 192.168.x.x
Weather: 26.3 C, 70 %
```

OLED:

```text
Berlin, Germany
12.3 C
Humidity 70%
Updated 12:34:56
Open-Meteo
```

Coordinates: `52.520, 13.405`; timezone: `Europe/Berlin` (CET/CEST).
TLS currently uses `setInsecure()` for a demo; production should pin a CA.

## Verified (2026-11-22, COM7)

- `SSD1306 init OK at 0x3C`
- WiFi connected: `192.168.3.231`
- Open-Meteo Berlin: `Weather: 0.7 C, 62 %`
- Display redraw interval: 1 s; weather fetch interval: 10 min.
- Screen visually confirmed: Berlin weather/temperature/humidity/updated time displayed.
