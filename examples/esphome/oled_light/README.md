# oled_light (ESPHome)

Photoresistor / light sensor module (digital DO) + 0.96" I2C OLED, mirroring
[`examples/arduino/oled-light`](../../arduino/oled-light) in ESPHome.

Board: **YD-ESP32-S3-COREBOARD V1.4** (`esp32s3`, ESP32-S3-WROOM-1 N16R8).

## Wiring

| Light module | ESP32-S3 |
|---|---|
| VCC | 3V3 |
| GND | GND |
| DO | GPIO40 |

| OLED (SSD1306 0.96") | ESP32-S3 |
|---|---|
| VCC | 3V3 |
| GND | GND |
| SDA | GPIO1 |
| SCL | GPIO2 |

- Uses the module's **digital DO**, not analog AO. GPIO40 is not an ADC pin.
- LM393 modules are typically active-low: DO LOW = BRIGHT. The ESPHome
  `binary_sensor` is configured `inverted: true` so `Light` reports
  **ON = BRIGHT**. Flip `inverted` if your module is active-high.
- OLED address `0x3C`; I2C runs at 400 kHz.

## Display

```text
LIGHT SENSOR  GPIO40
BRIGHT
Raw: LOW
Events: 1
Uptime: 12s
```

## Home Assistant

Configured with `wifi:` + native `api:` (Noise encryption) + `ota:`:

- Node name / mDNS host: `oled-light` → `oled-light.local`
- API: port 6053, encryption key in `secrets.yaml`
- Fallback AP + captive portal if Wi-Fi fails

Add in HA: **Settings → Devices & Services → Add Integration → ESPHome → `192.168.3.231`**
(or `oled-light.local`), then enter the API encryption key from `secrets.yaml`.
HA Container in Docker may not auto-discover via mDNS, so add by IP.

## Secrets

Credentials live in `secrets.yaml` (**git-ignored**, not committed). Copy from
`secrets.yaml.example` and fill in your own values.

## Build / run

ESPHome is run through the official Docker image (same as `ws2812_demo`):

```powershell
docker run --rm -it -v "${PWD}:/config" --device COM7 esphome/esphome run oled_light.yaml
```

Or with a local `esphome` install:

```powershell
esphome run oled_light.yaml --device COM7
```

`esphome run` = compile + upload + stream logs. Use the board's USB-C port
silkscreened **COM** (CH343, UART0) for flashing and logs.

## Current test (2026-11-30, COM7)

- `esp32-agent validate` → VALID (0 errors, 0 warnings).
- ESPHome 2026.11.1 / ESP-IDF v5.5.6 build → OK.
  app = 879,451 B; Flash 10.8%, RAM 29.5%.
- Upload COM7 (CH343): OK, hash verified. Chip ESP32-S3 rev0.2,
  MAC `98:c3:77:b4:58:6c`, 16MB flash auto-detected.
- Boot log: app runs (`setup() finished successfully!`).
- `GPIO Binary Sensor 'Light'` on GPIO40 registered (inverted, pull-up).
- I2C scan on GPIO1/GPIO2 (400 kHz) → **Found device at address 0x3C**;
  SSD1306 128x64 initialized, no `Communication failed`. OLED display
  visually confirmed working after re-seating the I2C wiring.
- Wi-Fi: connected to `HUAWEI-C402`, IP **192.168.3.231**, host
  `oled-light.local`; API server up on `:6053` (Noise encryption), mDNS OK.

## Notes

- Wi-Fi + Home Assistant native API + OTA are enabled; credentials are in
  `secrets.yaml` (git-ignored).
- GPIO43/44 are UART0 (logger) to the onboard CH343 bridge.
- GPIO48 drives the onboard WS2812; GPIO0 is BOOT; GPIO19/20 are native USB.
