import machine
import time
import neopixel

# Pin definitions
PIN_WS2812_DATA = 48

ws2812 = neopixel.NeoPixel(machine.Pin(48), 1)

print("Starting ws2812_demo")
ws2812[0] = (0, 255, 0)
ws2812.write()
print("WS2812 RGB(0,255,0)")

while True:
    time.sleep(2)
    print("LED=on")
