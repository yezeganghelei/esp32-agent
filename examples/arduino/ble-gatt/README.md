# ble-gatt (Arduino)

Arduino-ESP32 counterpart of `examples/esp-idf/ble-gatt`.

Device `ESP32-S3-BLE`, service `0xFFE0`, characteristic `0xFFE1`
(read/write/notify), value `Hello from ESP32-S3`.

The ESP-IDF example uses NimBLE; this Arduino port uses the core-bundled
**Bluedroid** BLE stack (functionally equivalent for this GATT profile).
`NimBLE-Arduino` is not installed.

## Build / upload

```powershell
$fqbn = "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app,CDCOnBoot=default,USBMode=hwcdc"
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --fqbn $fqbn examples\arduino\ble-gatt
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --upload --fqbn $fqbn -p COM5 examples\arduino\ble-gatt
esp32-agent monitor --port COM5 --framework arduino --path examples\arduino\ble-gatt
```

## Test

Use nRF Connect (phone) or any BLE scanner:

- scan for `ESP32-S3-BLE`
- connect and read/write characteristic `0xFFE1`
- serial logs: `BLE address ...`, `advertising as "ESP32-S3-BLE"`,
  `phone connected`, `phone wrote: ...`, `phone disconnected; advertising again`.

## Verified (2026-11-22, COM5)

- Serial: `BLE address 68:B6:B3:20:B4:91`, `advertising as "ESP32-S3-BLE"`.
- Host scan found `ESP32-S3-BLE` (RSSI -52), connected, read
  `Hello from ESP32-S3`, write succeeded.
