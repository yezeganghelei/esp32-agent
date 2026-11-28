# oled-hello (Arduino)

0.96" I2C OLED (128x64) Hello World for **ESP32-S3 16R8N**.

## Wiring

| OLED | ESP32-S3 |
|---|---|
| VCC | 3V3 |
| GND | GND |
| SDA | GPIO1 |
| SCL | GPIO2 |

Address is auto-detected as `0x3C` or `0x3D`.

## Build / upload

```powershell
$fqbn = "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app,CDCOnBoot=default,USBMode=hwcdc"
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --fqbn $fqbn examples\arduino\oled-hello
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --upload --fqbn $fqbn -p COM7 examples\arduino\oled-hello
esp32-agent monitor --port COM7 --framework arduino --path examples\arduino\oled-hello
```

## Expected

```text
I2C scan:
  found 0x3C
SSD1306 init OK at 0x3C
OLED: hello test
```

The OLED shows **hello test**.

## Verification note

The Arduino sketch compiles for the same wiring/text. The current visual
confirmation was on the ESP-IDF build.
