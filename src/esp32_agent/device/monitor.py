"""Serial monitor with pyserial, falling back to pio/idf monitor."""

from __future__ import annotations

import shutil
import subprocess
import sys
import time
from typing import Optional

from .ports import DeviceError, list_ports, resolve_port


def _port_vid(device: str) -> Optional[int]:
    for info in list_ports():
        if info.device == device:
            return info.vid
    return None


def _reset_to_run(handle, device: str) -> None:
    """Pulse EN to boot the app (UART bridges only)."""
    if _port_vid(device) == 0x303A:
        print(
            "NOTE: --reset skipped on native USB-Serial/JTAG (VID 0x303A); "
            "a DTR/RTS reset would enter download mode. Press RST/EN or use "
            "the board's UART/COM port.",
            file=sys.stderr,
        )
        return
    handle.dtr = False  # IO0 high (normal boot)
    handle.rts = True   # EN low (reset)
    time.sleep(0.1)
    handle.rts = False  # EN high -> run
    time.sleep(0.05)
    try:
        handle.reset_input_buffer()
    except Exception:
        pass


def monitor(
    port: Optional[str] = "auto",
    baud: int = 115200,
    framework: Optional[str] = None,
    project_path: Optional[str] = None,
    reset: bool = False,
) -> int:
    """Stream serial output until interrupted. Returns an exit code."""
    resolved = resolve_port(port)

    try:
        import serial  # type: ignore
    except ImportError:
        serial = None

    if serial is not None:
        try:
            handle = serial.Serial()
            handle.port = resolved
            handle.baudrate = baud
            handle.timeout = 1
            # ESP32-S3/C3/C6/P4 talk over the internal USB-Serial/JTAG
            # peripheral (Espressif VID 0x303A). pyserial asserts DTR/RTS on
            # open by default, which the USB-JTAG interprets as a bootloader
            # reset and can leave the chip stuck in download mode (App killed,
            # SoftAP stops). Deassert both before opening so monitoring never
            # resets the target. Safe for UART-bridge boards too.
            handle.dtr = False
            handle.rts = False
            handle.open()
        except Exception as exc:  # pyserial raises SerialException
            raise DeviceError(f"cannot open {resolved} @ {baud}: {exc}") from exc
        if reset:
            _reset_to_run(handle, resolved)
        print(f"Monitoring {resolved} @ {baud} (Ctrl+C to stop)", file=sys.stderr)
        try:
            while True:
                line = handle.readline()
                if line:
                    sys.stdout.write(line.decode("utf-8", errors="replace"))
                    sys.stdout.flush()
        except KeyboardInterrupt:
            return 0
        finally:
            handle.close()

    if framework == "espidf":
        idf = shutil.which("idf.py")
        if idf and project_path:
            try:
                return subprocess.call([idf, "-C", project_path, "-p", resolved, "monitor"])
            except KeyboardInterrupt:
                return 0
    pio = shutil.which("pio") or shutil.which("platformio")
    if pio:
        try:
            return subprocess.call(
                [pio, "device", "monitor", "-p", resolved, "-b", str(baud)]
            )
        except KeyboardInterrupt:
            return 0
    raise DeviceError(
        "pyserial is not installed and neither pio nor idf.py is available. "
        "Install pyserial: pip install pyserial"
    )
