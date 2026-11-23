"""Minimal MPU6050 I2C driver (MicroPython)."""

import struct
import time


class MPU6050:
    def __init__(self, i2c, addr=0x68):
        self.i2c = i2c
        self.addr = addr
        # Wake up, +/-2g, +/-250 dps.
        self.i2c.writeto_mem(self.addr, 0x6B, b"\x00")
        self.i2c.writeto_mem(self.addr, 0x1C, b"\x00")
        self.i2c.writeto_mem(self.addr, 0x1B, b"\x00")
        time.sleep_ms(20)

    def who_am_i(self):
        return self.i2c.readfrom_mem(self.addr, 0x75, 1)[0]

    def read_accel(self):
        data = self.i2c.readfrom_mem(self.addr, 0x3B, 6)
        ax, ay, az = struct.unpack(">hhh", data)
        return ax / 16384.0, ay / 16384.0, az / 16384.0

    def read_gyro(self):
        data = self.i2c.readfrom_mem(self.addr, 0x43, 6)
        gx, gy, gz = struct.unpack(">hhh", data)
        return gx / 131.0, gy / 131.0, gz / 131.0

    def read_temp(self):
        data = self.i2c.readfrom_mem(self.addr, 0x41, 2)
        raw = struct.unpack(">h", data)[0]
        return raw / 340.0 + 36.53
