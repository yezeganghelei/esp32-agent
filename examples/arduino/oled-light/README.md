# oled-light (Arduino)

Photoresistor / light sensor module on **GPIO40** + 0.96" I2C OLED
(ESP32-S3 16R8N, SDA=GPIO1, SCL=GPIO2, 0x3C).

## Wiring

| Light module | ESP32-S3 |
|---|---|
| VCC | 3V3 (3.3–5V) |
| GND | GND |
| DO | GPIO40 |

| OLED | ESP32-S3 |
|---|---|
| VCC | 3V3 |
| GND | GND |
| SDA | GPIO1 |
| SCL | GPIO2 |

- This uses the module's **digital DO** output, not the analog AO.
- GPIO40 is **not an ADC pin** on ESP32-S3; it cannot read AO directly.
  For analog light values, use an ADC pin (e.g. GPIO3/4/5) instead.
- Typical LM393 module: DO LOW = bright; set `LIGHT_ACTIVE_LOW` to `0` for
  active-high modules.
- Adjust the potentiometer until DO switches at the desired light level.
- Do not share GPIO40 with PIR/DHT11/obstacle examples.
- On camera boards GPIO40 may be an SD signal; keep SD unused.

## Build / upload

```powershell
$fqbn = "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app,CDCOnBoot=default,USBMode=hwcdc"
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --fqbn $fqbn examples\arduino\oled-light
& "C:\Program Files\Arduino CLI\arduino-cli.EXE" compile --upload --fqbn $fqbn -p COM7 examples\arduino\oled-light
esp32-agent monitor --port COM7 --framework arduino --path examples\arduino\oled-light
```

## Expected

```text
SSD1306 init OK at 0x3C
Light sensor ready on GPIO40 (raw=0, bright=1)
Light DARK (raw=HIGH, events=0)
Light BRIGHT (raw=LOW, events=1)
```

OLED:

```text
LIGHT SENSOR  GPIO40
BRIGHT
Raw: LOW
Events: 1
Uptime: 12s
```

## Current test (2026-11-22, COM7)

- `SSD1306 init OK at 0x3C`
- `Light sensor ready on GPIO40 (raw=1, bright=0)`
- BRIGHT/DARK transition and OLED display were visually confirmed.
- Uses digital DO only; GPIO40 is not an ADC pin.
