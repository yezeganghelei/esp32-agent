# ws2812_demo

Independent ESP32-S3 example (`esp32s3`, board `esp32s3-devkitc-1`), framework `micropython`.

This is a standalone project: all build files and sources are local to this directory.

## Pins

| GPIO | Function | Device | Direction | Pull |
|---:|---|---|---|---|
| 48 | WS2812_DATA | WS2812 | output | none |

## Build / run

```powershell
python -m mpremote connect COM7 fs cp main.py :main.py
python -m mpremote connect COM7 reset
```

Review pin choices against your board before connecting hardware.
