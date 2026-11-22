"""Supported raw buses and device generator kinds."""

RAW_BUSES = {"gpio", "i2c", "spi", "uart", "pwm", "adc", "onewire"}

DEVICE_KINDS = {
    "ws2812",
    "neopixel",
    "ssd1306",
    "sh1106",
    "st7789",
    "ili9341",
    "bme280",
    "bmp280",
    "mpu6050",
    "ble_gatt",
    "camera",
    "touch",
}

ALIASES = {
    "neopixel": "ws2812",
    "sh1106": "ssd1306",
    "ili9341": "st7789",
    "bmp280": "bme280",
    "ble": "ble_gatt",
    "ble_server": "ble_gatt",
    "cam": "camera",
    "dvp": "camera",
    "camera_dvp": "camera",
    "touchpad": "touch",
    "touch_pad": "touch",
    "cap_touch": "touch",
}


def normalize_kind(kind: str) -> str:
    value = str(kind or "").strip().lower()
    return ALIASES.get(value, value)
