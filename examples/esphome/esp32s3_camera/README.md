# ESP32-S3-Camera (ESPHome → Home Assistant)

DVP camera (OV2640) on the **ESP32-S3-Camera Core Board v1.0**
(ESP32-S3-WROOM-1-N16R8, 16MB flash, 8MB octal PSRAM), exposed to Home
Assistant as a camera entity.

Board profile: `esp32s3-camera-coreboard-v1.0`
(`src/esp32_agent/facts/boards/esp32s3-camera-coreboard-v1.0`).

## Camera wiring (from board profile, ESP32-S3-EYE compatible)

| Signal | GPIO | | Signal | GPIO |
|---|---|---|---|---|
| XCLK | 15 | | VSYNC | 6 |
| SIOD (SCCB SDA) | 4 | | HREF | 7 |
| SIOC (SCCB SCL) | 5 | | PCLK | 13 |
| D0 / Y2 | 11 | | D4 / Y6 | 12 |
| D1 / Y3 | 9 | | D5 / Y7 | 18 |
| D2 / Y4 | 8 | | D6 / Y8 | 17 |
| D3 / Y5 | 10 | | D7 / Y9 | 16 |

PWDN / RESET are not wired (-1). On-board WS2812 on GPIO48, WS2812/LED and SD
pins are left untouched.

## Config

- `esp32_camera`: 640x480, JPEG q=12, 2 frame buffers in PSRAM, 10 fps,
  `vertical_flip: true`, `horizontal_mirror: false`
- `psram: octal @ 80MHz` (required for camera frame buffers)
- Wi-Fi + native `api:` (Noise encryption) + `ota:`
- Node / mDNS host: `esp32s3-camera` → `esp32s3-camera.local`

## Home Assistant

Add in HA: **Settings → Devices & Services → Add Integration → ESPHome → `<device-ip>`**, then enter
the API encryption key from `secrets.yaml`. HA exposes a **Camera** entity
(live stills / stream) plus diagnostics.

HA Container under Docker may not auto-discover via mDNS, so add by IP.

## Secrets

Credentials live in `secrets.yaml` (**git-ignored**, not committed). Copy from
`secrets.yaml.example` and fill in your own values.

## Build / run

```powershell
$env:NO_PROXY='*'; $env:no_proxy='*'
$env:ESPHOME_ESP_IDF_PREFIX='D:\09.WorkSpace\ESPHome\idf'
python -m esphome config  esp32s3_camera.yaml
python -m esphome compile esp32s3_camera.yaml
python -m esphome upload  esp32s3_camera.yaml --device COM6
```

Use the board's USB-UART port (CH343). If flashing fails or the port is busy,
hold **BOOT (GPIO0)** → tap **RST/EN** → release **BOOT**, then retry.

## Current test (2026-12-02, COM6)

- `esp32-agent validate` → VALID (ESP32-S3-Camera N16R8).
- `esphome config` → Configuration is valid!; `esphome compile` → Compile passed
  (app 924,399 B; Flash 11.4%, RAM 34.8%).
- Upload COM6 (CH343): OK, hash verified. Chip ESP32-S3 rev0.2,
  MAC `80:b5:4e:c6:36:48`, 16MB flash.
- Wi-Fi: connected to `HUAWEI-C402`; IP **192.168.3.232**;
  mDNS `esp32s3-camera.local` resolves.
- ESPHome API: device `esp32s3-camera`, entity list = `Camera` (CameraInfo).
- Camera hardware: requested a single image via API → **20,840-byte JPEG
  (magic FFD8) captured** — sensor init + capture verified.
- Image is rotated ~90° (camera module mounted sideways); ESPHome supports
  `vertical_flip`/`horizontal_mirror` only, not 90° rotation.
- HA UI camera entity: Unverified (check after adding the integration in HA); Camera entity confirmed at the API level.

## Notes

- Camera needs PSRAM; without `psram:` the frame buffers cannot be allocated.
- GPIO4/5 are the camera SCCB (I2C) bus — do not reuse them.
- GPIO43/44 are UART0 (logger) to the onboard CH343 bridge.
