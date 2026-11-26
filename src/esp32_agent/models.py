"""Core data models shared by facts, validation, codegen and the CLI."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

ERROR = "error"
WARNING = "warning"

FRAMEWORKS = ("arduino", "espidf", "micropython", "esphome")


def normalize_target(target: str) -> str:
    """Normalise user input such as ``ESP32-S3`` / ``esp32_s3`` to ``esp32s3``."""
    value = str(target or "esp32").strip().lower()
    for sep in ("-", "_", " ", "."):
        value = value.replace(sep, "")
    return value


def normalize_framework(framework: Optional[str]) -> str:
    value = str(framework or "arduino").strip().lower()
    if value in ("idf", "esp-idf", "esp_idf", "espidf"):
        return "espidf"
    if value in ("micropython", "micro-python", "micro_python", "mpy", "upy", "python"):
        return "micropython"
    if value in ("esphome", "esp-home", "esp_home"):
        return "esphome"
    return "arduino"


def _as_int(value: Any, field_name: str) -> int:
    if isinstance(value, bool):
        raise ValueError(f"{field_name} must be an integer, not bool")
    if isinstance(value, float) and value != int(value):
        raise ValueError(f"{field_name} must be an integer, got {value}")
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be an integer, got {value!r}") from exc


@dataclass
class PinAssignment:
    gpio: int
    function: str = ""
    protocol_bus: str = ""
    device: str = ""
    direction: str = ""
    pull: str = "none"
    speed_hz: int = 0
    notes: str = ""

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PinAssignment":
        if not isinstance(data, dict):
            raise ValueError("pin assignment must be an object")
        if "gpio" not in data:
            raise ValueError("pin assignment missing 'gpio'")
        return cls(
            gpio=_as_int(data.get("gpio"), "gpio"),
            function=str(data.get("function") or ""),
            protocol_bus=str(data.get("protocol_bus") or "").strip().lower(),
            device=str(data.get("device") or ""),
            direction=str(data.get("direction") or "").strip().lower(),
            pull=str(data.get("pull") or "none").strip().lower(),
            speed_hz=_as_int(data.get("speed_hz") or 0, "speed_hz"),
            notes=str(data.get("notes") or ""),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "gpio": self.gpio,
            "function": self.function,
            "protocol_bus": self.protocol_bus,
            "device": self.device,
            "direction": self.direction,
            "pull": self.pull,
            "speed_hz": self.speed_hz,
            "notes": self.notes,
        }


@dataclass
class Issue:
    gpio: int
    code: str
    message: str
    severity: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "gpio": self.gpio,
            "code": self.code,
            "message": self.message,
            "severity": self.severity,
        }


@dataclass
class ValidationReport:
    errors: List[Issue] = field(default_factory=list)
    warnings: List[Issue] = field(default_factory=list)
    summary: Dict[str, Any] = field(default_factory=dict)

    @property
    def valid(self) -> bool:
        return not self.errors

    def to_dict(self) -> Dict[str, Any]:
        summary = dict(self.summary)
        summary.setdefault("total_pins", 0)
        summary.setdefault("errors", len(self.errors))
        summary.setdefault("warnings", len(self.warnings))
        summary.setdefault("current_draw_ma", 0.0)
        return {
            "valid": self.valid,
            "errors": [i.to_dict() for i in self.errors],
            "warnings": [i.to_dict() for i in self.warnings],
            "summary": summary,
        }


@dataclass
class Chip:
    target: str
    name: str
    arch: str
    toolchain_prefix: str
    gpios: List[int]
    input_only: List[int] = field(default_factory=list)
    no_internal_pull: List[int] = field(default_factory=list)
    strapping: Dict[str, str] = field(default_factory=dict)
    flash_spi: List[int] = field(default_factory=list)
    psram_pins: List[int] = field(default_factory=list)
    psram_condition: str = ""
    usb_jtag: List[int] = field(default_factory=list)
    usb_note: str = ""
    jtag: List[int] = field(default_factory=list)
    uart0_tx: Optional[int] = None
    uart0_rx: Optional[int] = None
    adc1: Dict[int, int] = field(default_factory=dict)
    adc2: Dict[int, int] = field(default_factory=dict)
    adc2_wifi_conflict: Optional[str] = None
    has_wifi: bool = False
    has_ble: bool = False
    has_bt_classic: bool = False
    notes: List[str] = field(default_factory=list)
    sources: List[str] = field(default_factory=list)

    @property
    def gpio_set(self) -> set:
        return set(self.gpios)

    @property
    def strapping_set(self) -> set:
        return {_as_int(k, "strapping gpio") for k in self.strapping}

    @property
    def adc2_policy(self) -> Optional[str]:
        text = (self.adc2_wifi_conflict or "").lower()
        if not text:
            return None
        if "cannot be used" in text or "can not be used" in text or "not be used" in text:
            return "forbidden"
        if "also used" in text or "arbitrat" in text or "protection" in text:
            return "arbitrated"
        return "arbitrated"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target": self.target,
            "name": self.name,
            "arch": self.arch,
            "toolchain_prefix": self.toolchain_prefix,
            "gpios": self.gpios,
            "input_only": self.input_only,
            "no_internal_pull": self.no_internal_pull,
            "strapping": self.strapping,
            "flash_spi": self.flash_spi,
            "psram": {"pins": self.psram_pins, "condition": self.psram_condition},
            "usb_jtag": {"pins": self.usb_jtag, "note": self.usb_note},
            "jtag": self.jtag,
            "uart0_default": {"tx": self.uart0_tx, "rx": self.uart0_rx},
            "adc1": {str(k): v for k, v in self.adc1.items()},
            "adc2": {str(k): v for k, v in self.adc2.items()},
            "adc2_wifi_conflict": self.adc2_wifi_conflict,
            "adc2_wifi_policy": self.adc2_policy,
            "has_wifi": self.has_wifi,
            "has_ble": self.has_ble,
            "has_bt_classic": self.has_bt_classic,
            "notes": self.notes,
            "sources": self.sources,
        }


@dataclass
class DeviceSpec:
    kind: str
    protocol_bus: str = ""
    device: str = ""
    pins: Dict[str, int] = field(default_factory=dict)
    params: Dict[str, Any] = field(default_factory=dict)
    notes: str = ""

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DeviceSpec":
        if not isinstance(data, dict):
            raise ValueError("device must be an object")
        kind = str(data.get("kind") or data.get("protocol_bus") or "").strip().lower()
        if not kind:
            raise ValueError("device missing 'kind'")
        pins = {}
        for role, gpio in (data.get("pins") or {}).items():
            pins[str(role)] = _as_int(gpio, f"device pin '{role}'")
        return cls(
            kind=kind,
            protocol_bus=str(data.get("protocol_bus") or "").strip().lower(),
            device=str(data.get("device") or data.get("name") or kind),
            pins=pins,
            params=dict(data.get("params") or {}),
            notes=str(data.get("notes") or ""),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "kind": self.kind,
            "protocol_bus": self.protocol_bus,
            "device": self.device,
            "pins": self.pins,
            "params": self.params,
            "notes": self.notes,
        }


@dataclass
class ProjectSpec:
    target: str = "esp32"
    board: Optional[str] = None
    framework: str = "arduino"
    name: str = "esp32_app"
    wifi: bool = False
    psram: bool = False
    supply_mv: int = 3300
    pins: List[PinAssignment] = field(default_factory=list)
    devices: List[DeviceSpec] = field(default_factory=list)
    sdkconfig: List[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProjectSpec":
        if not isinstance(data, dict):
            raise ValueError("spec must be a JSON object")
        pins_data = data.get("pins", [])
        if not isinstance(pins_data, list):
            raise ValueError("'pins' must be a list")
        devices_data = data.get("devices", [])
        if not isinstance(devices_data, list):
            raise ValueError("'devices' must be a list")
        sdkconfig_data = data.get("sdkconfig", [])
        if sdkconfig_data is None:
            sdkconfig_data = []
        if not isinstance(sdkconfig_data, list):
            raise ValueError("'sdkconfig' must be a list of strings")
        return cls(
            target=normalize_target(data.get("target", "esp32")),
            board=(str(data["board"]) if data.get("board") else None),
            framework=normalize_framework(data.get("framework")),
            name=str(data.get("name") or "esp32_app"),
            wifi=bool(data.get("wifi", data.get("wifi_enabled", False))),
            psram=bool(data.get("psram", False)),
            supply_mv=_as_int(data.get("supply_mv", 3300), "supply_mv"),
            pins=[PinAssignment.from_dict(p) for p in pins_data],
            devices=[DeviceSpec.from_dict(d) for d in devices_data],
            sdkconfig=[str(line) for line in sdkconfig_data],
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target": self.target,
            "board": self.board,
            "framework": self.framework,
            "name": self.name,
            "wifi": self.wifi,
            "psram": self.psram,
            "supply_mv": self.supply_mv,
            "pins": [p.to_dict() for p in self.pins],
            "devices": [d.to_dict() for d in self.devices],
            "sdkconfig": self.sdkconfig,
        }
