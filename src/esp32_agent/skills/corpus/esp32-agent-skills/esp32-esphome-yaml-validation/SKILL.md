---
name: esp32-esphome-yaml-validation
description: Use when generating, reviewing, or validating ESPHome YAML for ESP32/ESP32-S3 before flashing. Check ESPHome/IDF versions, board and framework, PSRAM/flash, component schema, pin conflicts, IDs and secrets; use esphome config/compile as evidence, not as hardware validation.
license: MIT
version: "1.0.0"
---

# ESPHOME YAML VALIDATION

## Purpose and decision boundary

Validate ESPHome YAML at three separate levels:

1. **Schema validity** — `esphome config` accepts the components and fields.
2. **Build validity** — `esphome compile` produces a firmware image.
3. **Hardware behavior** — the image boots and the peripheral works on the target.

A passing `config` or `compile` is not hardware evidence. Do not report `Verified` from host-side YAML checks.

## Required inputs

Record:

- ESPHome version and installation method (native/Docker);
- ESP32 target, board, module, flash size, PSRAM mode/speed;
- `esp32.framework.type` (`esp-idf` or `arduino`);
- full YAML, `secrets.yaml` handling (never log secrets);
- component list and pin map;
- expected boot log/HTTP/BLE evidence;
- exact board profile (`facts/boards/<id>/board.json`) and spec.

Mark missing information **unknown**.

## Validation procedure

1. **Pin the ESPHome version.** Run `esphome version`. Component schemas change between releases; do not validate with an unpinned latest image.
2. **Validate the spec first.** Run `esp32-agent validate <spec>` and check board-reserved/strapping/PSRAM pins.
3. **Check the base block.**
   - `esphome.name` is lowercase and unique.
   - `esp32.board` matches the real board, not just the chip family.
   - `esp32.framework.type` is intentional (`esp-idf` for S3/PSRAM/camera).
   - Flash/PSRAM/board options match the module (N16R8: 16 MB flash, 8 MB OPI PSRAM).
4. **Check each component.**
   - `i2c`/`spi`/`uart` bus pins are unique and not reserved.
   - `light`/`sensor`/`binary_sensor` IDs are unique.
   - Component-specific required fields are present (address, model, dimensions, attenuation, etc.).
5. **Run schema validation.**
   ```powershell
   esphome config <name>.yaml
   ```
   Capture the full output. `Configuration is valid!` is the only acceptable schema result.
6. **Compile.**
   ```powershell
   esphome compile <name>.yaml
   ```
   Do not call a project done until `Successfully compiled program` and the expected `.bin` exist.
7. **Check secrets and generated files.**
   - `secrets.yaml` must not be committed.
   - Generated `.esphome/` and build output must be ignored.
   - `secrets.yaml.example` contains placeholders only.
8. **Re-check after edits.** Any YAML/component change invalidates prior `config/compile` evidence.

## Failure branches

- **Unknown component/field** → version mismatch or typo; check the schema for the pinned version.
- **Pin error** → board-specific reserved/strapping/PSRAM/RGB/USB/UART conflict; use `esp32-esphome-pin-conflicts`.
- **Build downloads fail** → PlatformIO/IDF network/cache problem; see `esp32-esphome-build-flash`.
- **Camera/PSRAM error** → board/flash/PSRAM configuration; see `esp32-esphome-camera-web-server`.
- **Config passes but boot fails** → treat as hardware/runtime evidence gap; capture serial/reset reason.

## Constraints

- Never disable watchdog, brownout, TLS checks or memory protections merely to satisfy YAML validation.
- Do not assume a generic DevKitC board definition matches a YD/camera board.
- Do not copy credentials/keys into examples or logs.
- Do not infer pin capability from a chip family name; use chip/board facts.
- Do not treat successful compile as hardware verification.

## Deliverables

- Pinned ESPHome/IDF versions.
- Board/profile manifest and spec path.
- `esphome config` output summary.
- `esphome compile` result and firmware artifact path.
- List of unknown/unverified hardware items.
- Reproduction commands and Git revision.

## References

- `docs/adr/0007-esphome-generation.md`
- `src/esp32_agent/codegen/esphome.py`
- `docs/esp32-agent-capability-matrix.md`
- `facts/boards/yd-esp32s3-coreboard-v1.4/board.json`
- ESPHome documentation for the pinned release
