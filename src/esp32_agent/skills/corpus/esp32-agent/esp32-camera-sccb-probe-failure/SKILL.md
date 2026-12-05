---
name: esp32-camera-sccb-probe-failure
description: Use when esp_camera_init() fails, the log says "Detected camera not supported" or ESP_ERR_NOT_SUPPORTED, or the SCCB bus shows no ACK. Covers 24-pin FPC seating, pin map (SIOD/SIOC/XCLK/D0-D7), power rails (3V3/2V8/1V2), PWDN/RESET, XCLK and SCCB address scanning.
license: MIT
version: "1.0.0"
---

# ESP32 camera SCCB probe failure

`esp_camera_init()` returning `ESP_ERR_NOT_SUPPORTED` (`0x106`) or logging
`Detected camera not supported.` means the driver could not identify a sensor on
the SCCB bus. This is almost never a code-path bug; work the hardware and pin map.

## Symptom -> meaning

| Observation | Meaning |
|---|---|
| `Detected camera not supported` with no SCCB errors | sensor did not ACK, or returned an unknown PID |
| SCCB probe at 0x30/0x3C/0x21 all `ESP_FAIL` | no device on the bus: wiring, seating, power, XCLK or PWDN/RESET |
| one address ACKs, PID unknown | sensor present but unsupported by the driver version |
| init fails with no detail | missing PSRAM or wrong pin map (see `esp32-camera-pipeline`) |

## Triage order

1. **Mechanical**: 24-pin FPC seated, latch closed, pin-1 orientation correct.
   A reversed ribbon produces no ACK.
2. **Power**: measure at the camera connector - 3V3, 2V8 (AVDD/DOVDD), 1V2 (DVDD).
   Missing 2V8/1V2 is a common cause; check the LDOs and the FPC contacts.
3. **PWDN/RESET**: PWDN must be low (enabled) and RESET released (high). If they
   are wired to GPIOs, drive them explicitly; if tied by resistors, verify levels.
4. **XCLK**: scope the XCLK pin (usually 20-24 MHz). A sensor without XCLK does not
   answer SCCB. Verify the GPIO and the LEDC clock source.
5. **Pin map**: SIOD/SIOC, XCLK, VSYNC, HREF, PCLK and D0-D7 must match the board
   schematic/pinout. Swapped SDA/SCL is a common failure.
6. **SCCB scan**: with XCLK running, probe 0x21 (GC), 0x30 (OV2640/OV7670) and
   0x3C (OV3660/OV5640), read PID (reg 0x0A). No ACK => go back to steps 1-4.

## Pin map (example: ESP32-S3-EYE compatible)

| Signal | GPIO | Signal | GPIO |
|--------|------|--------|------|
| XCLK | 15 | PCLK | 13 |
| SIOD | 4 | VSYNC | 6 |
| SIOC | 5 | HREF | 7 |
| D0..D7 | 11, 9, 8, 10, 12, 18, 17, 16 | | |

Confirm against the exact board; never copy a family pin map.

## After the sensor ACKs

- If init still fails: check PSRAM (`esp_psram_get_size`), framebuffer location
  (`CAMERA_FB_IN_PSRAM`) and that `esp_camera_init()` is called once per boot.
- Camera pins often collide with SD card or strapping pins; check the schematic.
- `esp_camera_init()` has no de-init; do not call it twice.

## Evidence to capture

- Full boot log including the SCCB error text.
- Measured 3V3/2V8/1V2 at the connector.
- XCLK waveform frequency.
- SCCB scan result per address and the PID value.
- Exact module marking, board revision and FPC orientation photo.

## Do not

- Do not disable brownout detection or watchdogs to hide a power problem.
- Do not guess PWDN/RESET/SCCB pins; read the schematic or board profile.

## Related

- `esp32-camera-pipeline` - framebuffer/PSRAM/throughput and brownout.
- `esp32-camera-power-sequencing` - power rails and sequencing.
- `esp32-camera-xclk-timing-validation` - clocking.
