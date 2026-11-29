import machine
import time

# Pin definitions
PIN_SDA = 8
PIN_SCL = 9

print("Starting i2c_demo")
i2c = machine.I2C(0, sda=machine.Pin(PIN_SDA), scl=machine.Pin(PIN_SCL), freq=400000)
print("I2C SDA=%d SCL=%d scan=%s" % (PIN_SDA, PIN_SCL, i2c.scan()))

while True:
    time.sleep_ms(2000)
