"""Capability checks for the code generator."""

from __future__ import annotations

from typing import List, Optional

from ..models import ProjectSpec
from .generators import supported_device_kinds
from .kinds import RAW_BUSES


class UnsupportedCapabilityError(ValueError):
    def __init__(self, unsupported: List[str], supported: List[str]):
        self.unsupported = list(unsupported)
        self.supported = list(supported)
        message = (
            "unsupported capability: "
            + "; ".join(self.unsupported)
            + ". Supported: "
            + ", ".join(self.supported)
        )
        super().__init__(message)


ESPHOME_BUSES = set(RAW_BUSES)
ESPHOME_DEVICES = {"ws2812", "neopixel"}

MICROPYTHON_BUSES = set(RAW_BUSES)
MICROPYTHON_DEVICES = {
    "ws2812",
    "neopixel",
    "ssd1306",
    "sh1106",
    "st7789",
    "ili9341",
    "bme280",
    "bmp280",
    "mpu6050",
    "touch",
}


def supported_capabilities(framework: str = "") -> List[str]:
    framework = str(framework or "").strip().lower()
    if framework == "micropython":
        return sorted(MICROPYTHON_BUSES | MICROPYTHON_DEVICES)
    if framework == "esphome":
        return sorted(ESPHOME_BUSES | ESPHOME_DEVICES)
    return sorted(RAW_BUSES | supported_device_kinds())


def find_unsupported(spec: ProjectSpec, framework: Optional[str] = None) -> List[str]:
    supported = set(supported_capabilities(framework or spec.framework))
    unsupported: List[str] = []
    for pin in spec.pins:
        bus = (pin.protocol_bus or "").strip().lower()
        if bus and bus not in supported:
            unsupported.append(f"pin GPIO{pin.gpio}: protocol_bus '{bus}'")
    for device in spec.devices:
        kind = (device.kind or "").strip().lower()
        if kind not in supported:
            unsupported.append(f"device kind '{kind}'")
    return unsupported


def check_capabilities(spec: ProjectSpec) -> None:
    unsupported = find_unsupported(spec)
    if unsupported:
        raise UnsupportedCapabilityError(
            unsupported, supported_capabilities(spec.framework)
        )
