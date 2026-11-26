"""ESPHome YAML emitter (P1: buses/GPIO/WS2812)."""

from __future__ import annotations

import re
from typing import Any, Dict, List

import yaml

from ..models import Chip, ProjectSpec
from . import common
from .esphome_fragment import EsphomeFragment
from .fragment import GenerationContext
from .generators import generator_for


def _esphome_name(name: str) -> str:
    value = re.sub(r"[^a-z0-9_]+", "_", str(name).lower()).strip("_")
    if not value:
        value = "esp32_app"
    if value[0].isdigit():
        value = "esp32_" + value
    return value


def _gpio(gpio: int) -> str:
    return f"GPIO{int(gpio)}"


def _device_fragments(spec: ProjectSpec, chip: Chip) -> EsphomeFragment:
    symbols = common.pin_symbols(spec.pins)
    fragments: List[EsphomeFragment] = []
    for device in spec.devices:
        generator = generator_for(device)
        if generator is None:
            continue
        fragments.append(
            generator.esphome(GenerationContext(spec, chip, device, symbols))
        )
    return EsphomeFragment.merge(fragments)


def generate(spec: ProjectSpec, chip: Chip) -> Dict[str, str]:
    cats = common.categorize(spec)
    roles = common.roles(spec)
    fragment = _device_fragments(spec, chip)

    board = common.pio_board(spec.target, spec.board)
    config: Dict[str, Any] = {
        "esphome": {
            "name": _esphome_name(spec.name),
            "friendly_name": spec.name,
        },
        "esp32": {
            "board": board,
            "framework": {"type": "esp-idf"},
        },
        "logger": {"level": "INFO"},
    }

    if cats["i2c"] and roles["sda"] and roles["scl"]:
        config["i2c"] = {
            "sda": _gpio(roles["sda"].gpio),
            "scl": _gpio(roles["scl"].gpio),
            "scan": True,
        }

    if cats["spi"] and roles["mosi"] and roles["miso"] and roles["sclk"]:
        config["spi"] = {
            "clk_pin": _gpio(roles["sclk"].gpio),
            "mosi_pin": _gpio(roles["mosi"].gpio),
            "miso_pin": _gpio(roles["miso"].gpio),
        }

    if cats["uart"] and roles["tx"] and roles["rx"]:
        config["uart"] = {
            "id": "uart_bus",
            "tx_pin": _gpio(roles["tx"].gpio),
            "rx_pin": _gpio(roles["rx"].gpio),
            "baud_rate": 115200,
        }

    outputs: List[Dict[str, Any]] = []
    for pin in cats["gpio_output"]:
        outputs.append(
            {
                "platform": "gpio",
                "pin": _gpio(pin.gpio),
                "id": f"gpio_out_{pin.gpio}",
            }
        )
    for pin in cats["pwm"]:
        outputs.append(
            {
                "platform": "ledc",
                "pin": _gpio(pin.gpio),
                "frequency": "1000Hz",
                "id": f"pwm_{pin.gpio}",
            }
        )
    if roles["cs"]:
        outputs.append(
            {
                "platform": "gpio",
                "pin": _gpio(roles["cs"].gpio),
                "id": "spi_cs",
            }
        )
    if outputs:
        config["output"] = outputs

    inputs: List[Dict[str, Any]] = []
    for pin in cats["gpio_input"]:
        mode = "INPUT"
        if (pin.pull or "").lower() in ("up", "external_up"):
            mode = "INPUT_PULLUP"
        inputs.append(
            {
                "platform": "gpio",
                "pin": {"number": _gpio(pin.gpio), "mode": mode},
                "name": f"GPIO{pin.gpio}",
            }
        )
    if inputs:
        config["binary_sensor"] = inputs

    sensors: List[Dict[str, Any]] = []
    for pin in cats["adc"]:
        sensors.append(
            {
                "platform": "adc",
                "pin": _gpio(pin.gpio),
                "name": f"ADC GPIO{pin.gpio}",
                "update_interval": "2s",
                "attenuation": "12db",
            }
        )
    if sensors:
        config["sensor"] = sensors

    if cats["onewire"]:
        config["one_wire"] = [
            {"platform": "gpio", "pin": _gpio(pin.gpio)}
            for pin in cats["onewire"]
        ]

    for key, items in fragment.config.items():
        config.setdefault(key, []).extend(items)
    if fragment.on_boot:
        config["esphome"]["on_boot"] = fragment.on_boot

    text = yaml.safe_dump(
        config,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
    )
    files = {f"{spec.name}.yaml": text}

    if fragment.secrets:
        lines = ["# Fill these values and rename to secrets.yaml", ""]
        for key, value in sorted(fragment.secrets.items()):
            lines.append(f"{key}: {value}")
        lines.append("")
        files["secrets.yaml.example"] = "\n".join(lines)

    return files
