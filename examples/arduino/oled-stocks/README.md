# oled-stocks (Arduino)

Global stock indices on a 0.96" I2C OLED (ESP32-S3 16R8N, SDA=GPIO1,
SCL=GPIO2, 0x3C).

- US: S&P 500 (`SPX`), Dow (`DJIA`), Nasdaq 100 (`NDX`)
- Germany: DAX (`DAX`)
- China: Shanghai Composite (`SSE`), Shenzhen Component (`SZSE`)
- Data: Eastmoney global index quote API
- Display refresh: **1 s**
- Network fetch: **5 s**
- Page rotation: **5 s** (US page / DE+CN page)
- Time zone: `Asia/Shanghai` (CST)

## Setup

Create `secrets.h` from `secrets.example.h` (ignored by git):

```cpp
#define WIFI_SSID "your-2.4GHz-ssid"
#define WIFI_PASS "your-password"
```

ESP32-S3 supports **2.4 GHz Wi-Fi only**.

## Build / upload

```powershell
$fqbn = "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app,CDCOnBoot=default,USBMode=hwcdc"
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --fqbn $fqbn examples\arduino\oled-stocks
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --upload --fqbn $fqbn -p COM7 examples\arduino\oled-stocks
esp32-agent monitor --port COM7 --framework arduino --path examples\arduino\oled-stocks
```

## Expected

```text
SSD1306 init OK at 0x3C
WiFi connected: 192.168.3.231
Stocks: SPX=...(+x.x%) DJIA=...(-x.x%) NDX=...(+x.x%) DAX=...(+x.x%) SSE=...(+x.x%) SZSE=...(+x.x%)
```

OLED page 1:

```text
US MARKETS
SPX   7297.5 +1.6%
DJIA 50774.9 +1.2%
NDX  24129.5 +2.3%
Updated 12:34:56
eastmoney
```

OLED page 2:

```text
DE / CN MARKETS
DAX  25441.2 +0.9%
SSE   3606.5 +3.7%
SZSE 10814.0 +7.2%
Updated 12:34:56
eastmoney
```

`setInsecure()` is used for the demo; production should pin a CA.
Eastmoney data may be delayed; 5 s polling is a practical minimum.

## Verified (2026-11-22, COM7)

- `SSD1306 init OK at 0x3C`
- WiFi connected: `192.168.3.231`
- `Stocks: SPX=7297.5(+1.6%) DJIA=50774.9(+1.2%) NDX=24129.5(+2.3%) DAX=25441.2(+0.9%) SSE=3606.5(+3.7%) SZSE=10814.0(+7.2%)`
- Network fetch repeated every 5 s; display refresh 1 s; page rotation 5 s.
- Screen visually confirmed: both US and DE/CN pages display correctly.
