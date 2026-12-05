"""Heuristic natural-language planner.

This is deliberately small: it extracts a target, framework, devices and
conventional pins so the deterministic validator/codegen can run. The full
architecture replaces this with an LLM planner, but keeping a deterministic
fallback makes the pipeline testable offline.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from ..models import PinAssignment, ProjectSpec, normalize_target

_TARGET_RE = re.compile(r"esp32[\s_-]*(s3|s2|c3|c6|c2|c5|h2|p4)\b", re.IGNORECASE)

_DEVICES = [
    ("ssd1306", "i2c", "SSD1306"),
    ("oled", "i2c", "SSD1306"),
    ("sh1106", "i2c", "SH1106"),
    ("bme280", "i2c", "BME280"),
    ("mpu6050", "i2c", "MPU6050"),
    ("st7789", "spi", "ST7789"),
    ("ili9341", "spi", "ILI9341"),
    ("ds18b20", "onewire", "DS18B20"),
]

_PROTOCOL_KEYWORDS = {
    "i2c": ("i2c",),
    "spi": ("spi",),
    "uart": ("uart", "serial"),
    "pwm": ("pwm",),
    "adc": ("adc", "analog"),
    "onewire": ("onewire", "1-wire", "1wire"),
}

_DEFAULT_I2C = {
    "esp32": (21, 22),
    "esp32s2": (8, 9),
    "esp32s3": (8, 9),
    "esp32c3": (8, 9),
    "esp32c6": (21, 22),
}

_DEFAULT_SPI = {
    "esp32": (23, 19, 18, 5),
    "esp32s2": (11, 13, 12, 10),
    "esp32s3": (11, 13, 12, 10),
    "esp32c3": (7, 2, 6, 10),
    "esp32c6": (7, 2, 6, 10),
}


def _has(pins: List[PinAssignment], gpio: int) -> bool:
    return any(pin.gpio == gpio for pin in pins)


def _add_i2c(spec: ProjectSpec, device: str, notes: List[str]) -> None:
    if any(pin.protocol_bus == "i2c" for pin in spec.pins):
        return
    default = _DEFAULT_I2C.get(spec.target)
    if not default:
        notes.append(f"No default I2C pins for {spec.target}; specify SDA/SCL explicitly.")
        return
    sda, scl = default
    spec.pins.append(
        PinAssignment(sda, "I2C_SDA", "i2c", device, "inout", "external_up", 400000)
    )
    spec.pins.append(
        PinAssignment(scl, "I2C_SCL", "i2c", device, "output", "external_up", 400000)
    )


def _add_spi(spec: ProjectSpec, device: str, notes: List[str]) -> None:
    if any(pin.protocol_bus == "spi" for pin in spec.pins):
        return
    default = _DEFAULT_SPI.get(spec.target)
    if not default:
        notes.append(f"No default SPI pins for {spec.target}; specify pins explicitly.")
        return
    mosi, miso, sclk, cs = default
    spec.pins.extend(
        [
            PinAssignment(mosi, "SPI_MOSI", "spi", device, "output"),
            PinAssignment(miso, "SPI_MISO", "spi", device, "input"),
            PinAssignment(sclk, "SPI_SCLK", "spi", device, "output"),
            PinAssignment(cs, "SPI_CS", "spi", device, "output"),
        ]
    )


def plan_from_text(text: str) -> Dict[str, Any]:
    """Turn a short request into a ``ProjectSpec`` plus notes."""
    raw = str(text or "").strip()
    lower = raw.lower()
    notes: List[str] = []
    detected: List[Dict[str, str]] = []

    match = _TARGET_RE.search(raw)
    target = normalize_target(match.group(0)) if match else "esp32"
    if not match:
        notes.append("No explicit target found; defaulting to esp32.")

    framework = "espidf" if ("esp-idf" in lower or "espidf" in lower or "idf" in lower) else "arduino"
    wifi = any(word in lower for word in ("wifi", "wi-fi", "wireless", "wlan"))

    spec = ProjectSpec(target=target, framework=framework, wifi=wifi)

    for keyword, protocol, device in _DEVICES:
        if keyword in lower and not any(d["device"] == device for d in detected):
            detected.append({"device": device, "protocol": protocol})
            if protocol == "i2c":
                _add_i2c(spec, device, notes)
            elif protocol == "spi":
                _add_spi(spec, device, notes)
            elif protocol == "onewire" and not any(
                pin.protocol_bus == "onewire" for pin in spec.pins
            ):
                spec.pins.append(
                    PinAssignment(4, "ONEWIRE_DQ", "onewire", device, "inout", "external_up")
                )

    # Protocol keywords without a known device still get conventional pins.
    if not spec.pins:
        for protocol, words in _PROTOCOL_KEYWORDS.items():
            if any(word in lower for word in words):
                if protocol == "i2c":
                    _add_i2c(spec, "i2c_device", notes)
                elif protocol == "spi":
                    _add_spi(spec, "spi_device", notes)
                else:
                    notes.append(f"Detected {protocol}; pin assignment needs to be specified.")

    if not spec.pins:
        notes.append("No peripheral detected; provide a spec file or add pins explicitly.")

    return {
        "input": raw,
        "spec": spec.to_dict(),
        "detected": detected,
        "notes": notes,
        "retrieval_query": raw,
    }
