"""Serial port health inspection."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from .ports import DeviceError, PortInfo, list_ports, probe_chip, resolve_port


@dataclass
class SerialHealth:
    port: str
    present: bool
    description: str = ""
    vid: Optional[int] = None
    pid: Optional[int] = None
    serial_number: str = ""
    openable: Optional[bool] = None
    chip: Optional[str] = None
    mac: Optional[str] = None
    boot: Dict[str, Any] = field(default_factory=dict)
    recent_lines: List[str] = field(default_factory=list)
    error: Optional[str] = None

    @property
    def state(self) -> str:
        if self.boot.get("download"):
            return "download"
        if self.boot.get("mode"):
            return "application"
        return "unknown"

    @property
    def vid_pid(self) -> str:
        if self.vid is None or self.pid is None:
            return ""
        return f"{self.vid:04X}:{self.pid:04X}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "port": self.port,
            "present": self.present,
            "description": self.description,
            "vid": self.vid,
            "pid": self.pid,
            "vid_pid": self.vid_pid,
            "serial_number": self.serial_number,
            "openable": self.openable,
            "chip": self.chip,
            "mac": self.mac,
            "boot": self.boot,
            "state": self.state,
            "recent_lines": self.recent_lines,
            "error": self.error,
        }


def _serial_from_hwid(hwid: str) -> str:
    match = re.search(r"SER=([^ ]+)", hwid or "")
    return match.group(1) if match else (hwid or "")


def find_port(port: str) -> Optional[PortInfo]:
    wanted = str(port).strip().upper()
    for item in list_ports():
        if item.device.upper() == wanted:
            return item
    return None


def parse_boot_mode(text: str) -> Dict[str, Any]:
    """Parse the ROM boot line from a serial log."""
    result: Dict[str, Any] = {"boot": None, "mode": None, "download": False}
    match = re.search(r"boot:(0x[0-9a-fA-F]+)\s*\((.+)\)", text or "")
    if match:
        result["boot"] = match.group(1)
        result["mode"] = match.group(2).strip()
        result["download"] = "DOWNLOAD" in result["mode"].upper()
    elif "waiting for download" in (text or "").lower():
        result["download"] = True
        result["mode"] = "DOWNLOAD"
    return result


def read_boot_log(
    port: str,
    baud: int = 115200,
    duration: float = 2.0,
    reset: bool = False,
) -> Tuple[List[str], Optional[str]]:
    try:
        import serial  # type: ignore
    except ImportError:
        return [], "pyserial not installed"
    try:
        handle = serial.Serial(port, baud, timeout=0.3)
    except Exception as exc:  # pyserial raises SerialException
        return [], f"cannot open {port}: {exc}"
    lines: List[str] = []
    try:
        if reset:
            try:
                handle.setDTR(False)
                handle.setRTS(True)
                time.sleep(0.1)
                handle.setRTS(False)
            except Exception:
                pass
        end = time.time() + max(duration, 0.5)
        while time.time() < end:
            raw = handle.readline()
            if raw:
                text = raw.decode("utf-8", errors="replace").rstrip()
                if text:
                    lines.append(text)
    finally:
        handle.close()
    return lines, None


def serial_health(
    port: Optional[str] = "auto",
    probe: bool = False,
    read_boot: bool = True,
    duration: float = 2.0,
    reset: bool = False,
) -> SerialHealth:
    resolved = resolve_port(port)
    info = find_port(resolved)
    health = SerialHealth(port=resolved, present=info is not None)
    if info:
        health.description = info.description
        health.vid = info.vid
        health.pid = info.pid
        health.serial_number = _serial_from_hwid(info.hwid)
    else:
        health.error = f"port not found: {resolved}"
        return health

    try:
        import serial  # type: ignore

        handle = serial.Serial(resolved, 115200, timeout=0.2)
        health.openable = True
        handle.close()
    except ImportError:
        health.openable = None
        health.error = "pyserial not installed"
    except Exception as exc:
        health.openable = False
        health.error = f"cannot open {resolved}: {exc}"

    if probe:
        try:
            data = probe_chip(resolved)
            health.chip = data.get("chip")
            health.mac = data.get("mac")
        except DeviceError as exc:
            suffix = str(exc)
            health.error = f"{health.error}; {suffix}" if health.error else suffix

    if read_boot:
        lines, error = read_boot_log(resolved, duration=duration, reset=reset)
        health.recent_lines = lines[-10:]
        health.boot = parse_boot_mode("\n".join(lines))
        if error and not health.error:
            health.error = error

    return health
