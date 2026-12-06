# Example prompts

Generated from the existing example `project.json` files. Paste these (or similar) into Claude Code or the `esp32-agent` CLI.

## ESP-IDF

| Example | Prompt |
|---|---|
| `esp-idf/adc_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESP-IDF project with analog input (ADC) (pins: GPIO1 (ADC)). |
| `esp-idf/ble-gatt` | Using an ESP32-S3 board, create an ESP-IDF project that advertises a BLE GATT service and characteristic with a readable/writable value. |
| `esp-idf/bme280_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESP-IDF project with BME280 temperature/humidity/pressure sensor (pins: SDA GPIO8, SCL GPIO9). |
| `esp-idf/bmp280_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESP-IDF project with BMP280 temperature/pressure sensor (pins: SDA GPIO8, SCL GPIO9). |
| `esp-idf/camera-bringup` | Using an ESP32-S3-Camera Core Board v1.0 board, create an ESP-IDF project that probes the OV2640 camera over SCCB and captures JPEG frames. |
| `esp-idf/chipinfo` | Using a YD-ESP32-S3 Core Board V1.4 board, create an ESP-IDF project that prints chip info (model, revision, MAC, flash size). |
| `esp-idf/gpio_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESP-IDF project with LED and button (pins: GPIO4 (LED); GPIO5 (BUTTON)). |
| `esp-idf/i2c_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESP-IDF project with I2C bus (pins: GPIO8 (I2C); GPIO9 (I2C)). |
| `esp-idf/ili9341_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESP-IDF project with ILI9341 SPI display (pins: MOSI GPIO11, SCLK GPIO12, CS GPIO10, DC GPIO9, RST GPIO8, BL GPIO7). |
| `esp-idf/lvgl-oled` | Using a YD-ESP32-S3 Core Board V1.4 board, create an ESP-IDF project that renders a simple UI with LVGL on an SSD1306 OLED. |
| `esp-idf/lvgl-weather` | Using a YD-ESP32-S3 Core Board V1.4 board, create an ESP-IDF project that fetches weather over Wi-Fi and renders it with LVGL on an SSD1306 OLED. |
| `esp-idf/meminfo` | Using an ESP32-S3 board, create an ESP-IDF project that prints heap and PSRAM memory statistics. |
| `esp-idf/mpu6050_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESP-IDF project with MPU6050 motion sensor (pins: SDA GPIO8, SCL GPIO9). |
| `esp-idf/oled-dht11` | Using a YD-ESP32-S3 Core Board V1.4 board, create an ESP-IDF project with SSD1306 OLED and DHT11 temperature/humidity sensor (pins: GPIO40 (DHT11); SDA GPIO1, SCL GPIO2). |
| `esp-idf/oled-hello` | Using a YD-ESP32-S3 Core Board V1.4 board, create an ESP-IDF project with SSD1306 OLED (pins: SDA GPIO1, SCL GPIO2). |
| `esp-idf/oled-light` | Using a YD-ESP32-S3 Core Board V1.4 board, create an ESP-IDF project with SSD1306 OLED and photoresistor (light) module (pins: GPIO40 (LDR_MODULE); SDA GPIO1, SCL GPIO2). |
| `esp-idf/oled-obstacle` | Using a YD-ESP32-S3 Core Board V1.4 board, create an ESP-IDF project with SSD1306 OLED and IR obstacle sensor (pins: GPIO40 (IR_OBSTACLE); SDA GPIO1, SCL GPIO2). |
| `esp-idf/oled-pir` | Using a YD-ESP32-S3 Core Board V1.4 board, create an ESP-IDF project with SSD1306 OLED and HC-SR501 PIR motion sensor (pins: GPIO40 (HC-SR501); SDA GPIO1, SCL GPIO2). |
| `esp-idf/oled-stocks` | Using a YD-ESP32-S3 Core Board V1.4 board, create an ESP-IDF project that fetches stock quotes over Wi-Fi and shows them on an SSD1306 OLED. |
| `esp-idf/oled-weather` | Using a YD-ESP32-S3 Core Board V1.4 board, create an ESP-IDF project that fetches local weather over Wi-Fi and shows it on an SSD1306 OLED. |
| `esp-idf/onewire_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESP-IDF project with DS18B20 temperature sensor (pins: GPIO7 (DS18B20)). |
| `esp-idf/partition-table` | Using an ESP32-S3 board, create an ESP-IDF project that uses a custom partition table and prints running partition info. |
| `esp-idf/pwm_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESP-IDF project with PWM output (pins: GPIO6 (PWM)). |
| `esp-idf/sh1106_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESP-IDF project with SH1106 OLED (pins: SDA GPIO8, SCL GPIO9). |
| `esp-idf/spi_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESP-IDF project with SPI bus (pins: GPIO11 (SPI); GPIO13 (SPI); GPIO12 (SPI); GPIO10 (SPI)). |
| `esp-idf/ssd1306_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESP-IDF project with SSD1306 OLED (pins: SDA GPIO8, SCL GPIO9). |
| `esp-idf/st7789_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESP-IDF project with ST7789 SPI display (pins: MOSI GPIO11, SCLK GPIO12, CS GPIO10, DC GPIO9, RST GPIO8, BL GPIO7). |
| `esp-idf/touch_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESP-IDF project with capacitive touch input. |
| `esp-idf/uart_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESP-IDF project with UART (pins: GPIO17 (UART); GPIO18 (UART)). |
| `esp-idf/webcamera` | Using an ESP32-S3-Camera Core Board v1.0 board, create an ESP-IDF project that serves a camera web page and MJPEG stream over Wi-Fi. |
| `esp-idf/wifi-softap` | Using an ESP32-S3 board, create an ESP-IDF project that starts a Wi-Fi SoftAP. |
| `esp-idf/ws2812-orange` | Using an ESP32-S3 board, create an ESP-IDF project with WS2812 RGB LED (pins: GPIO48 (WS2812)). |
| `esp-idf/ws2812_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESP-IDF project with WS2812 RGB LED (pins: GPIO48 (WS2812)). |

