# oled-light (ESP-IDF)

Photoresistor/light sensor module on GPIO40 + 0.96" I2C OLED (SDA=GPIO1, SCL=GPIO2, 0x3C)
for ESP32-S3 16R8N.

Uses the shared `examples/esp-idf/components/oled_ssd1306` component.

## Wiring

| Module | ESP32-S3 |
|---|---|
| VCC | 3V3 (3.3–5V) |
| GND | GND |
| OUT/DO | GPIO40 |

Typical LM393: DO LOW = bright; set ACTIVE_LOW=0 for active-high.
Do not share GPIO40 with PIR/DHT11 or another digital module. On camera boards
GPIO40 may also be an SD signal.

## Build / flash / test

```powershell
docker run --rm -v "${PWD}\examples\esp-idf\oled-light:/project" -w /project `
  espressif/idf:release-v5.3 idf.py set-target esp32s3 build
esp32-agent flash examples\esp-idf\oled-light --framework espidf --port COM7 --yes
esp32-agent monitor --port COM7 --framework espidf --path examples\esp-idf\oled-light
```

OLED shows BRIGHT/DARK, raw level, events and uptime.
