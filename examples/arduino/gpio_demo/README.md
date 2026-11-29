# gpio_demo

Independent ESP32-S3 example (`esp32s3`, board `esp32s3-devkitc-1`), framework `arduino`.

This is a standalone project: all build files and sources are local to this directory.

## Pins

| GPIO | Function | Device | Direction | Pull |
|---:|---|---|---|---|
| 4 | LED | LED | output | none |
| 5 | BUTTON | BUTTON | input | external_up |

## Build / run

```powershell
arduino-cli compile --fqbn esp32:esp32:esp32s3 .
arduino-cli upload -p COM7 --fqbn esp32:esp32:esp32s3 .
```

Review pin choices against your board before connecting hardware.
