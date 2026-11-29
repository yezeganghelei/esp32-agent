import machine
import time
import st7789

# Pin definitions

print("Starting st7789_demo")
spi = machine.SPI(1, baudrate=10000000, polarity=0, phase=0, sck=machine.Pin(12), mosi=machine.Pin(11), miso=machine.Pin(13))
try:
    display = st7789.ST7789(spi, 240, 320, cs=machine.Pin(10), dc=machine.Pin(9), rst=machine.Pin(8), bl=machine.Pin(7))
    display.init()
    display.fill(0)
    display.text("ESP32-Agent", 0, 0, st7789.WHITE)
    display.show()
    print("ST7789 init OK")
except Exception as exc:
    print("ST7789 init failed:", exc)

while True:
    time.sleep_ms(2000)
