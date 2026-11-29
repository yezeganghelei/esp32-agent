"""Minimal ST7789 SPI display driver (MicroPython, framebuf RGB565)."""

import framebuf
import struct
import time

BLACK = 0x0000
WHITE = 0xFFFF
RED = 0xF800
GREEN = 0x07E0
BLUE = 0x001F


class ST7789(framebuf.FrameBuffer):
    def __init__(self, spi, width, height, cs, dc, rst=None, bl=None):
        self.spi = spi
        self.width = width
        self.height = height
        self.cs = cs
        self.dc = dc
        self.rst = rst
        self.bl = bl
        self.buf = bytearray(width * height * 2)
        super().__init__(self.buf, width, height, framebuf.RGB565)
        self.cs.value(1)
        if self.bl is not None:
            self.bl.value(1)

    def _cmd(self, cmd, data=b""):
        self.cs.value(0)
        self.dc.value(0)
        self.spi.write(bytes([cmd]))
        if data:
            self.dc.value(1)
            self.spi.write(data)
        self.cs.value(1)

    def init(self):
        if self.rst is not None:
            self.rst.value(0)
            time.sleep_ms(20)
            self.rst.value(1)
            time.sleep_ms(120)
        self._cmd(0x01)
        time.sleep_ms(150)
        self._cmd(0x11)
        time.sleep_ms(120)
        self._cmd(0x3A, b"\x55")
        self._cmd(0x36, b"\x00")
        self._cmd(0x21)
        self._cmd(0x13)
        self._cmd(0x29)
        time.sleep_ms(20)

    def show(self):
        self._cmd(0x2A, struct.pack(">HH", 0, self.width - 1))
        self._cmd(0x2B, struct.pack(">HH", 0, self.height - 1))
        self._cmd(0x2C)
        self.cs.value(0)
        self.dc.value(1)
        self.spi.write(self.buf)
        self.cs.value(1)
