# oled-dht11 (ESP-IDF)

DHT11 on **GPIO40** + 0.96" I2C OLED (SDA=GPIO1, SCL=GPIO2, 0x3C) for
ESP32-S3 16R8N. Uses the shared `examples/esp-idf/components/oled_ssd1306` component.

## Wiring

| DHT11 | ESP32-S3 |
|---|---|
| VCC | 3V3 (3.3-5V) |
| GND | GND |
| DATA | GPIO40 |

DHT11 modules usually include a 10k pull-up; bare sensors need one. Do not share
GPIO40 with PIR/obstacle/light or the SD card.

## Build / flash / test

```powershell
docker run --rm -v "${PWD}\examples\esp-idf\oled-dht11:/project" -w /project `
  espressif/idf:release-v5.3 idf.py set-target esp32s3 build
esp32-agent flash examples\esp-idf\oled-dht11 --framework espidf --port COM7 --yes
esp32-agent monitor --port COM7 --framework espidf --path examples\esp-idf\oled-dht11
```

DHT11 read every 2.5 s; OLED redraw every 0.5 s. If reads fail, check
power/ground/pull-up/module and that only DHT11 is on GPIO40.
