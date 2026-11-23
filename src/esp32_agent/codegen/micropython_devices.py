"""MicroPython fragments for P2 devices (display + sensors)."""

from __future__ import annotations

from typing import Dict, Optional

from .micropython_drivers import driver_files
from .fragment import CodeFragment, GenerationContext

_I2C_SKILL = "skills/corpus/esp32-agent-skills/esp32-i2c-sensors/SKILL.md"
_DISPLAY_SKILL = "skills/corpus/esp32-agent-skills/esp32-lvgl-and-displays/SKILL.md"


def _pin(ctx: GenerationContext, role: str, default: int) -> int:
    return int((ctx.device.pins or {}).get(role, default))


def _optional_pin(ctx: GenerationContext, role: str) -> Optional[int]:
    value = (ctx.device.pins or {}).get(role)
    return None if value is None else int(value)


def _i2c_pins(ctx: GenerationContext):
    return _pin(ctx, "sda", 8), _pin(ctx, "scl", 9)


def _i2c_init(sda: int, scl: int) -> str:
    return (
        f"i2c = machine.I2C(0, sda=machine.Pin({sda}), "
        f"scl=machine.Pin({scl}))"
    )


def _ssd1306(ctx: GenerationContext, kind: str) -> CodeFragment:
    frag = CodeFragment()
    sda, scl = _i2c_pins(ctx)
    params = ctx.device.params or {}
    address = int(params.get("address", 0x3C))
    width = int(params.get("width", 128))
    height = int(params.get("height", 64))
    module = "ssd1306" if kind == "ssd1306" else "sh1106"
    cls = "SSD1306_I2C" if kind == "ssd1306" else "SH1106_I2C"
    label = "SSD1306" if kind == "ssd1306" else "SH1106"
    frag.includes.append(f"import {module}")
    frag.micropython_files.update(driver_files(f"{module}.py"))
    frag.setup.extend(
        [
            _i2c_init(sda, scl),
            "try:",
            f"    display = {module}.{cls}({width}, {height}, i2c, addr=0x{address:02X})",
            "    display.fill(0)",
            '    display.text("ESP32-Agent", 0, 0, 1)',
            "    display.show()",
            f'    print("{label} init OK")',
            "except Exception as exc:",
            f'    print("{label} init failed:", exc)',
        ]
    )
    frag.references.append(_DISPLAY_SKILL)
    return frag


def _spi_display(ctx: GenerationContext, kind: str) -> CodeFragment:
    frag = CodeFragment()
    params = ctx.device.params or {}
    width = int(params.get("width", 240))
    height = int(params.get("height", 320))
    mosi = _pin(ctx, "mosi", 11)
    miso = _pin(ctx, "miso", 13)
    sclk = _pin(ctx, "sclk", 12)
    cs = _pin(ctx, "cs", 10)
    dc = _pin(ctx, "dc", 9)
    rst = _optional_pin(ctx, "rst")
    bl = _optional_pin(ctx, "bl")
    module = "st7789" if kind == "st7789" else "ili9341"
    cls = "ST7789" if kind == "st7789" else "ILI9341"
    label = module.upper()
    args = (
        f"spi, {width}, {height}, cs=machine.Pin({cs}), "
        f"dc=machine.Pin({dc})"
    )
    if rst is not None:
        args += f", rst=machine.Pin({rst})"
    if bl is not None:
        args += f", bl=machine.Pin({bl})"
    frag.includes.append(f"import {module}")
    frag.micropython_files.update(driver_files(f"{module}.py"))
    frag.setup.extend(
        [
            f"spi = machine.SPI(1, baudrate=10000000, polarity=0, phase=0, "
            f"sck=machine.Pin({sclk}), mosi=machine.Pin({mosi}), "
            f"miso=machine.Pin({miso}))",
            "try:",
                        f"    display = {module}.{cls}({args})",
            "    display.init()",
            "    display.fill(0)",
            f'    display.text("ESP32-Agent", 0, 0, {module}.WHITE)',
            "    display.show()",
            f'    print("{label} init OK")',
            "except Exception as exc:",
            f'    print("{label} init failed:", exc)',
        ]
    )
    frag.references.append(_DISPLAY_SKILL)
    return frag


