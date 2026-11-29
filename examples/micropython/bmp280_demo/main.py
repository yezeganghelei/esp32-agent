import machine
import time
import bmp280

# Pin definitions

sensor = None

print("Starting bmp280_demo")
i2c = machine.I2C(0, sda=machine.Pin(8), scl=machine.Pin(9))
try:
    sensor = bmp280.BMP280(i2c=i2c, address=0x76)
    print("BMP280 init OK")
except Exception as exc:
    print("BMP280 init failed:", exc)

while True:
    if sensor:
        try:
            values = sensor.read_compensated_data()
            print("BMP280 values:", values)
        except OSError as exc:
            print("BMP280 read failed:", exc)
            sensor = None
    time.sleep(2)
