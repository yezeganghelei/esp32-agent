# idf_meminfo — ESP-IDF memory / flash self-check

Prints:

- target, core count, silicon revision, feature bitmask
- IDF version, app name/version, reset reason
- SPI flash size
- PSRAM initialized / size (when `CONFIG_SPIRAM` is enabled)
- internal heap total/free/min/largest block
- external (PSRAM) heap statistics
- overall free/minimum free heap
- a live free-heap line every 2 seconds

## Build and flash with ESP-IDF

```powershell
# 1. Load the ESP-IDF environment (adjust to your install path)
#    Example: C:\Espressif\frameworks\esp-idf-v5.x\export.ps1
. C:\Espressif\frameworks\esp-idf-v5.x\export.ps1

# 2. Target and build
cd D:\09.WorkSpace\esp-skills\esp32-agent\examples\esp-idf\meminfo
idf.py set-target esp32s3
idf.py build

# 3. Flash and monitor
idf.py -p COM7 flash monitor
```

Or use the helper script:

```powershell
.\flash.ps1 -Port COM7
```

## Build and flash with esp32-agent

```powershell
cd D:\09.WorkSpace\esp-skills\esp32-agent
esp32-agent validate examples\esp-idf\meminfo\project.json
esp32-agent build examples\esp-idf\meminfo --framework espidf
esp32-agent device detect
esp32-agent flash examples\esp-idf\meminfo --framework espidf --port COM7 --yes
esp32-agent monitor --port COM7 --framework espidf --path examples\esp-idf\meminfo
```

`esp32-agent flash` needs either `idf.py` in `PATH`, or a built
`build\flash_args` plus `esptool`.

## Flash / PSRAM

This example is configured for the detected board:

```ini
CONFIG_ESPTOOLPY_FLASHSIZE_16MB=y
CONFIG_SPIRAM=y
CONFIG_SPIRAM_MODE_OCT=y
CONFIG_SPIRAM_SPEED_80M=y
```

`esptool flash_id` reported:

```
Chip type: ESP32-S3 (QFN56) (revision v0.1)
Features: Wi-Fi, BT 5 (LE), Dual Core + LP Core, 240MHz, Embedded PSRAM 8MB
Detected flash size: 16MB
```

If your module has different flash/PSRAM, edit `sdkconfig.defaults` and rebuild.
For a module without PSRAM, remove the three `CONFIG_SPIRAM*` lines.

## Verified on hardware

Board: ESP32-S3 (QFN56) rev v0.1, 16 MB flash, 8 MB octal PSRAM.
Toolchain: ESP-IDF v5.3.6 (Docker `espressif/idf:release-v5.3`), esptool 5.4.0.

```
Flash size                16777216 bytes  (16.00 MiB)
PSRAM initialized    : yes
PSRAM size                 8388608 bytes  (8.00 MiB)
Internal heap: total 426759, free 380339, largest 286720
External heap: total 8386296, free 8385720, largest 8257536
Overall free heap    : 8734028 bytes
```

## Notes

- Written for ESP-IDF 5.x (`esp_app_get_description`, `esp_chip_info.h`).
- Flash size reflects the configured/attached flash, not necessarily the
  physical chip marking.
- `MALLOC_CAP_SPIRAM` heap is zero when PSRAM is disabled.
