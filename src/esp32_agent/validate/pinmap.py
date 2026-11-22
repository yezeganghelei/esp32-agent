"""Unified ESP32 pin-map validation.

Merges the rule semantics used by the three sibling skill projects into one
report shape (``ValidationReport``). The chip facts come from the vendored
ESP32 Workbench JSON data.
"""

from __future__ import annotations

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
