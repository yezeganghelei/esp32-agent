# ws2812-orange

ESP32-S3 DevKitC-1 on-board WS2812 on **GPIO48**, set to orange
(`RGB(255,165,0)`).

## Build

```powershell
cd D:\09.WorkSpace\esp-skills\esp32-agent

# optional: validate the pin first
esp32-agent validate examples\esp-idf\ws2812-orange\project.json

# build (Docker ESP-IDF 5.3)
docker run --rm -v "${PWD}\examples\esp-idf\ws2812-orange:/project" -w /project `
  espressif/idf:release-v5.3 idf.py set-target esp32s3 build
```

The managed component `espressif/led_strip` is fetched during the build.

## Flash and test

```powershell
esp32-agent flash examples\esp-idf\ws2812-orange --framework espidf --port COM4 --yes
esp32-agent monitor --port COM4 --framework espidf --path examples\esp-idf\ws2812-orange
```

Expected serial line:

```
I (xxx) ws2812_orange: GPIO48 WS2812 set to orange RGB(255,165,0)
```

The on-board RGB LED should stay orange.

## Notes

- Color is defined in `main/main.c`:
  - orange: `255,165,0`
  - warmer orange: `255,128,0`
  - dim orange: `64,40,0`
- If the LED does not light:
  - confirm the board revision actually uses GPIO48 for the RGB LED;
  - confirm the LED is a WS2812 (some boards use a different LED/GPIO);
  - check 3.3V VDD_SPI / level compatibility on your specific module.
- If the chip stays in download mode after flashing, release BOOT and press
  RST/EN once, then monitor.
