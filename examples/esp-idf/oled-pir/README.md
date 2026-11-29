# oled-pir (ESP-IDF)

HC-SR501 PIR on **GPIO40** + 0.96" I2C OLED (SDA=GPIO1, SCL=GPIO2, 0x3C)
for ESP32-S3 16R8N.

Uses the shared `examples/esp-idf/components/oled_ssd1306` component.

## Build / flash / test

```powershell
docker run --rm -v "${PWD}\examples\esp-idf\oled-pir:/project" -w /project `
  espressif/idf:release-v5.3 idf.py set-target esp32s3 build
esp32-agent flash examples\esp-idf\oled-pir --framework espidf --port COM7 --yes
esp32-agent monitor --port COM7 --framework espidf --path examples\esp-idf\oled-pir
```

## Expected

```text
oled_ssd1306: SSD1306 128x64 ready on I2C0 (SDA=1 SCL=2 addr=0x3C)
oled_pir: PIR ready on GPIO40 (raw=0)
oled_pir: PIR MOTION (events=1)
oled_pir: PIR CLEAR (events=1)
```

OLED shows MOTION/CLEAR, raw level, event count and uptime. Allow 30–60s
warm-up; do not share GPIO40 with DHT11/obstacle/light modules.

## Verified (2026-11-22, COM7)

- `SSD1306 128x64 ready ...`
- `PIR ready on GPIO40 (raw=1)`
- MOTION event not observed in this run (PIR may not be the connected module).