## Arduino

| Example | Prompt |
|---|---|
| `arduino/adc_demo` | Using an ESP32-S3 DevKitC-1 board, create an Arduino project with analog input (ADC) (pins: GPIO1 (ADC)). |
| `arduino/ble-gatt` | Using an ESP32-S3 board, create an Arduino project that advertises a BLE GATT service and characteristic with a readable/writable value. |
| `arduino/bme280_demo` | Using an ESP32-S3 DevKitC-1 board, create an Arduino project with BME280 temperature/humidity/pressure sensor (pins: SDA GPIO8, SCL GPIO9). |
| `arduino/bmp280_demo` | Using an ESP32-S3 DevKitC-1 board, create an Arduino project with BMP280 temperature/pressure sensor (pins: SDA GPIO8, SCL GPIO9). |
| `arduino/camera-bringup` | Using an ESP32-S3-Camera Core Board v1.0 board, create an Arduino project that probes the OV2640 camera over SCCB and captures JPEG frames. |
| `arduino/chipinfo` | Using a YD-ESP32-S3 Core Board V1.4 board, create an Arduino project that prints chip info (model, revision, MAC, flash size). |
| `arduino/gpio_demo` | Using an ESP32-S3 DevKitC-1 board, create an Arduino project with LED and button (pins: GPIO4 (LED); GPIO5 (BUTTON)). |
| `arduino/i2c_demo` | Using an ESP32-S3 DevKitC-1 board, create an Arduino project with I2C bus (pins: GPIO8 (I2C); GPIO9 (I2C)). |
| `arduino/ili9341_demo` | Using an ESP32-S3 DevKitC-1 board, create an Arduino project with ILI9341 SPI display (pins: MOSI GPIO11, SCLK GPIO12, CS GPIO10, DC GPIO9, RST GPIO8, BL GPIO7). |
| `arduino/meminfo` | Using an ESP32-S3 board, create an Arduino project that prints heap and PSRAM memory statistics. |
| `arduino/mpu6050_demo` | Using an ESP32-S3 DevKitC-1 board, create an Arduino project with MPU6050 motion sensor (pins: SDA GPIO8, SCL GPIO9). |
| `arduino/oled-dht11` | Using a YD-ESP32-S3 Core Board V1.4 board, create an Arduino project with SSD1306 OLED and DHT11 temperature/humidity sensor (pins: GPIO40 (DHT11); SDA GPIO1, SCL GPIO2). |
| `arduino/oled-hello` | Using a YD-ESP32-S3 Core Board V1.4 board, create an Arduino project with SSD1306 OLED (pins: SDA GPIO1, SCL GPIO2). |
| `arduino/oled-light` | Using a YD-ESP32-S3 Core Board V1.4 board, create an Arduino project with SSD1306 OLED and photoresistor (light) module (pins: GPIO40 (LDR_MODULE); SDA GPIO1, SCL GPIO2). |
| `arduino/oled-obstacle` | Using a YD-ESP32-S3 Core Board V1.4 board, create an Arduino project with SSD1306 OLED and IR obstacle sensor (pins: GPIO40 (IR_OBSTACLE); SDA GPIO1, SCL GPIO2). |
| `arduino/oled-pir` | Using a YD-ESP32-S3 Core Board V1.4 board, create an Arduino project with SSD1306 OLED and HC-SR501 PIR motion sensor (pins: GPIO40 (HC-SR501); SDA GPIO1, SCL GPIO2). |
| `arduino/oled-stocks` | Using a YD-ESP32-S3 Core Board V1.4 board, create an Arduino project that fetches stock quotes over Wi-Fi and shows them on an SSD1306 OLED. |
| `arduino/oled-weather` | Using a YD-ESP32-S3 Core Board V1.4 board, create an Arduino project that fetches local weather over Wi-Fi and shows it on an SSD1306 OLED. |
| `arduino/onewire_demo` | Using an ESP32-S3 DevKitC-1 board, create an Arduino project with DS18B20 temperature sensor (pins: GPIO7 (DS18B20)). |
| `arduino/partition-table` | Using an ESP32-S3 board, create an Arduino project that uses a custom partition table and prints running partition info. |
| `arduino/pwm_demo` | Using an ESP32-S3 DevKitC-1 board, create an Arduino project with PWM output (pins: GPIO6 (PWM)). |
| `arduino/sh1106_demo` | Using an ESP32-S3 DevKitC-1 board, create an Arduino project with SH1106 OLED (pins: SDA GPIO8, SCL GPIO9). |
| `arduino/spi_demo` | Using an ESP32-S3 DevKitC-1 board, create an Arduino project with SPI bus (pins: GPIO11 (SPI); GPIO13 (SPI); GPIO12 (SPI); GPIO10 (SPI)). |
| `arduino/ssd1306_demo` | Using an ESP32-S3 DevKitC-1 board, create an Arduino project with SSD1306 OLED (pins: SDA GPIO8, SCL GPIO9). |
| `arduino/st7789_demo` | Using an ESP32-S3 DevKitC-1 board, create an Arduino project with ST7789 SPI display (pins: MOSI GPIO11, SCLK GPIO12, CS GPIO10, DC GPIO9, RST GPIO8, BL GPIO7). |
| `arduino/touch_demo` | Using an ESP32-S3 DevKitC-1 board, create an Arduino project with capacitive touch input. |
| `arduino/uart_demo` | Using an ESP32-S3 DevKitC-1 board, create an Arduino project with UART (pins: GPIO17 (UART); GPIO18 (UART)). |
| `arduino/webcamera` | Using an ESP32-S3-Camera Core Board v1.0 board, create an Arduino project that serves a camera web page and MJPEG stream over Wi-Fi. |
| `arduino/wifi-softap` | Using an ESP32-S3 board, create an Arduino project that starts a Wi-Fi SoftAP. |
| `arduino/ws2812-orange` | Using an ESP32-S3 board, create an Arduino project with WS2812 RGB LED (pins: GPIO48 (WS2812)). |
| `arduino/ws2812_demo` | Using an ESP32-S3 DevKitC-1 board, create an Arduino project with WS2812 RGB LED (pins: GPIO48 (WS2812)). |

