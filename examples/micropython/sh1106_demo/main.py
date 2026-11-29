import machine
import time
import sh1106

# Pin definitions

print("Starting sh1106_demo")
i2c = machine.I2C(0, sda=machine.Pin(8), scl=machine.Pin(9))
try:
    display = sh1106.SH1106_I2C(128, 64, i2c, addr=0x3C)
    display.fill(0)
    display.text("ESP32-Agent", 0, 0, 1)
    display.show()
    print("SH1106 init OK")
except Exception as exc:
    print("SH1106 init failed:", exc)

while True:
    time.sleep_ms(2000)
