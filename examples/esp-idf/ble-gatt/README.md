# ble-gatt

ESP32-S3 BLE GATT server using **NimBLE**.

> This is a hand-written reference example. BLE GATT is also available through
> codegen with `kind: "ble_gatt"` (Arduino + ESP-IDF).

## Phone test

1. Install **nRF Connect** (Android/iOS) or LightBlue.
2. Scan for **ESP32-S3-BLE**.
3. Connect.
4. Open service `0xFFE0`, characteristic `0xFFE1`:
   - Read: `Hello from ESP32-S3`
   - Write: any text (shown on the serial monitor)
   - Notify: characteristic has the notify flag; this minimal example does not push periodic notifications

## Serial output

```
I (xxx) BLE_GATT: starting NimBLE; service=0xFFE0 char=0xFFE1
I (xxx) BLE_GATT: BLE address xx:xx:xx:xx:xx:xx
I (xxx) BLE_GATT: advertising as "ESP32-S3-BLE"
I (xxx) BLE_GATT: phone connected
I (xxx) BLE_GATT: phone wrote: hello
I (xxx) BLE_GATT: phone disconnected; advertising again
```

## Build

```powershell
cd D:\09.WorkSpace\esp-skills\esp32-agent

# optional: pin check (no pins)
esp32-agent validate examples\esp-idf\ble-gatt\project.json

# build with Docker ESP-IDF 5.3
docker run --rm -v "${PWD}\examples\esp-idf\ble-gatt:/project" -w /project `
  espressif/idf:release-v5.3 idf.py set-target esp32s3 build
```

## Flash

```powershell
esp32-agent flash examples\esp-idf\ble-gatt --framework espidf --port COM4 --yes
esp32-agent monitor --port COM4 --framework espidf --path examples\esp-idf\ble-gatt
```

## Codegen equivalent

```json
{
  "target": "esp32s3",
  "framework": "espidf",
  "devices": [
    {
      "kind": "ble_gatt",
      "params": {
        "device_name": "ESP32-S3-BLE",
        "service_uuid16": "0xFFE0",
        "char_uuid16": "0xFFE1",
        "initial_value": "Hello from ESP32-S3"
      }
    }
  ]
}
```

```powershell
esp32-agent generate ble.json -o out-ble --framework espidf --force
```

## Notes

- Device name: `ESP32-S3-BLE`
- Service UUID: `0xFFE0`
- Characteristic UUID: `0xFFE1` (read / write / notify)
- BLE only; no Wi-Fi.
- If the phone cannot find it, check serial logs for `advertising as`.
- If the chip stays in download mode, release BOOT and press RST/EN once.
