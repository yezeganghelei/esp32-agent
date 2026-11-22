"""Flash a generated project with PlatformIO, ESP-IDF or esptool."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from .ports import DeviceError, esptool_command, resolve_port


@dataclass
class FlashResult:
    ok: bool
    command: str
    returncode: Optional[int] = None
    output: str = ""
    error: Optional[str] = None
    dry_run: bool = False
    cwd: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ok": self.ok,
            "command": self.command,
            "returncode": self.returncode,
            "error": self.error,
            "dry_run": self.dry_run,
            "cwd": self.cwd,
            "output_tail": "\n".join(self.output.splitlines()[-40:]),
        }


def plan_flash(
    project_path: str,
    framework: str,
    port: str,
    target: Optional[str] = None,
    baud: int = 460800,
) -> List[str]:
    """Build the flash command without running it."""
    project = Path(project_path)
    if not project.exists():
        raise DeviceError(f"project path does not exist: {project}")

    if framework == "espidf":
        if not (project / "CMakeLists.txt").exists():
            raise DeviceError(f"{project} does not look like an ESP-IDF project (CMakeLists.txt missing)")
        idf = shutil.which("idf.py")
        if idf:
            return [idf, "-C", str(project), "-p", port, "flash"]
        command = esptool_command()
        flash_args = project / "build" / "flash_args"
        if command and flash_args.exists():
            prefix = list(command)
            if target:
                prefix += ["--chip", target]
            # esptool resolves entries in flash_args relative to its CWD, so the
            # caller must run this from the build directory.
            return prefix + ["-p", port, "-b", str(baud), "write_flash", "@flash_args"]
        raise DeviceError(
            "idf.py not found and build/flash_args is missing. "
            "Load the ESP-IDF environment and run 'idf.py build' first."
        )

    pio = shutil.which("pio") or shutil.which("platformio")
    if not pio:
        raise DeviceError("PlatformIO (pio/platformio) not found. Install it with: pip install platformio")
    if not (project / "platformio.ini").exists():
        raise DeviceError(f"{project} does not look like a PlatformIO project (platformio.ini missing)")
    return [pio, "run", "-d", str(project), "-t", "upload", "--upload-port", port]


def _flash_cwd(
    project_path: str, framework: str, command: List[str]
) -> Optional[str]:
    if framework == "espidf" and "@flash_args" in command:
        build = Path(project_path) / "build"
        if build.exists():
            return str(build)
    return None


def flash(
    project_path: str,
    framework: str = "arduino",
    port: Optional[str] = "auto",
    target: Optional[str] = None,
    baud: int = 460800,
    yes: bool = False,
    dry_run: bool = False,
    timeout: int = 900,
) -> FlashResult:
    """Flash a project. Requires ``yes=True`` unless ``dry_run`` is set."""
    if not yes and not dry_run:
        return FlashResult(
            ok=False,
            command="",
            error="Refusing to flash without explicit confirmation (pass --yes).",
        )

    try:
        resolved = resolve_port(port)
        command = plan_flash(project_path, framework, resolved, target=target, baud=baud)
    except DeviceError as exc:
        return FlashResult(ok=False, command="", error=str(exc))

    rendered = " ".join(command)
    cwd = _flash_cwd(project_path, framework, command)
    if dry_run:
        return FlashResult(ok=True, command=rendered, dry_run=True, cwd=cwd)

    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd,
        )
    except subprocess.TimeoutExpired as exc:
        output = (exc.stdout or "") + (exc.stderr or "") if isinstance(exc.stdout, str) else ""
        return FlashResult(
            ok=False,
            command=rendered,
            error=f"flash timed out after {timeout}s",
            output=output,
        )
    except OSError as exc:
        return FlashResult(ok=False, command=rendered, error=str(exc))

    output = (completed.stdout or "") + (completed.stderr or "")
    ok = completed.returncode == 0
    return FlashResult(
        ok=ok,
        command=rendered,
        returncode=completed.returncode,
        output=output,
        error=None if ok else f"flash failed with exit code {completed.returncode}",
    )