## MicroPython

| Example | Prompt |
|---|---|
| `micropython/adc_demo` | Using an ESP32-S3 DevKitC-1 board, create a MicroPython project with analog input (ADC) (pins: GPIO1 (ADC)). |
| `micropython/ble-gatt` | Using an ESP32-S3 board, create a MicroPython project that advertises a BLE GATT service and characteristic with a readable/writable value. |
| `micropython/bme280_demo` | Using an ESP32-S3 DevKitC-1 board, create a MicroPython project with BME280 temperature/humidity/pressure sensor (pins: SDA GPIO8, SCL GPIO9). |
| `micropython/bmp280_demo` | Using an ESP32-S3 DevKitC-1 board, create a MicroPython project with BMP280 temperature/pressure sensor (pins: SDA GPIO8, SCL GPIO9). |
| `micropython/gpio_demo` | Using an ESP32-S3 DevKitC-1 board, create a MicroPython project with LED and button (pins: GPIO4 (LED); GPIO5 (BUTTON)). |
| `micropython/i2c_demo` | Using an ESP32-S3 DevKitC-1 board, create a MicroPython project with I2C bus (pins: GPIO8 (I2C); GPIO9 (I2C)). |
| `micropython/ili9341_demo` | Using an ESP32-S3 DevKitC-1 board, create a MicroPython project with ILI9341 SPI display (pins: MOSI GPIO11, SCLK GPIO12, CS GPIO10, DC GPIO9, RST GPIO8, BL GPIO7). |
| `micropython/mpu6050_demo` | Using an ESP32-S3 DevKitC-1 board, create a MicroPython project with MPU6050 motion sensor (pins: SDA GPIO8, SCL GPIO9). |
| `micropython/onewire_demo` | Using an ESP32-S3 DevKitC-1 board, create a MicroPython project with DS18B20 temperature sensor (pins: GPIO7 (DS18B20)). |
| `micropython/pwm_demo` | Using an ESP32-S3 DevKitC-1 board, create a MicroPython project with PWM output (pins: GPIO6 (PWM)). |
| `micropython/sh1106_demo` | Using an ESP32-S3 DevKitC-1 board, create a MicroPython project with SH1106 OLED (pins: SDA GPIO8, SCL GPIO9). |
| `micropython/spi_demo` | Using an ESP32-S3 DevKitC-1 board, create a MicroPython project with SPI bus (pins: GPIO11 (SPI); GPIO13 (SPI); GPIO12 (SPI); GPIO10 (SPI)). |
| `micropython/ssd1306_demo` | Using an ESP32-S3 DevKitC-1 board, create a MicroPython project with SSD1306 OLED (pins: SDA GPIO8, SCL GPIO9). |
| `micropython/st7789_demo` | Using an ESP32-S3 DevKitC-1 board, create a MicroPython project with ST7789 SPI display (pins: MOSI GPIO11, SCLK GPIO12, CS GPIO10, DC GPIO9, RST GPIO8, BL GPIO7). |
| `micropython/touch_demo` | Using an ESP32-S3 DevKitC-1 board, create a MicroPython project with capacitive touch input. |
| `micropython/uart_demo` | Using an ESP32-S3 DevKitC-1 board, create a MicroPython project with UART (pins: GPIO17 (UART); GPIO18 (UART)). |
| `micropython/wifi-softap` | Using an ESP32-S3 board, create a MicroPython project that starts a Wi-Fi SoftAP. |
| `micropython/ws2812_demo` | Using an ESP32-S3 DevKitC-1 board, create a MicroPython project with WS2812 RGB LED (pins: GPIO48 (WS2812)). |

