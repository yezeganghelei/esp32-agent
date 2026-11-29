# onewire_demo

Independent ESP32-S3 example (`esp32s3`, board `esp32s3-devkitc-1`), framework `esp-idf`.

This is a standalone project: all build files and sources are local to this directory.

## Pins

| GPIO | Function | Device | Direction | Pull |
|---:|---|---|---|---|
| 7 | ONEWIRE | DS18B20 | inout | external_up |

## Build / run

```powershell
docker run --rm -v "${PWD}\examples\esp-idf\onewire_demo:/project" -w /project `
  espressif/idf:release-v5.3 idf.py set-target esp32s3 build
esp32-agent flash examples\esp-idf\onewire_demo --framework espidf --port COM7 --yes
```

Review pin choices against your board before connecting hardware.
