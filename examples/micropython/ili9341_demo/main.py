import machine
import time
import ili9341

# Pin definitions

print("Starting ili9341_demo")
spi = machine.SPI(1, baudrate=10000000, polarity=0, phase=0, sck=machine.Pin(12), mosi=machine.Pin(11), miso=machine.Pin(13))
try:
    display = ili9341.ILI9341(spi, 240, 320, cs=machine.Pin(10), dc=machine.Pin(9), rst=machine.Pin(8), bl=machine.Pin(7))
    display.init()
    display.fill(0)
    display.text("ESP32-Agent", 0, 0, ili9341.WHITE)
    display.show()
    print("ILI9341 init OK")
except Exception as exc:
    print("ILI9341 init failed:", exc)

while True:
    time.sleep_ms(2000)
