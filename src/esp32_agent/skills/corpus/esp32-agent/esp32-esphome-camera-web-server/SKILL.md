---
name: esp32-esphome-camera-web-server
description: Use when building an ESPHome ESP32-S3 camera or MJPEG webcam with esp32_camera and esp32_camera_web_server, especially with PSRAM, SoftAP, camera pin maps, brownout/stream instability, or camera-not-detected failures.
license: MIT
version: "1.0.0"
---

# ESPHOME CAMERA AND WEB SERVER

## Purpose and decision boundary

Configure ESPHome `esp32_camera` + `esp32_camera_web_server` + Wi-Fi SoftAP for an
ESP32-S3 camera board. Separate:

- **YAML/schema validity** (`esphome config`);
- **camera detection/init** (serial logs);
- **HTTP/MJPEG behavior** (client request + stream);
- **power/thermal stability** (long-running stream).

A compiled firmware or a valid YAML is not camera evidence.

## Required inputs

- Board and camera module (e.g. OV2640) and exact pin map;
- module flash/PSRAM (N16R8: 16 MB flash, 8 MB OPI PSRAM);
- ESPHome version and underlying framework (`esp-idf` recommended);
- camera resolution, JPEG quality, frame rate, frame-buffer count;
- Wi-Fi AP SSID/password or STA credentials (via `!secret`);
- power supply capability and USB cable/bridge;
- expected serial and HTTP evidence.

## Camera pin map (ESP32-S3-EYE compatible)

| Signal | GPIO | Signal | GPIO |
|---|---|---|---|
| PWDN | -1 | RESET | -1 |
| XCLK | 15 | PCLK | 13 |
| SIOD/SDA | 4 | SIOC/SCL | 5 |
| D0 | 11 | D4 | 12 |
| D1 | 9 | D5 | 18 |
| D2 | 8 | D6 | 17 |
| D3 | 10 | D7 | 16 |
| VSYNC | 6 | HREF | 7 |

Use the board profile under `facts/boards/` as the authority; verify against the
schematic and camera FPC. Do not guess PWDN/RESET or data-line order.

## Minimal configuration

```yaml
esphome:
  name: esp32s3-camera
esp32:
  board: esp32-s3-devkitc-1
  framework:
    type: esp-idf
logger:
wifi:
  ap:
    ssid: "ESP32-S3-CAM"
    password: !secret wifi_password
esp32_camera:
  name: Camera
  external_clock:
    pin: GPIO15
    frequency: 20MHz
  i2c:
    sda: GPIO4
    scl: GPIO5
  data_pins: [GPIO11, GPIO9, GPIO8, GPIO10, GPIO12, GPIO18, GPIO17, GPIO16]
  vsync_pin: GPIO6
  href_pin: GPIO7
  pixel_clock_pin: GPIO13
  resolution: 640x480
  jpeg_quality: 12
esp32_camera_web_server:
  - port: 8080
    mode: stream
```

Verify the exact field names against the pinned ESPHome release; camera YAML
fields have changed across versions.

## Validation procedure

1. `esphome config <name>.yaml` — schema must be valid.
2. `esphome compile <name>.yaml` — firmware must build.
3. Flash and capture serial:
   - camera probe/init result;
   - sensor/PID log if available;
   - Wi-Fi AP IP.
4. Join the AP (or STA network) and test:
   - web page/root;
   - snapshot endpoint;
   - MJPEG stream in a browser/player.
5. Run a soak test (e.g. 10–30 minutes) and watch:
   - brownout/reset reason;
   - heap/fragmentation;
   - stream disconnects;
   - board temperature/power.

## Failure branches

- **Camera not detected** → FPC/connector, power rails, XCLK, SCCB address, PWDN/RESET.
  The same failure in IDF/Arduino indicates hardware/wiring, not YAML.
- **PSRAM allocation failure** → wrong board/PSRAM mode/flash size; reduce frame
  buffers/resolution only after fixing configuration.
- **Brownout/reboot during stream** → supply/cable/USB port, Wi-Fi TX peaks,
  camera/PSRAM current; do not hide it by disabling brownout.
- **Stream unreachable** → wrong AP/IP/port, firewall/client network, web server
  mode; verify serial IP and route.
- **Only one client works** → camera web server limits/stream implementation;
  document and test the intended client count.

## Constraints

- Do not expose an open camera stream on an untrusted network.
- Keep AP/STA credentials in `secrets.yaml`, never in committed YAML/logs.
- Do not claim camera hardware success from compile or schema checks.
- Verify PSRAM/flash/board configuration before flashing.
- Camera + Wi-Fi + MJPEG can exceed power/thermal assumptions; measure.

## Deliverables

- Board/camera/FPC and pin-map evidence.
- ESPHome/IDF version and camera YAML.
- Serial camera-init and AP logs.
- HTTP snapshot/stream evidence (URL, client, result).
- Soak-test duration, resets, power/thermal observations.
- Unknowns and failure-mode notes.

## References

- `docs/adr/0007-esphome-generation.md`
- `facts/boards/esp32s3-camera-coreboard-v1.0/board.json`
- `docs/hardware-verification-checklist.md`
- ESPHome `esp32_camera` and `esp32_camera_web_server` docs for the pinned release