## ESPHome

| Example | Prompt |
|---|---|
| `esphome/adc_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESPHome project with analog input (ADC) (pins: GPIO1 (ADC)). |
| `esphome/esp32s3_camera` | Using an ESP32-S3-Camera Core Board v1.0 board, create an ESPHome project that exposes the OV2640 camera to Home Assistant. |
| `esphome/gpio_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESPHome project with LED and button (pins: GPIO4 (LED); GPIO5 (BUTTON)). |
| `esphome/i2c_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESPHome project with I2C bus (pins: GPIO8 (I2C); GPIO9 (I2C)). |
| `esphome/oled_light` | Using a YD-ESP32-S3 Core Board V1.4 board, create an ESPHome project that reads a photoresistor light module and shows its state on an SSD1306 OLED. |
| `esphome/onewire_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESPHome project with DS18B20 temperature sensor (pins: GPIO7 (DS18B20)). |
| `esphome/pwm_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESPHome project with PWM output (pins: GPIO6 (PWM)). |
| `esphome/spi_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESPHome project with SPI bus (pins: GPIO11 (SPI); GPIO13 (SPI); GPIO12 (SPI); GPIO10 (SPI)). |
| `esphome/uart_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESPHome project with UART (pins: GPIO17 (UART); GPIO18 (UART)). |
| `esphome/ws2812_demo` | Using an ESP32-S3 DevKitC-1 board, create an ESPHome project with WS2812 RGB LED (pins: GPIO48 (WS2812)). |
| `esphome/ws2812_ha` | Using a YD-ESP32-S3 Core Board V1.4 board, create an ESPHome project that controls a WS2812 RGB LED from Home Assistant. |
| `esphome/ws2812_homeassistant` | Using a YD-ESP32-S3 Core Board V1.4 board, create an ESPHome project that controls a WS2812 RGB LED from Home Assistant. |
