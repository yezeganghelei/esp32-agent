import json
from pathlib import Path

import pytest

from esp32_agent.codegen import UnsupportedCapabilityError, generate_project_result
from esp32_agent.facts import load_chip
from esp32_agent.models import DeviceSpec, PinAssignment, ProjectSpec

ROOT = Path(__file__).resolve().parents[1]
CHIP = load_chip("esp32s3")


def _generate(name, pins=None, devices=None):
    spec = ProjectSpec(
        target="esp32s3",
        framework="micropython",
        name=name,
        pins=pins or [],
        devices=devices or [],
    )
    return generate_project_result(spec, CHIP)


def test_micropython_gpio():
    result = _generate(
        "gpio_demo",
        pins=[
            PinAssignment(gpio=4, function="LED", protocol_bus="gpio", direction="output"),
            PinAssignment(gpio=5, function="BUTTON", protocol_bus="gpio", direction="input"),
        ],
    )
    main = result.files["main.py"]
    assert "import machine" in main
    assert 'print("Starting gpio_demo")' in main
    assert "machine.Pin(PIN_LED, machine.Pin.OUT" in main
    assert "machine.Pin(PIN_BUTTON, machine.Pin.IN" in main
    assert "mpremote" in result.files["README.md"]


def test_micropython_i2c():
    result = _generate(
        "i2c_demo",
        pins=[
            PinAssignment(gpio=8, function="SDA", protocol_bus="i2c", direction="inout"),
            PinAssignment(gpio=9, function="SCL", protocol_bus="i2c", direction="output"),
        ],
    )
    main = result.files["main.py"]
    assert "machine.I2C(0, sda=machine.Pin(PIN_SDA)" in main
    assert "i2c.scan()" in main


def test_micropython_spi():
    result = _generate(
        "spi_demo",
        pins=[
            PinAssignment(gpio=11, function="MOSI", protocol_bus="spi"),
            PinAssignment(gpio=13, function="MISO", protocol_bus="spi"),
            PinAssignment(gpio=12, function="SCLK", protocol_bus="spi"),
            PinAssignment(gpio=10, function="CS", protocol_bus="spi"),
        ],
    )
    main = result.files["main.py"]
    assert "machine.SPI(2" in main
    assert "spi_cs = machine.Pin(PIN_CS" in main


def test_micropython_uart_pwm_adc_onewire():
    spec = ProjectSpec(
        target="esp32s3",
        framework="micropython",
        name="mixed",
        pins=[
            PinAssignment(gpio=17, function="TX", protocol_bus="uart"),
            PinAssignment(gpio=18, function="RX", protocol_bus="uart"),
            PinAssignment(gpio=6, function="PWM", protocol_bus="pwm"),
            PinAssignment(gpio=1, function="ADC", protocol_bus="adc"),
            PinAssignment(gpio=7, function="DQ", protocol_bus="onewire"),
        ],
    )
    main = generate_project_result(spec, CHIP).files["main.py"]
    assert "machine.UART(1" in main
    assert "machine.PWM(machine.Pin(PIN_PWM)" in main
    assert "PWM GPIO6" in main
    assert "machine.ADC(machine.Pin(PIN_ADC))" in main
    assert "1-Wire bus on GPIO" in main


def test_micropython_ws2812():
    result = _generate(
        "ws2812_demo",
        pins=[
            PinAssignment(
                gpio=48,
                function="WS2812_DATA",
                protocol_bus="ws2812",
                device="WS2812",
                direction="output",
            )
        ],
        devices=[
            DeviceSpec(
                kind="ws2812",
                pins={"data": 48},
                params={"color": [0, 255, 0]},
            )
        ],
    )
    main = result.files["main.py"]
    assert "import neopixel" in main
    assert "neopixel.NeoPixel(machine.Pin(48), 1)" in main
    assert "ws2812[0] = (0, 255, 0)" in main


def test_micropython_rejects_unsupported_device():
    spec = ProjectSpec(
        target="esp32s3",
        framework="micropython",
        name="camera",
        devices=[DeviceSpec(kind="camera", pins={})],
    )
    with pytest.raises(UnsupportedCapabilityError):
        generate_project_result(spec, CHIP)


@pytest.mark.parametrize(
    "kind,pins,params,drivers,markers",
    [
        ("ssd1306", {"sda": 8, "scl": 9}, {"address": 60}, ["lib/ssd1306.py"], ["SSD1306_I2C", "SSD1306 init failed"]),
        ("sh1106", {"sda": 8, "scl": 9}, {"address": 60}, ["lib/sh1106.py"], ["SH1106_I2C", "SH1106 init failed"]),
        ("st7789", {"mosi": 11, "sclk": 12, "cs": 10, "dc": 9, "rst": 8, "bl": 7}, {"width": 240, "height": 320}, ["lib/st7789.py"], ["ST7789", "ST7789 init failed"]),
        ("ili9341", {"mosi": 11, "sclk": 12, "cs": 10, "dc": 9, "rst": 8, "bl": 7}, {"width": 240, "height": 320}, ["lib/ili9341.py"], ["ILI9341", "ILI9341 init failed"]),
        ("bme280", {"sda": 8, "scl": 9}, {"address": 118}, ["lib/bme280.py"], ["BME280", "read_compensated_data"]),
        ("bmp280", {"sda": 8, "scl": 9}, {"address": 118}, ["lib/bme280.py", "lib/bmp280.py"], ["BMP280", "read_compensated_data"]),
        ("mpu6050", {"sda": 8, "scl": 9}, {"address": 104}, ["lib/mpu6050.py"], ["MPU6050", "read_accel"]),
        ("touch", {}, {"channels": [4, 5, 6]}, [], ["machine.TouchPad", "touch CH%d raw="]),
    ],
)
def test_micropython_p2_devices(kind, pins, params, drivers, markers):
    spec = ProjectSpec(
        target="esp32s3",
        framework="micropython",
        name=kind,
        devices=[DeviceSpec(kind=kind, pins=pins, params=params)],
    )
    result = generate_project_result(spec, CHIP)
    main = result.files["main.py"]
    for driver in drivers:
        assert driver in result.files
    for marker in markers:
        assert marker in main
    if kind == "touch":
        assert "Touch pads:" in main


def test_device_specs_generate_micropython():
    names = (
        "ssd1306_demo",
        "sh1106_demo",
        "st7789_demo",
        "ili9341_demo",
        "bme280_demo",
        "bmp280_demo",
        "mpu6050_demo",
        "touch_demo",
    )
    for name in names:
        data = json.loads((ROOT / "examples" / "specs" / f"{name}.json").read_text(encoding="utf-8"))
        spec = ProjectSpec.from_dict(data)
        spec.framework = "micropython"
        result = generate_project_result(spec, CHIP)
        assert "main.py" in result.files, name
        if name != "touch_demo":
            assert any(path.startswith("lib/") for path in result.files), name

SIMPLE_SPECS = (
    "gpio_demo",
    "i2c_demo",
    "spi_demo",
    "uart_demo",
    "pwm_demo",
    "adc_demo",
    "onewire_demo",
    "ws2812_demo",
)


def test_simple_project_specs_generate_micropython():
    for name in SIMPLE_SPECS:
        data = json.loads((ROOT / "examples" / "specs" / f"{name}.json").read_text(encoding="utf-8"))
        spec = ProjectSpec.from_dict(data)
        spec.framework = "micropython"
        result = generate_project_result(spec, CHIP)
        assert "main.py" in result.files, name
        assert 'print("Starting ' in result.files["main.py"], name
