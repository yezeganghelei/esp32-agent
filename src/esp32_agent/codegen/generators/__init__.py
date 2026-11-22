"""Device generator registry."""

from __future__ import annotations

from typing import List, Optional, Set

from .base import DeviceGenerator
from .ble_gatt import BleGattGenerator
from .camera import CameraGenerator
from .bme280 import Bme280Generator
from .bmp280 import Bmp280Generator
from .ili9341 import Ili9341Generator
from .sh1106 import Sh1106Generator
from .mpu6050 import Mpu6050Generator
from .ssd1306 import Ssd1306Generator
from .st7789 import St7789Generator
from .touch import TouchGenerator
from .ws2812 import Ws2812Generator
from ..kinds import normalize_kind
from ...models import DeviceSpec, ProjectSpec

GENERATORS: List[DeviceGenerator] = [
    Ws2812Generator(),
    Ssd1306Generator(),
    St7789Generator(),
    Bme280Generator(),
    Bmp280Generator(),
    Mpu6050Generator(),
    BleGattGenerator(),
    CameraGenerator(),
    TouchGenerator(),
    Ili9341Generator(),
    Sh1106Generator(),
]


def generator_for(device: DeviceSpec) -> Optional[DeviceGenerator]:
    for generator in GENERATORS:
        if generator.matches(device):
            return generator
    return None


def supported_device_kinds() -> Set[str]:
    kinds: Set[str] = set()
    for generator in GENERATORS:
        kinds.add(generator.kind)
        kinds.update(generator.aliases)
    return kinds


def collect_devices(spec: ProjectSpec) -> List[DeviceSpec]:
    """Explicit devices plus single-pin device protocols declared on pins."""
    devices: List[DeviceSpec] = list(spec.devices)
    seen = {
        (normalize_kind(device.kind), tuple(sorted(device.pins.items())))
        for device in devices
    }

    for pin in spec.pins:
        kind = normalize_kind(pin.protocol_bus)
        if kind != "ws2812":
            continue
        device = DeviceSpec(
            kind=kind,
            protocol_bus=pin.protocol_bus,
            device=pin.device or kind,
            pins={"data": pin.gpio},
        )
        key = (kind, tuple(sorted(device.pins.items())))
        if key not in seen:
            seen.add(key)
            devices.append(device)
    return devices


__all__ = [
    "GENERATORS",
    "DeviceGenerator",
    "collect_devices",
    "generator_for",
    "supported_device_kinds",
]
