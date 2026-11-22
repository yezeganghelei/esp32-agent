"""Environment checks used by ``esp32-agent doctor``."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ..device import DeviceError, list_ports, probe_chip, serial_health
from ..device.ports import esptool_command
from ..models import normalize_target


@dataclass
class Check:
    code: str
    status: str  # ok | warning | error
    message: str
    evidence: List[str] = field(default_factory=list)
    hint_codes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "status": self.status,
            "message": self.message,
            "evidence": self.evidence,
            "hint_codes": self.hint_codes,
        }


def ghost_ports() -> List[Dict[str, Any]]:
    """Return non-present / unknown PnP port records (Windows only)."""
    if os.name != "nt":
        return []
    powershell = shutil.which("powershell") or "powershell"
    script = (
        "[Console]::OutputEncoding=[Text.Encoding]::UTF8; "
        "Get-PnpDevice -Class Ports -ErrorAction SilentlyContinue | "
        "Select-Object Status,Present,FriendlyName,InstanceId | ConvertTo-Json -Compress"
    )
    try:
        completed = subprocess.run(
            [powershell, "-NoProfile", "-Command", script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    text = (completed.stdout or "").strip()
    if not text:
        return []
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return []
    if isinstance(data, dict):
        data = [data]
    ghosts = []
    for item in data:
        present = item.get("Present")
        status = item.get("Status")
        if present is False or status == "Unknown":
            ghosts.append(
                {
                    "name": item.get("FriendlyName"),
                    "status": status,
                    "present": present,
                    "instance_id": item.get("InstanceId"),
                }
            )
    return ghosts


def _tool_checks() -> List[Check]:
    checks: List[Check] = []
    idf = shutil.which("idf.py")
    idf_path = os.environ.get("IDF_PATH")
    if idf or idf_path:
        checks.append(
            Check("TOOL_IDF", "ok", "ESP-IDF detected", [f"idf.py={idf or '-'}", f"IDF_PATH={idf_path or '-'}"])
        )
    else:
        checks.append(
            Check(
                "TOOL_IDF",
                "error",
                "ESP-IDF not found",
                ["idf.py not in PATH", "IDF_PATH is empty"],
                ["TOOL_NO_IDF"],
            )
        )

    pio = shutil.which("pio") or shutil.which("platformio")
    if pio:
        checks.append(Check("TOOL_PIO", "ok", "PlatformIO detected", [pio]))
    else:
        checks.append(
            Check(
                "TOOL_PIO",
                "warning",
                "PlatformIO not found (needed for Arduino builds)",
                ["pio/platformio not in PATH"],
                ["TOOL_NO_PIO"],
            )
        )

    esptool = esptool_command()
    if esptool:
        checks.append(Check("TOOL_ESPTOOL", "ok", "esptool detected", [" ".join(esptool)]))
    else:
        checks.append(
            Check(
                "TOOL_ESPTOOL",
                "warning",
                "esptool not found (probe / IDF fallback flashing)",
                ["esptool module or executable not found"],
                ["TOOL_NO_ESPTOOL"],
            )
        )
    return checks


def _port_checks(port: Optional[str]) -> List[Check]:
    checks: List[Check] = []
    active = list_ports()
    evidence = [f"{item.device} {item.description}".strip() for item in active]
    if active:
        checks.append(Check("PORT_PRESENT", "ok", f"{len(active)} serial port(s) online", evidence))
    else:
        ghosts = ghost_ports()
        hints = ["PORT_NOT_ENUMERATED"] if ghosts else ["FLASH_NO_PRESENT_PORT"]
        extra = evidence
        if ghosts:
            hints.append("PORT_GHOST")
            extra = extra + [
                f"ghost: {item.get('name')} status={item.get('status')} present={item.get('present')}"
                for item in ghosts
            ]
        checks.append(
            Check("PORT_PRESENT", "error", "No online serial port detected", extra, hints)
        )

    if len(active) > 1:
        checks.append(
            Check(
                "PORT_UNIQUE",
                "warning",
                "Multiple serial ports detected",
                evidence,
                ["PORT_MULTIPLE"],
            )
        )

    if port:
        try:
            info = probe_chip(port)
            checks.append(
                Check(
                    "PORT_PROBE",
                    "ok",
                    "Chip responded to esptool",
                    [f"chip={info.get('chip')}", f"mac={info.get('mac')}"],
                )
            )
        except DeviceError as exc:
            checks.append(
                Check(
                    "PORT_PROBE",
                    "error",
                    "esptool could not talk to the chip",
                    [str(exc)],
                    ["FLASH_FAILED_CONNECT"],
                )
            )
    return checks


def _project_checks(project: Optional[str]) -> List[Check]:
    if not project:
        return []
    path = Path(project)
    if not path.exists():
        return [Check("PROJECT_PATH", "error", f"project not found: {path}")]
    checks: List[Check] = []
    if (path / "CMakeLists.txt").exists():
        kind = "espidf"
    elif (path / "platformio.ini").exists():
        kind = "arduino"
    else:
        kind = "unknown"
    checks.append(Check("PROJECT_KIND", "ok" if kind != "unknown" else "warning", f"project kind: {kind}"))

    artifacts = []
    if (path / "build" / "flash_args").exists():
        artifacts.append(str(path / "build" / "flash_args"))
    for candidate in list((path / "build").glob("*.bin")) if (path / "build").exists() else []:
        artifacts.append(str(candidate))
    pio_build = path / ".pio" / "build"
    if pio_build.exists():
        for candidate in pio_build.glob("*/firmware.bin"):
            artifacts.append(str(candidate))
    if artifacts:
        checks.append(Check("PROJECT_ARTIFACTS", "ok", "build artifacts found", artifacts))
    else:
        hint = ["TOOL_NO_IDF"] if kind in ("espidf", "unknown") else ["TOOL_NO_PIO"]
        checks.append(
            Check(
                "PROJECT_ARTIFACTS",
                "warning",
                "no build artifacts yet (build first)",
                [],
                hint,
            )
        )
    return checks


def _run_version(command: List[str], timeout: int = 10) -> Tuple[Optional[int], str]:
    try:
        completed = subprocess.run(
            command, capture_output=True, text=True, timeout=timeout
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, str(exc)
    output = ((completed.stdout or "") + (completed.stderr or "")).strip()
    return completed.returncode, output


def _first_line(text: str) -> str:
    return text.splitlines()[0].strip() if text else ""


def _read_target(path: Path) -> Optional[str]:
    if not path.exists():
        return None
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            match = re.match(r'\s*CONFIG_IDF_TARGET="?([A-Za-z0-9_-]+)"?\s*$', line)
            if match:
                return normalize_target(match.group(1))
    except OSError:
        return None
    return None


def _read_cache_target(path: Path) -> Optional[str]:
    cache = path / "build" / "CMakeCache.txt"
    if not cache.exists():
        return None
    try:
        for line in cache.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("IDF_TARGET:"):
                return normalize_target(line.split("=", 1)[1].strip())
    except OSError:
        return None
    return None


def _project_framework(path: Path) -> Optional[str]:
    ini = path / "platformio.ini"
    if ini.exists():
        text = ini.read_text(encoding="utf-8", errors="replace")
        if re.search(r"^\s*framework\s*=\s*espidf", text, re.MULTILINE):
            return "espidf"
        if re.search(r"^\s*framework\s*=\s*arduino", text, re.MULTILINE):
            return "arduino"
        return "unknown"
    if (path / "CMakeLists.txt").exists():
        return "espidf"
    return None


def _build_checks(project: Optional[str], target: Optional[str]) -> List[Check]:
    path = Path(project) if project else Path.cwd()
    if not path.exists():
        return [Check("BUILD_ENV_PROJECT", "error", f"project not found: {path}")]

    checks: List[Check] = []
    py_version = sys.version.split()[0]
    py_ok = sys.version_info >= (3, 8)
    checks.append(
        Check(
            "BUILD_ENV_PYTHON",
            "ok" if py_ok else "warning",
            f"Python {py_version}",
            [sys.executable],
            [] if py_ok else ["BUILD_ENV_PYTHON"],
        )
    )

    idf = shutil.which("idf.py")
    idf_path = os.environ.get("IDF_PATH")
    if idf:
        returncode, output = _run_version([idf, "--version"])
        checks.append(
            Check(
                "BUILD_ENV_IDF",
                "ok" if returncode == 0 else "warning",
                _first_line(output) or "idf.py",
                [idf, f"IDF_PATH={idf_path or '-'}"],
                [] if returncode == 0 else ["BUILD_ENV_IDF_VERSION"],
            )
        )
        if not idf_path:
            checks.append(
                Check(
                    "BUILD_ENV_IDF_PATH",
                    "warning",
                    "idf.py found but IDF_PATH is empty",
                    [idf],
                    ["BUILD_ENV_IDF_PATH"],
                )
            )
    else:
        checks.append(
            Check(
                "BUILD_ENV_IDF",
                "warning",
                "local ESP-IDF not found (Docker fallback available)",
                [],
                ["TOOL_NO_IDF"],
            )
        )

    for name, code in (("cmake", "BUILD_ENV_CMAKE"), ("ninja", "BUILD_ENV_NINJA")):
        executable = shutil.which(name)
        if not executable:
            checks.append(
                Check(
                    code,
                    "warning",
                    f"{name} not found (ESP-IDF normally provides it)",
                    [],
                    ["BUILD_ENV_TOOL_VERSION"],
                )
            )
            continue
        returncode, output = _run_version([executable, "--version"])
        checks.append(
            Check(
                code,
                "ok" if returncode == 0 else "warning",
                _first_line(output) or executable,
                [executable],
                [] if returncode == 0 else ["BUILD_ENV_TOOL_VERSION"],
            )
        )

    docker = shutil.which("docker")
    if docker:
        returncode, output = _run_version([docker, "--version"])
        checks.append(
            Check(
                "BUILD_ENV_DOCKER",
                "ok" if returncode == 0 else "warning",
                _first_line(output) or docker,
                [docker],
                [] if returncode == 0 else ["TOOL_NO_DOCKER"],
            )
        )
    else:
        checks.append(
            Check(
                "BUILD_ENV_DOCKER",
                "warning",
                "docker not found (optional compile fallback)",
                [],
                ["TOOL_NO_DOCKER"],
            )
        )

    toolchain_target = (
        normalize_target(target) if target else None
    ) or _read_target(path / "sdkconfig") or _read_target(path / "sdkconfig.defaults")
    if toolchain_target:
        if toolchain_target == "esp32":
            compiler = "xtensa-esp32-elf-gcc"
        elif toolchain_target == "esp32s2":
            compiler = "xtensa-esp32s2-elf-gcc"
        elif toolchain_target == "esp32s3":
            compiler = "xtensa-esp32s3-elf-gcc"
        else:
            compiler = "riscv32-esp-elf-gcc"
        compiler_path = shutil.which(compiler)
        if compiler_path:
            returncode, output = _run_version([compiler_path, "--version"])
            checks.append(
                Check(
                    "BUILD_ENV_IDF_TOOLCHAIN",
                    "ok" if returncode == 0 else "warning",
                    _first_line(output) or compiler,
                    [compiler_path],
                    [] if returncode == 0 else ["BUILD_ENV_IDF_TOOLCHAIN"],
                )
            )
        elif idf:
            checks.append(
                Check(
                    "BUILD_ENV_IDF_TOOLCHAIN",
                    "warning",
                    f"{compiler} not found",
                    [f"target={toolchain_target}"],
                    ["BUILD_ENV_IDF_TOOLCHAIN"],
                )
            )
        else:
            checks.append(
                Check(
                    "BUILD_ENV_IDF_TOOLCHAIN",
                    "ok",
                    "no local IDF; Docker image provides the toolchain",
                )
            )

    if idf:
        returncode, output = _run_version([idf, "--list-targets"], timeout=20)
        if returncode == 0:
            normalized_targets = output.lower().replace("-", "").replace("_", "")
            if toolchain_target and toolchain_target not in normalized_targets:
                checks.append(
                    Check(
                        "BUILD_ENV_IDF_TARGET_LIST",
                        "warning",
                        f"idf.py --list-targets does not include {toolchain_target}",
                        [output[:200]],
                        ["BUILD_ENV_IDF_TARGET_LIST"],
                    )
                )
            elif toolchain_target:
                checks.append(
                    Check(
                        "BUILD_ENV_IDF_TARGET_LIST",
                        "ok",
                        f"idf.py supports {toolchain_target}",
                    )
                )

    pio = shutil.which("pio") or shutil.which("platformio")
    if pio:
        returncode, output = _run_version([pio, "--version"])
        checks.append(
            Check(
                "BUILD_ENV_PIO",
                "ok" if returncode == 0 else "warning",
                _first_line(output) or "pio",
                [pio],
                [] if returncode == 0 else ["BUILD_ENV_PIO_VERSION"],
            )
        )
        if returncode == 0:
            rc_platforms, platforms_output = _run_version(
                [pio, "platform", "list"], timeout=20
            )
            if rc_platforms == 0:
                platforms = [
                    line.strip()
                    for line in platforms_output.splitlines()
                    if "espressif32" in line
                ]
                if platforms:
                    checks.append(
                        Check(
                            "BUILD_ENV_PIO_PLATFORM",
                            "ok",
                            "espressif32 platform installed",
                            platforms[:2],
                        )
                    )
                else:
                    checks.append(
                        Check(
                            "BUILD_ENV_PIO_PLATFORM",
                            "warning",
                            "espressif32 platform not installed",
                            [platforms_output[:200]],
                            ["BUILD_ENV_PIO_PLATFORM"],
                        )
                    )
            else:
                checks.append(
                    Check(
                        "BUILD_ENV_PIO_PLATFORM",
                        "warning",
                        "cannot list PlatformIO platforms",
                        [platforms_output[:200]],
                        ["BUILD_ENV_PIO_PLATFORM"],
                    )
                )
    else:
        checks.append(
            Check(
                "BUILD_ENV_PIO",
                "warning",
                "PlatformIO not found (needed for Arduino builds)",
                [],
                ["TOOL_NO_PIO"],
            )
        )

    arduino = shutil.which("arduino-cli")
    if arduino:
        returncode, output = _run_version([arduino, "version"])
        checks.append(
            Check(
                "BUILD_ENV_ARDUINO_CLI",
                "ok" if returncode == 0 else "warning",
                _first_line(output) or "arduino-cli",
                [arduino],
                [] if returncode == 0 else ["BUILD_ENV_ARDUINO_CLI"],
            )
        )
        rc_cores, cores_output = _run_version([arduino, "core", "list"], timeout=20)
        if rc_cores == 0:
            cores = [
                line.strip()
                for line in cores_output.splitlines()
                if "esp32:esp32" in line
            ]
            if cores:
                checks.append(
                    Check(
                        "BUILD_ENV_ARDUINO_CORE",
                        "ok",
                        "esp32 core installed",
                        cores[:2],
                    )
                )
            else:
                checks.append(
                    Check(
                        "BUILD_ENV_ARDUINO_CORE",
                        "warning",
                        "esp32 core not installed",
                        [cores_output[:200]],
                        ["BUILD_ENV_ARDUINO_CORE"],
                    )
                )
        else:
            checks.append(
                Check(
                    "BUILD_ENV_ARDUINO_CORE",
                    "warning",
                    "cannot list Arduino cores",
                    [cores_output[:200]],
                    ["BUILD_ENV_ARDUINO_CORE"],
                )
            )
    else:
        checks.append(
            Check(
                "BUILD_ENV_ARDUINO_CLI",
                "warning",
                "arduino-cli not found (optional if using PlatformIO)",
            )
        )

    framework = _project_framework(path)
    if framework:
        checks.append(
            Check("BUILD_ENV_FRAMEWORK", "ok", f"project framework: {framework}")
        )
        if framework == "arduino" and not pio and not arduino:
            checks.append(
                Check(
                    "BUILD_ENV_FRAMEWORK_TOOLS",
                    "warning",
                    "Arduino project but neither PlatformIO nor arduino-cli is installed",
                    [],
                    ["TOOL_NO_PIO"],
                )
            )
        if framework == "espidf" and not idf and not docker:
            checks.append(
                Check(
                    "BUILD_ENV_FRAMEWORK_TOOLS",
                    "warning",
                    "ESP-IDF project but neither local IDF nor Docker is available",
                    [],
                    ["TOOL_NO_IDF"],
                )
            )

    expected = normalize_target(target) if target else None
    sdk_target = _read_target(path / "sdkconfig") or _read_target(path / "sdkconfig.defaults")
    cache_target = _read_cache_target(path)
    if expected and sdk_target and expected != sdk_target:
        checks.append(
            Check(
                "BUILD_ENV_TARGET",
                "error",
                f"expected {expected}, sdkconfig says {sdk_target}",
                [str(path / "sdkconfig")],
                ["BUILD_ENV_TARGET_MISMATCH"],
            )
        )
    elif sdk_target:
        checks.append(
            Check("BUILD_ENV_TARGET", "ok", f"sdkconfig target: {sdk_target}")
        )
    else:
        checks.append(
            Check(
                "BUILD_ENV_TARGET",
                "warning",
                "no CONFIG_IDF_TARGET in sdkconfig/defaults",
                [],
                ["BUILD_ENV_TARGET_MISMATCH"],
            )
        )

    if cache_target and sdk_target and cache_target != sdk_target:
        checks.append(
            Check(
                "BUILD_ENV_CACHE",
                "error",
                f"build cache target {cache_target} != sdkconfig {sdk_target}",
                [str(path / "build" / "CMakeCache.txt")],
                ["BUILD_ENV_CACHE_TARGET"],
            )
        )
    elif cache_target:
        checks.append(
            Check("BUILD_ENV_CACHE", "ok", f"build cache target: {cache_target}")
        )
    else:
        checks.append(Check("BUILD_ENV_CACHE", "ok", "no stale build cache"))

    try:
        free = shutil.disk_usage(path).free
        free_gib = free / (1024.0**3)
        status = "ok" if free_gib >= 2 else "warning"
        checks.append(
            Check(
                "BUILD_ENV_DISK",
                status,
                f"{free_gib:.1f} GiB free",
                [str(path)],
                [] if status == "ok" else ["BUILD_ENV_DISK"],
            )
        )
    except OSError as exc:
        checks.append(
            Check("BUILD_ENV_DISK", "warning", str(exc), [], ["BUILD_ENV_DISK"])
        )

    resolved = str(path.resolve())
    issues: List[str] = []
    if " " in resolved:
        issues.append("space")
    if any(ord(ch) > 127 for ch in resolved):
        issues.append("non-ASCII")
    if len(resolved) > 200:
        issues.append("long")
    checks.append(
        Check(
            "BUILD_ENV_PATH",
            "warning" if issues else "ok",
            "path ok" if not issues else "path contains " + ", ".join(issues),
            [resolved],
            ["BUILD_ENV_PATH"] if issues else [],
        )
    )
    return checks


def _serial_checks(port: Optional[str]) -> List[Check]:
    try:
        health = serial_health(port, probe=False, read_boot=True, duration=2.0)
    except DeviceError as exc:
        return [
            Check(
                "SERIAL_PORT",
                "error",
                str(exc),
                [],
                ["PORT_NOT_ENUMERATED"],
            )
        ]

    checks: List[Check] = []
    if not health.present:
        checks.append(
            Check(
                "SERIAL_PORT",
                "error",
                f"port not found: {health.port}",
                [health.port],
                ["PORT_NOT_ENUMERATED"],
            )
        )
        return checks

    openable = health.openable
    status = "ok" if openable is not False else "error"
    hints = [] if status == "ok" else ["PORT_BUSY"]
    checks.append(
        Check(
            "SERIAL_PORT",
            status,
            f"{health.port} openable={openable}",
            [health.vid_pid, health.serial_number],
            hints,
        )
    )

    boot = health.boot or {}
    if boot.get("download"):
        checks.append(
            Check(
                "SERIAL_BOOT_MODE",
                "warning",
                f"chip in download mode: {boot.get('mode')}",
                [str(boot.get("boot") or "")],
                ["BOOT_DOWNLOAD_MODE"],
            )
        )
    elif boot.get("mode"):
        checks.append(
            Check(
                "SERIAL_BOOT_MODE",
                "ok",
                f"boot mode: {boot.get('mode')}",
                [str(boot.get("boot") or "")],
            )
        )
    else:
        checks.append(
            Check(
                "SERIAL_BOOT_MODE",
                "warning",
                "no boot log captured",
                health.recent_lines[-3:],
                ["CONSOLE_NO_LOG"],
            )
        )
    return checks


def run_doctor(
    project: Optional[str] = None,
    port: Optional[str] = None,
    build: bool = False,
    target: Optional[str] = None,
    serial: bool = False,
) -> Dict[str, Any]:
    # When inspecting serial health, do not probe first: esptool can leave the
    # chip in download mode and skew the boot-mode reading.
    checks = _port_checks(None if serial else port) + _tool_checks()
    if serial:
        checks += _serial_checks(port)
    if build:
        checks += _build_checks(project, target)
    checks += _project_checks(project)
    hint_codes: List[str] = []
    for check in checks:
        for code in check.hint_codes:
            if code not in hint_codes:
                hint_codes.append(code)
    return {
        "checks": [check.to_dict() for check in checks],
        "hint_codes": hint_codes,
        "ports": [item.to_dict() for item in list_ports()],
        "ghost_ports": ghost_ports(),
        "tools": {
            "idf_py": shutil.which("idf.py"),
            "idf_path": os.environ.get("IDF_PATH"),
            "platformio": shutil.which("pio") or shutil.which("platformio"),
            "esptool": esptool_command(),
        },
    }
