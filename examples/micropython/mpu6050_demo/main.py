import machine
import time
import mpu6050

# Pin definitions

sensor = None

print("Starting mpu6050_demo")
i2c = machine.I2C(0, sda=machine.Pin(8), scl=machine.Pin(9))
try:
    sensor = mpu6050.MPU6050(i2c, addr=0x68)
    print("MPU6050 init OK")
except Exception as exc:
    print("MPU6050 init failed:", exc)

while True:
    if sensor:
        try:
            ax, ay, az = sensor.read_accel()
            print("MPU6050 ax=%.2f ay=%.2f az=%.2f" % (ax, ay, az))
        except OSError as exc:
            print("MPU6050 read failed:", exc)
            sensor = None
    time.sleep(2)
