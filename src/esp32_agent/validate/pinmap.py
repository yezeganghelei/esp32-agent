"""Unified ESP32 pin-map validation.

Merges the rule semantics used by the three sibling skill projects into one
report shape (``ValidationReport``). The chip facts come from the vendored
ESP32 Workbench JSON data.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Set

from ..facts.loader import load_board
from ..models import (
    ERROR,
    WARNING,
    Chip,
    Issue,
    PinAssignment,
    ProjectSpec,
    ValidationReport,
)

# Function-name hints used only when ``direction`` is empty.
_OUTPUT_HINTS = (
    "LED",
    "OUT",
    "RELAY",
    "CS",
    "MOSI",
    "SCLK",
    "SCL",
    "TX",
    "BUZZER",
    "PWM",
    "ENABLE",
    "STEP",
    "DIR",
)
_INPUT_HINTS = ("BUTTON", "KEY", "IN", "RX", "MISO", "ADC", "SENSOR")

_PULL_OK = ("external_up", "up", "internal_up")
_MAX_CURRENT_MA = 200.0


def _is_output(pin: PinAssignment) -> bool:
    if pin.direction in ("output", "out"):
        return True
    if pin.direction in ("input", "in"):
        return False
    name = pin.function.upper()
    if any(hint in name for hint in _INPUT_HINTS):
        return False
    return any(hint in name for hint in _OUTPUT_HINTS)


def _pin_current_ma(pin: PinAssignment) -> float:
    if _is_output(pin) or pin.protocol_bus == "pwm":
        return 10.0
    if pin.protocol_bus in ("i2c", "spi", "uart"):
        return 2.0
    if pin.protocol_bus == "adc":
        return 1.0
    if pin.direction in ("input", "in"):
        return 0.0
    return 5.0


def _board_entry_matches(pin: PinAssignment, entry: Dict) -> bool:
    """Whether ``pin`` uses a board-reserved pin for its intended on-board role."""
    bus = (pin.protocol_bus or "").strip().lower()
    function = (pin.function or "").strip().upper()
    device = (pin.device or "").strip().upper()

    match_bus = {str(value).lower() for value in entry.get("match_bus", [])}
    if bus and bus in match_bus:
        return True

    for key, value in (("match_function", function), ("match_device", device)):
        tokens = [str(token).upper() for token in entry.get(key, [])]
        if value and any(token in value for token in tokens):
            return True
    return False


def _describe_pin(pin: PinAssignment) -> str:
    parts = [
        str(part) for part in (pin.function, pin.protocol_bus, pin.device) if part
    ]
    return " / ".join(parts) if parts else "this signal"


class _Collector:
    def __init__(self) -> None:
        self.errors: List[Issue] = []
        self.warnings: List[Issue] = []
        self._seen: Set[tuple] = set()

    def _add(self, bucket: List[Issue], issue: Issue) -> None:
        key = (issue.code, issue.gpio, issue.message)
        if key in self._seen:
            return
        self._seen.add(key)
        bucket.append(issue)

    def error(self, gpio: int, code: str, message: str) -> None:
        self._add(self.errors, Issue(gpio, code, message, ERROR))

    def warn(self, gpio: int, code: str, message: str) -> None:
        self._add(self.warnings, Issue(gpio, code, message, WARNING))


def _camera_kinds() -> tuple:
    return ("camera", "cam", "dvp")


def _validate_camera_devices(
    spec: ProjectSpec,
    chip: Chip,
    board: Optional[Dict],
    out: _Collector,
    seen: Dict[int, PinAssignment],
) -> None:
    devices = [
        device
        for device in spec.devices
        if (device.kind or "").strip().lower() in _camera_kinds()
    ]
    if not devices:
        return

    camera_board = ((board or {}).get("onboard") or {}).get("camera") if board else None
    flash = set(chip.flash_spi)
    strapping = chip.strapping_set
    valid = chip.gpio_set

    for device in devices:
        provided = {
            str(key).lower(): int(value) for key, value in (device.pins or {}).items()
        }

        def take(name: str, keys: List[str]) -> Optional[int]:
            if name in provided:
                return provided[name]
            if camera_board:
                for key in keys:
                    if camera_board.get(key) is not None:
                        return int(camera_board[key])
            return None

        resolved: Dict[str, Optional[int]] = {}
        for name, keys in (
            ("xclk", ["xclk"]),
            ("siod", ["siod", "sda"]),
            ("sioc", ["sioc", "scl"]),
            ("vsync", ["vsync"]),
            ("href", ["href"]),
            ("pclk", ["pclk"]),
        ):
            resolved[name] = take(name, keys)
        for index in range(8):
            resolved[f"d{index}"] = take(f"d{index}", [f"y{index + 2}", f"d{index}"])
        resolved["pwdn"] = provided.get("pwdn", -1)
        resolved["reset"] = provided.get("reset", -1)

        missing = [name for name, gpio in resolved.items() if gpio is None]
        if missing:
            out.error(
                -1,
                "CAMERA_PINS_MISSING",
                "camera pins missing: "
                + ", ".join(missing)
                + "; set device.pins or board onboard.camera.",
            )
            continue

        if camera_board and provided:
            mismatches: List[str] = []
            for name in ("xclk", "siod", "sioc", "vsync", "href", "pclk"):
                if name in provided and camera_board.get(name) is not None:
                    if int(camera_board[name]) != provided[name]:
                        mismatches.append(name)
            for index in range(8):
                key = f"y{index + 2}"
                if f"d{index}" in provided and camera_board.get(key) is not None:
                    if int(camera_board[key]) != provided[f"d{index}"]:
                        mismatches.append(f"d{index}")
            if mismatches:
                out.warn(
                    -1,
                    "CAMERA_BOARD_MISMATCH",
                    "camera pins differ from the board profile: "
                    + ", ".join(mismatches)
                    + ". Verify the schematic or update board.json.",
                )

        camera_gpios = set()
        assigned: Dict[int, str] = {}
        for name, gpio in resolved.items():
            if gpio is None or gpio < 0:
                continue
            label = "camera " + name.upper()
            if gpio not in valid:
                out.error(
                    gpio,
                    "INVALID_GPIO",
                    f"{label} uses GPIO{gpio}, not available on {chip.name}.",
                )
                continue
            camera_gpios.add(gpio)
            if gpio in flash:
                out.error(gpio, "FLASH_PIN", f"{label} uses flash pin GPIO{gpio}.")
            if gpio in strapping:
                out.warn(gpio, "STRAPPING_PIN", f"{label} uses strapping pin GPIO{gpio}.")
            if gpio in assigned:
                out.error(
                    gpio,
                    "DIRECT_CONFLICT",
                    f"camera signals {assigned[gpio]} and {name.upper()} share GPIO{gpio}.",
                )
            else:
                assigned[gpio] = name.upper()
            if name in ("xclk", "siod", "sioc") and gpio in chip.input_only:
                out.error(
                    gpio,
                    "INPUT_ONLY",
                    f"{label} must be an output; GPIO{gpio} is input-only.",
                )
            if name in ("xclk", "siod", "sioc") and gpio in chip.psram_pins:
                out.warn(gpio, "PSRAM_PIN", f"{label} shares a PSRAM pin GPIO{gpio}.")

        overlap_declared = camera_gpios & set(seen)
        if overlap_declared:
            out.error(
                min(overlap_declared),
                "DIRECT_CONFLICT",
                f"camera pins also assigned in spec.pins: {sorted(overlap_declared)}.",
            )

        sdcard = ((board or {}).get("onboard") or {}).get("sdcard") if board else None
        if sdcard and sdcard.get("pins"):
            sd_pins = {int(value) for value in sdcard["pins"].values()}
            overlap = sorted(camera_gpios & sd_pins)
            if overlap:
                out.error(
                    overlap[0],
                    "CAMERA_SD_CONFLICT",
                    "camera pins overlap the SD card pins: "
                    + ", ".join(str(gpio) for gpio in overlap)
                    + ". Check the board wiring.",
                )

        frame = str((device.params or {}).get("frame_size", "QVGA")).upper()
        psram_available = bool(
            spec.psram or (board and (board.get("psram_mb") or 0) > 0)
        )
        if frame not in ("QQVGA", "QVGA") and not psram_available:
            out.warn(
                -1,
                "CAMERA_NEEDS_PSRAM",
                f"camera frame size {frame} usually needs PSRAM; "
                "enable PSRAM or use QQVGA/QVGA.",
            )


def _validate_display_devices(
    spec: ProjectSpec,
    chip: Chip,
    board: Optional[Dict],
    out: _Collector,
    seen: Dict[int, PinAssignment],
) -> None:
    spi_kinds = ("st7789", "ili9341")
    i2c_kinds = ("ssd1306", "sh1106")
    devices = [
        device
        for device in spec.devices
        if (device.kind or "").strip().lower() in spi_kinds + i2c_kinds
    ]
    if not devices:
        return

    flash = set(chip.flash_spi)
    strapping = chip.strapping_set
    valid = chip.gpio_set
    reserved = (board.get("reserved") or {}) if board else {}

    for device in devices:
        kind = (device.kind or "").strip().lower()
        provided = {
            str(key).lower(): int(value) for key, value in (device.pins or {}).items()
        }
        section_name = "lcd" if kind in spi_kinds else "oled"
        section = ((board or {}).get("onboard") or {}).get(section_name) or {}

        if kind in spi_kinds:
            roles = {
                "mosi": (["mosi", "sda", "din"], True),
                "sclk": (["sclk", "sck", "clk"], True),
                "cs": (["cs"], True),
                "dc": (["dc", "a0"], True),
                "rst": (["rst", "reset"], True),
                "bl": (["bl", "blk", "backlight"], False),
            }
        else:
            roles = {
                "sda": (["sda"], True),
                "scl": (["scl", "sck"], True),
            }

        resolved: Dict[str, int] = {}
        missing: List[str] = []
        for role, (keys, required) in roles.items():
            if role in provided:
                resolved[role] = provided[role]
                continue
            value = None
            for key in keys:
                if section.get(key) is not None:
                    value = int(section[key])
                    break
            if value is not None:
                resolved[role] = value
            elif required:
                missing.append(role)

        if missing:
            code = "LCD_PINS_MISSING" if kind in spi_kinds else "OLED_PINS_MISSING"
            out.error(
                -1,
                code,
                f"{kind} pins missing: "
                + ", ".join(missing)
                + f"; set device.pins or board onboard.{section_name}.",
            )
            continue

        if section and provided:
            mismatches = [
                role
                for role, value in resolved.items()
                if role in provided
                and section.get(role) is not None
                and int(section[role]) != value
            ]
            if mismatches:
                out.warn(
                    -1,
                    "DISPLAY_BOARD_MISMATCH",
                    f"{kind} pins differ from the board profile: "
                    + ", ".join(mismatches)
                    + ". Verify or update board.json.",
                )

        assigned: Dict[int, str] = {}
        display_gpios = set()
        for role, gpio in resolved.items():
            if gpio is None or gpio < 0:
                continue
            label = f"{kind} {role.upper()}"
            if gpio not in valid:
                out.error(
                    gpio,
                    "INVALID_GPIO",
                    f"{label} uses GPIO{gpio}, not available on {chip.name}.",
                )
                continue
            display_gpios.add(gpio)
            if gpio in flash:
                out.error(gpio, "FLASH_PIN", f"{label} uses flash pin GPIO{gpio}.")
            if gpio in strapping:
                out.warn(gpio, "STRAPPING_PIN", f"{label} uses strapping pin GPIO{gpio}.")
            if gpio in assigned:
                out.error(
                    gpio,
                    "DIRECT_CONFLICT",
                    f"display signals {assigned[gpio]} and {role.upper()} share GPIO{gpio}.",
                )
            else:
                assigned[gpio] = role.upper()
            if gpio in chip.input_only:
                out.error(
                    gpio,
                    "INPUT_ONLY",
                    f"{label} must be an output; GPIO{gpio} is input-only.",
                )
            if str(gpio) in reserved:
                out.warn(
                    gpio,
                    "BOARD_RESERVED",
                    f"{label} uses a board-reserved pin GPIO{gpio}.",
                )

        overlap = display_gpios & set(seen)
        if overlap:
            out.error(
                min(overlap),
                "DIRECT_CONFLICT",
                f"display pins also assigned in spec.pins: {sorted(overlap)}.",
            )

        if kind in spi_kinds:
            pclk = int((device.params or {}).get("pclk_hz", 40000000))
            if pclk > 80000000:
                out.warn(
                    -1,
                    "DISPLAY_SPI_CLOCK",
                    f"LCD SPI clock {pclk} Hz exceeds the ESP32-S3 SPI limit (80 MHz).",
                )


def _parse_i2c_address(device, default: int) -> Optional[int]:
    value = (device.params or {}).get("address", default)
    if isinstance(value, int):
        return value
    try:
        return int(str(value), 0)
    except (TypeError, ValueError):
        return None


def _validate_sensor_devices(
    spec: ProjectSpec,
    chip: Chip,
    board: Optional[Dict],
    out: _Collector,
    seen: Dict[int, PinAssignment],
) -> None:
    defaults = {"bme280": 0x76, "bmp280": 0x76, "mpu6050": 0x68}
    devices = [
        device
        for device in spec.devices
        if (device.kind or "").strip().lower() in defaults
    ]
    if not devices:
        return

    flash = set(chip.flash_spi)
    strapping = chip.strapping_set
    valid = chip.gpio_set
    reserved = (board.get("reserved") or {}) if board else {}
    i2c_board = ((board or {}).get("onboard") or {}).get("i2c") if board else None

    addresses: Dict[int, str] = {}
    buses = set()

    for device in devices:
        kind = (device.kind or "").strip().lower()
        provided = {
            str(key).lower(): int(value) for key, value in (device.pins or {}).items()
        }
        resolved: Dict[str, int] = {}
        missing: List[str] = []
        for role, keys in (("sda", ["sda"]), ("scl", ["scl", "sck"])):
            if role in provided:
                resolved[role] = provided[role]
                continue
            value = None
            if i2c_board:
                for key in keys:
                    if i2c_board.get(key) is not None:
                        value = int(i2c_board[key])
                        break
            if value is not None:
                resolved[role] = value
            else:
                missing.append(role)

        if missing:
            out.error(
                -1,
                "SENSOR_PINS_MISSING",
                f"{kind} pins missing: "
                + ", ".join(missing)
                + "; set device.pins or board onboard.i2c.",
            )
            continue

        address = _parse_i2c_address(device, defaults[kind])
        if address is None or not (0x08 <= address <= 0x77):
            out.error(
                -1,
                "I2C_ADDRESS_INVALID",
                f"{kind} I2C address is invalid: {address}.",
            )
        elif address in addresses:
            out.error(
                -1,
                "I2C_ADDRESS_CONFLICT",
                f"{kind} and {addresses[address]} share I2C address 0x{address:02X}.",
            )
        else:
            addresses[address] = kind

        buses.add((resolved["sda"], resolved["scl"]))

        assigned: Dict[int, str] = {}
        for role, gpio in resolved.items():
            label = f"{kind} {role.upper()}"
            if gpio not in valid:
                out.error(
                    gpio,
                    "INVALID_GPIO",
                    f"{label} uses GPIO{gpio}, not available on {chip.name}.",
                )
                continue
            if gpio in flash:
                out.error(gpio, "FLASH_PIN", f"{label} uses flash pin GPIO{gpio}.")
            if gpio in strapping:
                out.warn(gpio, "STRAPPING_PIN", f"{label} uses strapping pin GPIO{gpio}.")
            if gpio in assigned:
                out.error(
                    gpio,
                    "DIRECT_CONFLICT",
                    f"{kind} signals {assigned[gpio]} and {role.upper()} share GPIO{gpio}.",
                )
            else:
                assigned[gpio] = role.upper()
            if gpio in chip.input_only:
                out.error(
                    gpio,
                    "INPUT_ONLY",
                    f"{label} must be I/O; GPIO{gpio} is input-only.",
                )
            if str(gpio) in reserved:
                out.warn(
                    gpio,
                    "BOARD_RESERVED",
                    f"{label} uses a board-reserved pin GPIO{gpio}.",
                )

        overlap = set(assigned) & set(seen)
        if overlap:
            out.error(
                min(overlap),
                "DIRECT_CONFLICT",
                f"{kind} pins also assigned in spec.pins: {sorted(overlap)}.",
            )

    if len(buses) > 1:
        out.warn(
            -1,
            "I2C_BUS_MISMATCH",
            f"sensors use different I2C buses {sorted(buses)}; they should share SDA/SCL.",
        )


_TOUCH_RANGES = {
    "esp32": (0, 9),
    "esp32s2": (1, 14),
    "esp32s3": (1, 14),
}
_TOUCH_GPIO = {
    "esp32": {0: 4, 1: 0, 2: 2, 3: 15, 4: 13, 5: 12, 6: 14, 7: 27, 8: 33, 9: 32},
    "esp32s2": {channel: channel for channel in range(1, 15)},
    "esp32s3": {channel: channel for channel in range(1, 15)},
}
_TOUCH_KINDS = ("touch", "touchpad", "touch_pad")


def _touch_channels(device, section: Optional[Dict]) -> List[int]:
    values = (device.params or {}).get("channels")
    if isinstance(values, list):
        return [int(value) for value in values]
    channels = []
    for key in (device.pins or {}):
        match = re.fullmatch(r"(?:ch|t)(\d+)", str(key).lower())
        if match:
            channels.append(int(match.group(1)))
    if not channels and section:
        for value in section.get("channels") or []:
            channels.append(int(value))
    return channels


def _validate_touch_devices(
    spec: ProjectSpec,
    chip: Chip,
    board: Optional[Dict],
    out: _Collector,
    seen: Dict[int, PinAssignment],
) -> None:
    devices = [
        device
        for device in spec.devices
        if (device.kind or "").strip().lower() in _TOUCH_KINDS
    ]
    if not devices:
        return

    bounds = _TOUCH_RANGES.get(chip.target)
    section = ((board or {}).get("onboard") or {}).get("touch") if board else None
    flash = set(chip.flash_spi)
    strapping = chip.strapping_set
    valid = chip.gpio_set
    reserved = (board.get("reserved") or {}) if board else {}

    for device in devices:
        if bounds is None:
            out.error(
                -1,
                "TOUCH_UNSUPPORTED_TARGET",
                f"touch is not supported on {chip.name} ({chip.target}).",
            )
            continue

        channels = _touch_channels(device, section)
        if not channels:
            out.error(
                -1,
                "TOUCH_CHANNELS_MISSING",
                "touch channels missing; set params.channels or device.pins ch<N>.",
            )
            continue

        low, high = bounds
        seen_channels = set()
        for channel in channels:
            if channel in seen_channels:
                out.error(
                    -1,
                    "TOUCH_CHANNEL_DUPLICATE",
                    f"touch channel {channel} is assigned more than once.",
                )
            seen_channels.add(channel)
            if channel < low or channel > high:
                out.error(
                    -1,
                    "TOUCH_INVALID_CHANNEL",
                    f"touch channel {channel} is out of range {low}..{high} on {chip.name}.",
                )

        pins = {
            str(key).lower(): int(value) for key, value in (device.pins or {}).items()
        }
        assigned: Dict[int, int] = {}
        for key, gpio in pins.items():
            match = re.fullmatch(r"(?:ch|t)(\d+)", key)
            if not match:
                continue
            channel = int(match.group(1))
            label = f"touch CH{channel}"
            if gpio not in valid:
                out.error(
                    gpio,
                    "INVALID_GPIO",
                    f"{label} uses GPIO{gpio}, not available on {chip.name}.",
                )
                continue
            if gpio in flash:
                out.error(gpio, "FLASH_PIN", f"{label} uses flash pin GPIO{gpio}.")
            if gpio in strapping:
                out.warn(gpio, "STRAPPING_PIN", f"{label} uses strapping pin GPIO{gpio}.")
            if gpio in assigned:
                out.error(
                    gpio,
                    "DIRECT_CONFLICT",
                    f"touch channels {assigned[gpio]} and {channel} share GPIO{gpio}.",
                )
            else:
                assigned[gpio] = channel
            if str(gpio) in reserved:
                out.warn(
                    gpio,
                    "BOARD_RESERVED",
                    f"{label} uses a board-reserved pin GPIO{gpio}.",
                )
            expected = _TOUCH_GPIO.get(chip.target, {}).get(channel)
            if expected is not None and expected != gpio:
                out.warn(
                    gpio,
                    "TOUCH_CHANNEL_GPIO_MISMATCH",
                    f"touch channel {channel} maps to GPIO{expected} on "
                    f"{chip.name}, not GPIO{gpio}.",
                )

        overlap = set(assigned) & set(seen)
        if overlap:
            out.error(
                min(overlap),
                "DIRECT_CONFLICT",
                f"touch pins also assigned in spec.pins: {sorted(overlap)}.",
            )


def validate_pinmap(spec: ProjectSpec, chip: Chip) -> ValidationReport:
    """Validate every pin in ``spec`` against ``chip`` facts."""
    out = _Collector()
    seen: Dict[int, PinAssignment] = {}
    current_ma = 0.0

    valid_gpios = chip.gpio_set
    flash = set(chip.flash_spi)
    input_only = set(chip.input_only)
    strapping = chip.strapping_set
    psram = set(chip.psram_pins)
    usb = set(chip.usb_jtag)
    uart0 = {g for g in (chip.uart0_tx, chip.uart0_rx) if g is not None}
    adc2 = set(chip.adc2)

    for pin in spec.pins:
        gpio = pin.gpio
        label = f"GPIO{gpio}"

        if gpio not in valid_gpios:
            out.error(gpio, "INVALID_GPIO", f"{label} is not available on {chip.name}.")
            continue

        if gpio in seen:
            out.error(gpio, "DIRECT_CONFLICT", f"{label} is assigned more than once.")
        else:
            seen[gpio] = pin

        if gpio in flash:
            out.error(gpio, "FLASH_PIN", f"{label} is used by the SPI flash and must not be assigned.")

        if gpio in input_only and _is_output(pin):
            out.error(gpio, "INPUT_ONLY", f"{label} is input-only and cannot drive an output.")

        if gpio in strapping:
            reason = chip.strapping.get(str(gpio), "strapping pin")
            out.warn(gpio, "STRAPPING_PIN", f"{label} is a strapping pin: {reason}")

        if gpio in psram:
            detail = f" ({chip.psram_condition})" if chip.psram_condition else ""
            out.warn(
                gpio,
                "PSRAM_PIN",
                f"{label} may be used by PSRAM on some modules{detail}.",
            )

        if gpio in usb:
            out.warn(gpio, "USB_JTAG", f"{label} is used by USB Serial/JTAG or USB OTG.")

        if gpio in uart0:
            out.warn(gpio, "UART0_CONSOLE", f"{label} is the UART0 console pin.")

        if gpio in adc2 and spec.wifi:
            if chip.adc2_policy == "forbidden":
                out.error(
                    gpio,
                    "ADC2_WIFI",
                    f"{label} is an ADC2 pin and cannot be used while Wi-Fi is enabled.",
                )
            else:
                out.warn(
                    gpio,
                    "ADC2_WIFI",
                    f"{label} is an ADC2 pin; coordinate with the Wi-Fi driver.",
                )

        if pin.protocol_bus == "i2c" and pin.pull not in _PULL_OK:
            out.warn(gpio, "MISSING_PULLUP", f"{label} is on I2C; add an external pull-up.")

        if pin.protocol_bus in ("onewire", "1wire") and pin.pull not in _PULL_OK:
            out.warn(gpio, "MISSING_PULLUP", f"{label} is 1-Wire; a 4.7k pull-up is required.")

        current_ma += _pin_current_ma(pin)

    board = load_board(spec.board) if spec.board else None
    board_name = None
    if board:
        board_name = board.get("name", spec.board)
        for raw_gpio, entry in (board.get("reserved") or {}).items():
            try:
                gpio = int(raw_gpio)
            except (TypeError, ValueError):
                continue
            pin = seen.get(gpio)
            if pin is None:
                continue
            if isinstance(entry, dict):
                if _board_entry_matches(pin, entry):
                    continue
                reason = entry.get("reason", "an on-board function")
            else:
                reason = str(entry)
            out.warn(
                gpio,
                "BOARD_RESERVED",
                f"GPIO{gpio} is wired to {reason} on {board_name}; "
                f"using it as {_describe_pin(pin)} may conflict.",
            )

        rgb_gpio = ((board.get("onboard") or {}).get("rgb_led") or {}).get("gpio")
        if rgb_gpio is not None:
            for pin in spec.pins:
                bus = (pin.protocol_bus or "").strip().lower()
                device = (pin.device or "").strip().upper()
                function = (pin.function or "").strip().upper()
                wants_rgb = (
                    bus in ("ws2812", "neopixel")
                    or "WS2812" in device
                    or "NEOPIXEL" in device
                    or "WS2812" in function
                    or "NEOPIXEL" in function
                )
                if wants_rgb and pin.gpio != int(rgb_gpio):
                    out.warn(
                        pin.gpio,
                        "BOARD_RGB_PIN",
                        f"On-board WS2812 is wired to GPIO{rgb_gpio} on "
                        f"{board_name}; GPIO{pin.gpio} will only drive an "
                        "external strip.",
                    )

    _validate_camera_devices(spec, chip, board, out, seen)
    _validate_display_devices(spec, chip, board, out, seen)
    _validate_sensor_devices(spec, chip, board, out, seen)
    _validate_touch_devices(spec, chip, board, out, seen)

    if current_ma > _MAX_CURRENT_MA:
        out.warn(
            -1,
            "ELECTRICAL_CURRENT",
            f"Estimated GPIO current {current_ma:.1f} mA exceeds the {_MAX_CURRENT_MA:.0f} mA budget.",
        )

    report = ValidationReport(
        errors=out.errors,
        warnings=out.warnings,
        summary={
            "target": chip.target,
            "total_pins": len(spec.pins),
            "errors": len(out.errors),
            "warnings": len(out.warnings),
            "current_draw_ma": round(current_ma, 1),
        },
    )
    if board:
        report.summary["board"] = board_name
        report.summary["board_id"] = board.get("board", spec.board)
    return report


def format_report(report: ValidationReport, chip: Optional[Chip] = None) -> str:
    """Render a human-readable report."""
    lines: List[str] = []
    status = "VALID" if report.valid else "INVALID"
    header = f"Validation: {status}"
    if chip is not None:
        header += f" ({chip.name})"
    lines.append(header)
    board = report.summary.get("board")
    if board:
        board_id = report.summary.get("board_id")
        suffix = f" ({board_id})" if board_id else ""
        lines.append(f"Board: {board}{suffix}")
    if report.errors:
        lines.append(f"Errors ({len(report.errors)}):")
        for issue in report.errors:
            lines.append(f"  [ERROR] GPIO{issue.gpio}: {issue.message} ({issue.code})")
    if report.warnings:
        lines.append(f"Warnings ({len(report.warnings)}):")
        for issue in report.warnings:
            lines.append(f"  [WARN]  GPIO{issue.gpio}: {issue.message} ({issue.code})")
    summary = report.summary
    lines.append(
        "Summary: {pins} pins, {err} errors, {warn} warnings, {cur} mA".format(
            pins=summary.get("total_pins", 0),
            err=summary.get("errors", 0),
            warn=summary.get("warnings", 0),
            cur=summary.get("current_draw_ma", 0),
        )
    )
    return "\n".join(lines)
