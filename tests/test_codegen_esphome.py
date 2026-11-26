import json
from pathlib import Path

import pytest
import yaml

from esp32_agent.codegen import UnsupportedCapabilityError, generate_project_result
from esp32_agent.facts import load_chip
from esp32_agent.models import DeviceSpec, PinAssignment, ProjectSpec

ROOT = Path(__file__).resolve().parents[1]
CHIP = load_chip("esp32s3")
P1_SPECS = (
    "adc_demo",
    "gpio_demo",
    "i2c_demo",
    "onewire_demo",
    "pwm_demo",
    "spi_demo",
    "uart_demo",
    "ws2812_demo",
)


def _generate(name, pins=None, devices=None):
    spec = ProjectSpec(
        target="esp32s3",
        framework="esphome",
        name=name,
        pins=pins or [],
        devices=devices or [],
    )
    result = generate_project_result(spec, CHIP)
    return yaml.safe_load(result.files[f"{name}.yaml"])


def test_esphome_gpio():
    data = _generate(
        "gpio_demo",
        pins=[
            PinAssignment(gpio=4, function="LED", protocol_bus="gpio", direction="output"),
            PinAssignment(gpio=5, function="BUTTON", protocol_bus="gpio", direction="input"),
        ],
    )
    assert data["esp32"]["board"] == "esp32-s3-devkitc-1"
    assert data["esp32"]["framework"]["type"] == "esp-idf"
    assert data["output"][0]["pin"] == "GPIO4"
    assert data["binary_sensor"][0]["pin"]["number"] == "GPIO5"


def test_esphome_i2c():
    data = _generate(
        "i2c_demo",
        pins=[
            PinAssignment(gpio=8, function="SDA", protocol_bus="i2c"),
            PinAssignment(gpio=9, function="SCL", protocol_bus="i2c"),
        ],
    )
    assert data["i2c"] == {"sda": "GPIO8", "scl": "GPIO9", "scan": True}


def test_esphome_spi_uart_pwm_adc_onewire():
    data = _generate(
        "mixed",
        pins=[
            PinAssignment(gpio=11, function="MOSI", protocol_bus="spi"),
            PinAssignment(gpio=13, function="MISO", protocol_bus="spi"),
            PinAssignment(gpio=12, function="SCLK", protocol_bus="spi"),
            PinAssignment(gpio=10, function="CS", protocol_bus="spi"),
            PinAssignment(gpio=17, function="TX", protocol_bus="uart"),
            PinAssignment(gpio=18, function="RX", protocol_bus="uart"),
            PinAssignment(gpio=6, function="PWM", protocol_bus="pwm"),
            PinAssignment(gpio=1, function="ADC", protocol_bus="adc"),
            PinAssignment(gpio=7, function="DQ", protocol_bus="onewire"),
        ],
    )
    assert data["spi"]["clk_pin"] == "GPIO12"
    assert data["spi"]["mosi_pin"] == "GPIO11"
    assert data["spi"]["miso_pin"] == "GPIO13"
    assert data["uart"]["tx_pin"] == "GPIO17"
    assert data["uart"]["rx_pin"] == "GPIO18"
    assert any(item["platform"] == "ledc" for item in data["output"])
    assert data["sensor"][0]["platform"] == "adc"
    assert data["one_wire"][0]["pin"] == "GPIO7"


def test_esphome_ws2812():
    data = _generate(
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
    assert data["light"][0]["platform"] == "esp32_rmt_led_strip"
    assert data["light"][0]["pin"] == "GPIO48"
    assert data["light"][0]["chipset"] == "WS2812"
    assert data["esphome"]["on_boot"][0]["light.turn_on"]["green"] == "100%"


def test_esphome_rejects_unsupported_device():
    spec = ProjectSpec(
        target="esp32s3",
        framework="esphome",
        name="bme",
        devices=[DeviceSpec(kind="bme280", pins={"sda": 8, "scl": 9})],
    )
    with pytest.raises(UnsupportedCapabilityError):
        generate_project_result(spec, CHIP)


def test_p1_specs_generate_esphome():
    for name in P1_SPECS:
        data = json.loads(
            (ROOT / "examples" / "specs" / f"{name}.json").read_text(encoding="utf-8")
        )
        spec = ProjectSpec.from_dict(data)
        spec.framework = "esphome"
        result = generate_project_result(spec, CHIP)
        assert f"{name}.yaml" in result.files
        parsed = yaml.safe_load(result.files[f"{name}.yaml"])
        assert parsed["esphome"]["name"]
        assert parsed["esp32"]["board"]
