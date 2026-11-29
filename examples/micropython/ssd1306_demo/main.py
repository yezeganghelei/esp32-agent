import machine
import time
import ssd1306

# Pin definitions

print("Starting ssd1306_demo")
i2c = machine.I2C(0, sda=machine.Pin(8), scl=machine.Pin(9))
try:
    display = ssd1306.SSD1306_I2C(128, 64, i2c, addr=0x3C)
    display.fill(0)
    display.text("ESP32-Agent", 0, 0, 1)
    display.show()
    print("SSD1306 init OK")
except Exception as exc:
    print("SSD1306 init failed:", exc)

while True:
    time.sleep_ms(2000)
