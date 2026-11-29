import machine
import time

# Pin definitions
PIN_ONEWIRE = 7

print("Starting onewire_demo")
onewire = machine.Pin(PIN_ONEWIRE, machine.Pin.IN, machine.Pin.PULL_UP)
print("1-Wire bus on GPIO%d (device driver Phase 2)" % PIN_ONEWIRE)

while True:
    time.sleep_ms(2000)
