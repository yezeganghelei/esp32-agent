import machine
import time

# Pin definitions
PIN_LED = 4
PIN_BUTTON = 5

print("Starting gpio_demo")
gpio_out_4 = machine.Pin(PIN_LED, machine.Pin.OUT, value=0)
gpio_in_5 = machine.Pin(PIN_BUTTON, machine.Pin.IN, machine.Pin.PULL_UP)
print("GPIO outputs/inputs configured")

while True:
    time.sleep_ms(2000)
