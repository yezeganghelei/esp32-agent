# pwm_demo

Independent ESP32-S3 example (`esp32s3`, board `esp32s3-devkitc-1`), framework `esphome`.

This is a standalone project: all build files and sources are local to this directory.

## Pins

| GPIO | Function | Device | Direction | Pull |
|---:|---|---|---|---|
| 6 | PWM | PWM | output | none |

## Build / run

```powershell
docker run --rm -v "${PWD}:/config" esphome/esphome config pwm_demo.yaml
docker run --rm -v "${PWD}:/config" esphome/esphome compile pwm_demo.yaml
```

Review pin choices against your board before connecting hardware.
