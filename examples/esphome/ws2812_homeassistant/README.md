# WS2812_HomeAssistant (ESPHome)

WS2812 RGB LED on the YD-ESP32-S3-COREBOARD V1.4, controlled from Home
Assistant (color / brightness / effects).

Board: **YD-ESP32-S3-COREBOARD V1.4** (`esp32s3`, ESP32-S3-WROOM-1 N16R8).
The WS2812 is the **on-board** LED (`XL-5050RGBC-WS2812B`) wired to **GPIO48** —
no external wiring needed.

## Config

- ESPHome node name: `ws2812-homeassistant`; display name `WS2812_HomeAssistant`
- LED: `esp32_rmt_led_strip`, `num_leds: 1`, `chipset: WS2812`, `rgb_order: GRB`
- Effects: `Rainbow`, `Scan`; `restore_mode: RESTORE_DEFAULT_OFF`
- Wi-Fi + native `api:` (Noise encryption) + `ota:` → HA control & OTA updates
- mDNS host: `ws2812-homeassistant.local`

## Home Assistant

Add in HA: **Settings → Devices & Services → Add Integration → ESPHome → `<device-ip>`**, then enter
the API encryption key from `secrets.yaml`. HA exposes a **Light** entity with a
color picker, brightness and the two effects.

HA Container under Docker may not auto-discover via mDNS, so add **by IP**
(or give the device a DHCP reservation).

## Secrets

Credentials live in `secrets.yaml` (**git-ignored**, not committed). Copy from
`secrets.yaml.example` and fill in your own values.

## Build / run

```powershell
$env:NO_PROXY='*'; $env:no_proxy='*'
$env:ESPHOME_ESP_IDF_PREFIX='D:\09.WorkSpace\ESPHome\idf'
python -m esphome config  ws2812_homeassistant.yaml
python -m esphome compile ws2812_homeassistant.yaml
python -m esphome upload  ws2812_homeassistant.yaml --device COM7
```

Or via the official Docker image:

```powershell
docker run --rm -it -v "${PWD}:/config" --device COM7 esphome/esphome run ws2812_homeassistant.yaml
```

Use the board's USB-C port silkscreened **COM** (CH343, UART0) for flashing/logs.

## Current test (2026-12-01, COM7)

- `esp32-agent validate` → VALID (10.0 mA).
- `esphome config` → Configuration is valid!; `esphome compile` → Compile passed
  (app 863,519 B; Flash 10.6%, RAM 30.5%).
- Upload COM7 (CH343): OK, hash verified (ESP32-S3 rev0.2, 16MB).
- Wi-Fi: connected to `HUAWEI-C402`; IP **192.168.3.231**; mDNS
  `ws2812-homeassistant.local` resolves; API `:6053` (Noise encryption) ready.
- This firmware replaced the previous firmware on the same board.
- HA color control: **Verified** (color, brightness and effects work from the HA panel).

## Notes

- GPIO48 is the on-board WS2812 data line (reserved by the board); don't reuse it.
- GPIO43/44 are UART0 (logger) to the onboard CH343 bridge.
- GPIO0 is BOOT; GPIO19/20 are native USB.
