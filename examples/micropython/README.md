# MicroPython examples

- P1 (generated from specs): GPIO / I2C / SPI / UART / PWM / ADC / 1-Wire / WS2812.
- P2 (generated from specs): SSD1306/SH1106 OLED, ST7789/ILI9341 SPI LCD,
  BME280/BMP280/MPU6050 sensors with bundled pure-Python drivers.
- P3 (curated app examples): `wifi-softap`, `ble-gatt`.
- Camera/Webcam: reserved for ESP-IDF/Arduino; standard MicroPython has no
  `esp32-camera` binding.

Generate P1/P2 projects:

```powershell
esp32-agent generate examples\specs\i2c_demo.json -o examples\generated\micropython\i2c_demo --framework micropython --force
esp32-agent generate examples\specs\bme280_demo.json -o examples\generated\micropython\bme280_demo --framework micropython --force
```

Run with `esptool` firmware flashing + `mpremote` file copy.
