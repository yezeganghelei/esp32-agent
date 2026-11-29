import machine
import time
import bme280

# Pin definitions

sensor = None

print("Starting bme280_demo")
i2c = machine.I2C(0, sda=machine.Pin(8), scl=machine.Pin(9))
try:
    sensor = bme280.BME280(i2c=i2c, address=0x76)
    print("BME280 init OK")
except Exception as exc:
    print("BME280 init failed:", exc)

while True:
    if sensor:
        try:
            values = sensor.read_compensated_data()
            print("BME280 values:", values)
        except OSError as exc:
            print("BME280 read failed:", exc)
            sensor = None
    time.sleep(2)
