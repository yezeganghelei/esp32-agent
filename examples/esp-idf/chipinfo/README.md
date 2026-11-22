# chipinfo

ESP32-S3 example that dumps comprehensive chip information at boot:

- chip model, revision, CPU cores and feature flags
- CPU / APB / XTAL clock frequencies
- flash size (header + physical) and flash config (size/mode/freq)
- PSRAM size/mode/speed and PSRAM heap (when enabled)
- internal heap total/free/largest and free/min-free heap
- application name/version/build time, ESP-IDF version
- reset reason
- MAC addresses (Wi-Fi STA / BT / ETH)

Target board: **YD-ESP32-S3-COREBOARD V1.4** (ESP32-S3-WROOM-1-N16R8:
16 MB flash + 8 MB octal PSRAM).

## Build

```powershell
cd D:\09.WorkSpace\esp-skills\esp32-agent
esp32-agent validate examples\esp-idf\chipinfo\project.json
docker run --rm -v "${PWD}\examples\esp-idf\chipinfo:/project" -w /project `
  espressif/idf:release-v5.3 idf.py set-target esp32s3 build
```

## Flash / monitor

Use the board's **`COM`/`UART`** USB-C port (CH343 bridge).

```powershell
esp32-agent flash examples\esp-idf\chipinfo --framework espidf --port COM5 --yes
esp32-agent monitor --port COM5 --framework espidf --path examples\esp-idf\chipinfo
```

## Expected output (abridged)

```text
===== ESP32 CHIP INFO =====
chip model     : ESP32-S3 (model=9)
chip revision  : v0.1
cpu cores      : 2
features       : WiFi(2.4GHz) BLE EmbeddedPSRAM
cpu frequency  : 160 MHz
apb frequency  : 80 MHz
xtal frequency : 40 MHz
flash header   : 16 MB
flash physical : 16 MB
flash config   : size=16MB mode=dio freq=80m
psram size     : 8 MB
psram mode     : Octal
psram speed    : 80 MHz
...
```
