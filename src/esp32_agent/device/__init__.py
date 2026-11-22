"""Device detection, flashing and serial monitoring."""

from .flash import FlashResult, flash, plan_flash
from .info import SerialHealth, parse_boot_mode, read_boot_log, serial_health
from .monitor import monitor
from .ports import DeviceError, PortInfo, list_ports, probe_chip, resolve_port

__all__ = [
    "DeviceError",
    "PortInfo",
    "FlashResult",
    "SerialHealth",
    "list_ports",
    "probe_chip",
    "resolve_port",
    "parse_boot_mode",
    "read_boot_log",
    "serial_health",
    "plan_flash",
    "flash",
    "monitor",
]
