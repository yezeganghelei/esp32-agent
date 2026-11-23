# MicroPython driver sources

Sources used by the MicroPython emitter (`codegen/micropython_drivers.py`).

| File | Source | License |
|---|---|---|
| `ssd1306.py` | micropython-lib `drivers/display/ssd1306` | MIT |
| `bme280.py` | robert-hh/BME280 `bme280_float.py` (also supports BMP280) | MIT (header retained) |
| `sh1106.py` | esp32-agent | repository license |
| `st7789.py` | esp32-agent (minimal init/framebuf) | repository license |
| `ili9341.py` | esp32-agent (minimal init/framebuf) | repository license |
| `mpu6050.py` | esp32-agent (minimal accel/gyro) | repository license |
| `bmp280.py` | wrapper around `bme280.py` | repository license |

P2 display drivers use `machine.SPI(1)` in generated code; `SPI(2)` was found to
hang on the tested ESP32-S3 SPIRAM OCT firmware. Hardware functional verification
for displays/sensors is still pending (no devices attached).
