---
name: esp32-esphome-build-flash
description: Use when building or flashing ESPHome firmware for ESP32/ESP32-S3, choosing Docker vs native esphome, dealing with PlatformIO/ESP-IDF downloads and caches, serial/COM passthrough, download mode, boot loops, or esphome compile/run/upload failures.
license: MIT
version: "1.0.0"
---

# ESPHOME BUILD AND FLASH

## Purpose and decision boundary

Separate four stages:

1. YAML/schema validation (`esphome config`);
2. firmware compilation (`esphome compile`);
3. serial flashing/upload (`esphome run`/`upload`);
4. boot and functional evidence (serial/HTTP/BLE/GPIO).

Do not report `Flash succeeded` from a compile, and do not report `Run passed` from a flash alone.

## Required inputs

- ESPHome version and install path;
- Docker image tag (if used) and host OS;
- board/target, flash size, PSRAM, partition layout;
- serial port and bridge type (native USB/JTAG, CH343/CP210x, etc.);
- board download-mode procedure;
- project path and ESPHome cache location;
- expected serial/boot evidence.

## Build procedure

### Native ESPHome

```powershell
esphome version
esphome config <name>.yaml
esphome compile <name>.yaml
esphome run <name>.yaml
```

Use a virtual environment when possible; pin the ESPHome version in the project or CI.

### Docker ESPHome

Docker is useful for compile/config because it isolates Python/PlatformIO/IDF:

```powershell
docker run --rm -v "${PWD}:/config" esphome/esphome config /config/<name>.yaml
docker run --rm -v "${PWD}:/config" esphome/esphome compile /config/<name>.yaml
```

Mount a cache for repeated builds, for example `/config/.esphome` (project-local) or a dedicated `/cache` directory.

**Windows serial caveat:** Docker Desktop does not reliably pass arbitrary Windows `COMx` ports into the container. Use native ESPHome for `run/upload` on Windows, or run ESPHome inside WSL/Linux with `/dev/ttyUSB*`/`/dev/ttyACM*` mapped. Do not claim a Docker compile proves upload capability.

## Flash procedure

1. Detect the port and bridge:
   ```powershell
   esp32-agent device detect
   ```
2. Confirm the correct port (native USB vs CH343/CP210x) and close competing monitors.
3. If auto-reset fails, put the board in download mode:
   - hold **BOOT** (GPIO0);
   - tap **RST/EN**;
   - release **BOOT**;
   - confirm the port still exists and retry.
4. Flash:
   ```powershell
   esphome run <name>.yaml --device COM5
   ```
   or `esphome upload <name>.yaml --device COM5`.
5. Capture logs:
   ```powershell
   esphome logs <name>.yaml --device COM5
   ```
6. Record flash result, boot banner, reset reason and functional evidence separately.

## Common failures

- **PlatformIO/IDF download timeout** → network/proxy/cache; retry with a persistent cache, do not assume YAML is wrong.
- **Board/flash-size mismatch** → confirm 16 MB / PSRAM options and partition layout.
- **Serial port busy** → close monitor/IDE/leftover esphome process; re-enumerate.
- **No serial data / cannot connect** → wrong port, charge-only cable, missing driver, or BOOT/RST procedure.
- **Boot loop after flash** → capture reset reason/backtrace; check strapping pins, PSRAM/flash config, and power.
- **ESPHome container cannot open COMx** → use native ESPHome on Windows or a Linux device mapping.

## Constraints

- Do not flash a board with unknown flash/PSRAM configuration.
- Do not erase eFuses/NVS/partitions without an approved recovery plan.
- Do not claim hardware success from Docker build output.
- Keep secrets out of logs and shell history.
- Pin the ESPHome/IDF versions used for evidence.

## Deliverables

- ESPHome/IDF versions and Docker tag.
- Exact build/compile output and firmware path.
- Port, bridge, flash command and result.
- Boot log/reset reason and functional evidence.
- Known failures/unknowns and recovery procedure.

## References

- `docs/adr/0007-esphome-generation.md`
- `docs/device-acceptance-gate.md`
- `docs/hardware-verification-checklist.md`
- ESPHome documentation for CLI, Docker and OTA for the pinned release
