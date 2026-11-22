"""Serial port discovery and esptool probing (no hard dependency)."""

from __future__ import annotations

import glob
import importlib.util
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


class DeviceError(RuntimeError):
    """Raised when a device operation cannot be performed."""


@dataclass
class PortInfo:
    device: str
    description: str = ""
    vid: Optional[int] = None
    pid: Optional[int] = None
    hwid: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "device": self.device,
            "description": self.description,
            "vid": self.vid,
            "pid": self.pid,
            "hwid": self.hwid,
        }


def _windows_ports() -> List[PortInfo]:
    ports: List[PortInfo] = []
    try:
        import winreg
    except ImportError:
        return ports
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DEVICEMAP\SERIALCOMM")
    except OSError:
        return ports
    try:
        index = 0
        while True:
            try:
                name, value, _ = winreg.EnumValue(key, index)
            except OSError:
                break
            index += 1
            ports.append(PortInfo(device=str(value), description=str(name)))
    finally:
        key.Close()
    return sorted(ports, key=lambda item: item.device)


def _unix_ports() -> List[PortInfo]:
    patterns = [
        "/dev/ttyUSB*",
        "/dev/ttyACM*",
        "/dev/tty.usbserial*",
        "/dev/tty.usbmodem*",
        "/dev/cu.usbserial*",
        "/dev/cu.usbmodem*",
    ]
    devices: List[str] = []
    for pattern in patterns:
        devices.extend(glob.glob(pattern))
    return [PortInfo(device=device) for device in sorted(set(devices))]


def list_ports() -> List[PortInfo]:
    """List serial ports, preferring pyserial when it is installed."""
    try:
        from serial.tools import list_ports as serial_list  # type: ignore
    except ImportError:
        serial_list = None
    if serial_list is not None:
        return [
            PortInfo(
                device=port.device,
                description=port.description or "",
                vid=port.vid,
                pid=port.pid,
                hwid=port.hwid or "",
            )
            for port in serial_list.comports()
        ]
    if os.name == "nt":
        return _windows_ports()
    return _unix_ports()


def resolve_port(port: Optional[str]) -> str:
    """Resolve ``auto`` / empty port to a unique serial port."""
    if port and str(port).strip().lower() != "auto":
        return str(port).strip()
    ports = list_ports()
    if len(ports) == 1:
        return ports[0].device
    if not ports:
        raise DeviceError("no serial port detected; connect the board or pass --port")
    raise DeviceError(
        "multiple serial ports detected; pass --port: "
        + ", ".join(item.device for item in ports)
    )


def esptool_command() -> Optional[List[str]]:
    """Return a command prefix for esptool, or ``None`` if unavailable."""
    if importlib.util.find_spec("esptool") is not None:
        return [sys.executable, "-m", "esptool"]
    for name in ("esptool.py", "esptool"):
        path = shutil.which(name)
        if path:
            return [path]
    return None


def _parse_chip(output: str) -> Optional[str]:
    match = re.search(r"Chip (?:is|type):?\s*([^\s(]+)", output)
    return match.group(1) if match else None


def _parse_mac(output: str) -> Optional[str]:
    match = re.search(r"MAC:\s*([0-9a-fA-F:]{17})", output)
    return match.group(1) if match else None


def probe_chip(port: str, timeout: int = 30) -> Dict[str, Any]:
    """Run ``esptool flash_id`` to identify the connected chip."""
    command = esptool_command()
    if not command:
        raise DeviceError("esptool not installed. Install it with: pip install esptool")
    full = list(command) + ["--port", port, "flash_id"]
    try:
        completed = subprocess.run(full, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise DeviceError(f"esptool timed out after {timeout}s on {port}") from exc
    except OSError as exc:
        raise DeviceError(f"cannot run esptool: {exc}") from exc
    output = (completed.stdout or "") + (completed.stderr or "")
    if completed.returncode != 0:
        raise DeviceError(
            f"esptool failed on {port} (exit {completed.returncode}). "
            "Check the port, cable, drivers, and BOOT button."
        )
    return {
        "port": port,
        "command": " ".join(full),
        "chip": _parse_chip(output),
        "mac": _parse_mac(output),
        "output": output,
    }
