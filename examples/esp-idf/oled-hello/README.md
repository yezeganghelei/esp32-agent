# oled-hello (ESP-IDF)

0.96" I2C OLED (128x64) Hello World for **ESP32-S3 16R8N**, using the built-in
`esp_lcd` SSD1306 panel driver and a small 5x7 font.

## Wiring

| OLED | ESP32-S3 |
|---|---|
| VCC | 3V3 |
| GND | GND |
| SDA | GPIO1 |
| SCL | GPIO2 |

Address: `0x3C`.

## Build / flash / test

```powershell
docker run --rm -v "${PWD}\examples\esp-idf\oled-hello:/project" -w /project `
  espressif/idf:release-v5.3 idf.py set-target esp32s3 build
esp32-agent flash examples\esp-idf\oled-hello --framework espidf --port COM7 --yes
esp32-agent monitor --port COM7 --framework espidf --path examples\esp-idf\oled-hello
```

## Expected

```text
I (xxx) oled_hello: Starting oled_hello
I (xxx) oled_hello: OLED: hello test
```

The OLED shows **hello test**.

## Verified (2026-11-22, COM7)

- Screen visually confirmed: `hello test`.
- Serial: `oled_hello: OLED: hello test`.