def _bme280(ctx: GenerationContext, kind: str) -> CodeFragment:
    frag = CodeFragment()
    sda, scl = _i2c_pins(ctx)
    address = int((ctx.device.params or {}).get("address", 0x76))
    module = "bme280" if kind == "bme280" else "bmp280"
    cls = "BME280" if kind == "bme280" else "BMP280"
    label = module.upper()
    drivers = ("bme280.py",) if kind == "bme280" else ("bme280.py", "bmp280.py")
    frag.includes.append(f"import {module}")
    frag.globals.append("sensor = None")
    frag.micropython_files.update(driver_files(*drivers))
    frag.setup.extend(
        [
            _i2c_init(sda, scl),
            "try:",
            f"    sensor = {module}.{cls}(i2c=i2c, address=0x{address:02X})",
            f'    print("{label} init OK")',
            "except Exception as exc:",
            f'    print("{label} init failed:", exc)',
        ]
    )
    frag.loop.extend(
        [
            "if sensor:",
            "    try:",
            "        values = sensor.read_compensated_data()",
            f'        print("{label} values:", values)',
            "    except OSError as exc:",
            f'        print("{label} read failed:", exc)',
            "        sensor = None",
            "time.sleep(2)",
        ]
    )
    frag.references.append(_I2C_SKILL)
    return frag


def _mpu6050(ctx: GenerationContext) -> CodeFragment:
    frag = CodeFragment()
    sda, scl = _i2c_pins(ctx)
    address = int((ctx.device.params or {}).get("address", 0x68))
    frag.includes.append("import mpu6050")
    frag.globals.append("sensor = None")
    frag.micropython_files.update(driver_files("mpu6050.py"))
    frag.setup.extend(
        [
            _i2c_init(sda, scl),
            "try:",
            f"    sensor = mpu6050.MPU6050(i2c, addr=0x{address:02X})",
            '    print("MPU6050 init OK")',
            "except Exception as exc:",
            '    print("MPU6050 init failed:", exc)',
        ]
    )
    frag.loop.extend(
        [
            "if sensor:",
            "    try:",
            "        ax, ay, az = sensor.read_accel()",
            '        print("MPU6050 ax=%.2f ay=%.2f az=%.2f" % (ax, ay, az))',
            "    except OSError as exc:",
            '        print("MPU6050 read failed:", exc)',
            "        sensor = None",
            "time.sleep(2)",
        ]
    )
    frag.references.append(_I2C_SKILL)
    return frag


def _touch(ctx: GenerationContext) -> CodeFragment:
    frag = CodeFragment()
    channels = (ctx.device.params or {}).get("channels", [4, 5, 6])
    if not isinstance(channels, (list, tuple)):
        raise ValueError("touch params.channels must be a list")
    channel_tuple = "(" + ", ".join(str(int(c)) for c in channels) + ",)"
    frag.globals.append("touch_pads = []")
    frag.setup.extend(
        [
            f"for channel in {channel_tuple}:",
            "    try:",
            "        touch_pads.append((channel, machine.TouchPad(machine.Pin(channel))))",
            "    except Exception as exc:",
            '        print("TouchPad channel %d init failed:" % channel, exc)',
        ]
    )
    frag.setup.append('print("Touch pads:", len(touch_pads))')
    frag.loop.extend(
        [
            "if touch_pads:",
            "    for channel, pad in touch_pads:",
            "        try:",
            '            print("touch CH%d raw=%d" % (channel, pad.read()))',
            "        except Exception as exc:",
            '            print("touch CH%d read failed:" % channel, exc)',
            "time.sleep_ms(500)",
        ]
    )
    return frag


_BUILDERS = {
    "ssd1306": lambda ctx: _ssd1306(ctx, "ssd1306"),
    "sh1106": lambda ctx: _ssd1306(ctx, "sh1106"),
    "st7789": lambda ctx: _spi_display(ctx, "st7789"),
    "ili9341": lambda ctx: _spi_display(ctx, "ili9341"),
    "bme280": lambda ctx: _bme280(ctx, "bme280"),
    "bmp280": lambda ctx: _bme280(ctx, "bmp280"),
    "mpu6050": _mpu6050,
    "touch": _touch,
}


def build_fragment(kind: str, ctx: GenerationContext) -> CodeFragment:
    builder = _BUILDERS.get(kind)
    if builder is None:
        raise NotImplementedError(f"MicroPython device not supported: {kind}")
    return builder(ctx)
