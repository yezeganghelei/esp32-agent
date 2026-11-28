---
name: esp32-esphome-pin-conflicts
description: Use when choosing or reviewing ESPHome pins for ESP32/ESP32-S3 boards. Check board-reserved, strapping, PSRAM, native USB, UART bridge, RGB LED and camera pins before generating YAML or flashing; avoid boot/flash/PSRAM conflicts.
license: MIT
version: "1.0.0"
---

# ESPHOME PIN CONFLICTS

## Purpose and decision boundary

Prevent ESPHome configurations from using pins that are already committed to
board functions: flash/PSRAM, strapping, USB, UART bridge, boot button, RGB LED,
camera, SD card or touch pads.

This is a **board/pin validation** skill. `esphome config` does not know every
board-level conflict; use the board profile and `esp32-agent validate` first.

## Required inputs

- Exact board id and revision (`facts/boards/<id>/board.json`);
- module (e.g. ESP32-S3-WROOM-1-N16R8) and flash/PSRAM mode;
- target and ESPHome board/framework;
- proposed pin map and protocol buses;
- camera/SD/RGB/button/UART/USB usage;
- boot behavior and reset reason.

## High-risk ESP32-S3 pins (YD-ESP32-S3-COREBOARD V1.4)

| GPIO | Conflict / role | ESPHome guidance |
|---|---|---|
| 0 | BOOT strapping / button | Do not use as a general output; input only with care |
| 3 | Strapping (JTAG source) | Avoid for external peripherals |
| 19/20 | Native USB D-/D+ | Keep free unless using USB |
| 35/36/37 | Octal PSRAM (N16R8) | Do not use for external I/O |
| 43/44 | UART0 TX/RX to CH343 `COM` | Reserve for console/flash |
| 45 | Strapping (VSPI) | Avoid at boot; check pull state |
| 46 | Strapping (boot/log) | Avoid; can prevent boot |
| 48 | On-board WS2812 RGB data | Only for the RGB LED / WS2812 |

Also check:

- flash SPI pins 26–32 (module-internal);
- camera/SD pins when a camera or SD card is fitted;
- touch channels on GPIO1–14 if touch is used;
- board-specific PSRAM/flash variants (R8/R16V, octal vs quad).

Always confirm against the specific board profile and schematic. Other boards
have different reserved pins.

## Procedure

1. Load the board profile:
   ```powershell
   esp32-agent validate <spec.json>
   ```
   Treat `BOARD_RESERVED`, `PSRAM_PIN`, `BOARD_RGB_PIN`, strapping and bus-conflict
   warnings as blocking until explained.
2. Read `headers`, `reserved`, `onboard` and `pin_functions` in
   `facts/boards/<board>/board.json`.
3. Check each proposed ESPHome pin against:
   - boot strapping;
   - flash/PSRAM;
   - USB/UART console;
   - on-board LED/button;
   - camera/SD/touch;
   - alternate functions (ADC/touch/SPI/JTAG) and voltage domain.
4. Generate YAML and run `esphome config`; then compile.
5. On hardware, confirm boot, reset reason and flash/PSRAM logs.
6. If a pin is intentional (e.g. WS2812 on GPIO48), document the exception and
   the matching reserved entry.

## Failure branches

- **Board boots only in download mode** → GPIO0/3/45/46 strapping conflict.
- **Flash/PSRAM failures or random crashes** → 26–32 or 33–37 used externally.
- **No serial console after wiring** → 43/44 reassigned.
- **USB disappears** → 19/20 used by application.
- **Camera works in IDF but not ESPHome** → verify the same pin map and PSRAM.
- **RGB LED behaves oddly** → GPIO48 is the WS2812 data line; do not reuse it.

## Constraints

- Never infer pin capability from the chip family alone; use chip facts + board.
- Do not use strapping pins for outputs that drive at boot.
- Do not reuse flash/PSRAM/UART/USB pins without a documented design change.
- Do not disable brownout/watchdog to hide a wiring/power conflict.
- Verify the actual board revision; headers differ across YD/DevKitC/camera boards.

## Deliverables

- Board id/revision and relevant `board.json` fields.
- Pin table with role, conflict check and exception rationale.
- `esp32-agent validate` result.
- `esphome config`/`compile` result.
- Boot/reset evidence for hardware sign-off.

## References

- `facts/boards/yd-esp32s3-coreboard-v1.4/board.json`
- `facts/boards/esp32s3-camera-coreboard-v1.0/board.json`
- `docs/hardware-verification-checklist.md`
- `docs/device-acceptance-gate.md`
- ESPHome pin/board documentation for the pinned release
