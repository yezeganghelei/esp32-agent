# ble-gatt (MicroPython)

MicroPython BLE GATT peripheral for ESP32-S3.

- Device: `ESP32-S3-BLE`
- Service: `0xFFE0`
- Characteristic: `0xFFE1` (read/write/notify)
- Value: `Hello from ESP32-S3`

## Run

Use the ESP32-S3 SPIRAM OCT MicroPython firmware (v1.29.0 tested):

```powershell
python -m mpremote connect COM5 fs cp examples\micropython\ble-gatt\main.py :main.py
python -m mpremote connect COM5 reset
```

Scan with nRF Connect or any BLE scanner.

## Verified (2026-11-22, COM5)

- Serial: `BLE address 68:B6:B3:20:B4:92`,
  `advertising as "ESP32-S3-BLE"`.
- Host scan found `ESP32-S3-BLE` (RSSI -55), connected, read
  `Hello from ESP32-S3`, write succeeded.
