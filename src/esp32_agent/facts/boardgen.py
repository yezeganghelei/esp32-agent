"""Generate a board profile (``board.json``) from a schematic PDF.

This is a best-effort, heuristic extractor. It looks at the PDF text layer to
infer the log board name, chip target, module (flash/PSRAM), on-board functions
(RGB/WS2812, BOOT button, USB, UART0) and header pin maps.

Always review the generated ``board.json`` against the schematic: pin numbers
and part numbers that cannot be read from the text layer are left out rather
than guessed.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from .loader import load_chip

_TARGET_PATTERNS = (
    (r"ESP32[-_ ]?S3", "esp32s3"),
    (r"ESP32[-_ ]?S2", "esp32s2"),
    (r"ESP32[-_ ]?C6", "esp32c6"),
    (r"ESP32[-_ ]?C5", "esp32c5"),
    (r"ESP32[-_ ]?C3", "esp32c3"),
    (r"ESP32[-_ ]?C2", "esp32c2"),
    (r"ESP32[-_ ]?H2", "esp32h2"),
    (r"ESP32[-_ ]?P4", "esp32p4"),
)

_MODULE_RE = re.compile(
    r"(ESP32-[A-Z0-9]+-(?:WROOM|WROVER)-[0-9A-Z]+(?:-N\d+R\d+)?)", re.IGNORECASE
)
_NXR_RE = re.compile(r"N(\d+)R(\d+)", re.IGNORECASE)


def extract_pdf_text(path: Path) -> str:
    """Return the concatenated text layer of ``path`` (requires ``pypdf``)."""
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover - exercised only when pypdf is missing
        raise RuntimeError(
            "PDF support requires pypdf. Install it with: "
            "pip install pypdf  (or: pip install 'esp32-agent[pdf]')"
        ) from exc
    reader = PdfReader(str(path))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def find_schematic(folder: Path) -> Optional[Path]:
    """Pick the most likely schematic PDF in ``folder``."""
    pdfs = sorted(folder.glob("*.pdf")) + sorted(folder.glob("*.PDF"))
    if not pdfs:
        return None
    for path in pdfs:
        if re.search(r"SCH|SCHEM", path.name, re.IGNORECASE):
            return path
    return pdfs[0]


def detect_target(text: str) -> Optional[str]:
    upper = text.upper()
    for pattern, target in _TARGET_PATTERNS:
        if re.search(pattern, upper):
            return target
    return None


def detect_name(text: str, board_id: str) -> str:
    for raw in text.splitlines():
        line = " ".join(raw.split())
        if re.search(r"ESP32", line, re.IGNORECASE) and re.search(
            r"(CORE)?BOARD", line, re.IGNORECASE
        ):
            return line
    return board_id


def detect_module_flash(
    text: str,
) -> Tuple[Optional[str], Optional[int], Optional[int]]:
    module = None
    match = _MODULE_RE.search(text)
    if match:
        module = match.group(1)

    flash_mb = None
    psram_mb = None
    nxr = _NXR_RE.search(text)
    if nxr:
        flash_mb = int(nxr.group(1))
        psram_mb = int(nxr.group(2))
    return module, flash_mb, psram_mb


def detect_rgb_gpio(text: str) -> Optional[int]:
    candidates = []
    for match in re.finditer(r"RGB\w*[^\n]{0,30}?GPIO(\d+)", text, re.IGNORECASE):
        candidates.append(int(match.group(1)))
    for match in re.finditer(r"GPIO(\d+)[^\n]{0,30}?RGB", text, re.IGNORECASE):
        candidates.append(int(match.group(1)))
    for match in re.finditer(r"PIRGB\d+[^\n]*?NLGPIO(\d+)", text, re.IGNORECASE):
        candidates.append(int(match.group(1)))
    if not candidates:
        return None
    return Counter(candidates).most_common(1)[0][0]


def detect_headers(text: str) -> Dict[str, Dict[str, int]]:
    """Map ``NLGPIOxx`` nets to header pins (``PIJ<header><pin>`` pads).

    Schematic PDFs often emit each pad/net token on its own line and put the
    pads *before* the ``NLGPIOxx`` label, so parse the token stream instead of
    lines. Any ``NL...`` label resets the pending pads. Because large nets such
    as GND have no ``NL...`` label and can leave stray header pads in the
    pending list, only the **last** header pad (closest to the label) is kept.
    """
    headers: Dict[str, Dict[str, int]] = {}
    pending = []
    for token in text.split():
        if token.startswith("NL"):
            match = re.fullmatch(r"NLGPIO(\d+)", token)
            if match:
                gpio = int(match.group(1))
                last_pad = None
                for pad in pending:
                    if re.fullmatch(r"PIJ([12])(\d{2,3})", pad):
                        last_pad = pad
                if last_pad is not None:
                    pad_match = re.fullmatch(r"PIJ([12])(\d{2,3})", last_pad)
                    header = "J" + pad_match.group(1)
                    pin = int(pad_match.group(2))
                    headers.setdefault(header, {})[str(pin)] = gpio
            pending = []
            continue
        if token.startswith("PI"):
            pending.append(token)
    return headers


def _reserved_entry(reason: str, **matches: Any) -> Dict[str, Any]:
    entry: Dict[str, Any] = {"reason": reason}
    for key, value in matches.items():
        entry[key] = value
    return entry


def build_profile(
    board_id: str,
    text: str,
    pdf_name: Optional[str] = None,
    target: Optional[str] = None,
    name: Optional[str] = None,
    module: Optional[str] = None,
    flash_mb: Optional[int] = None,
    psram_mb: Optional[int] = None,
    psram_mode: Optional[str] = None,
) -> Dict[str, Any]:
    detected_target = target or detect_target(text) or "esp32s3"
    chip = None
    try:
        chip = load_chip(detected_target)
    except ValueError:
        chip = None

    profile: Dict[str, Any] = {
        "board": board_id,
        "name": name or detect_name(text, board_id),
        "target": detected_target,
    }

    detected_module, detected_flash, detected_psram = detect_module_flash(text)
    if module:
        detected_module = module
    if flash_mb is not None:
        detected_flash = flash_mb
    if psram_mb is not None:
        detected_psram = psram_mb

    if detected_module:
        profile["module"] = detected_module
    if detected_flash:
        profile["flash_size_mb"] = int(detected_flash)
    if detected_psram:
        profile["psram_mb"] = int(detected_psram)
        profile["psram_mode"] = psram_mode or ("oct" if int(detected_psram) >= 8 else "quad")

    reserved: Dict[str, Any] = {}
    onboard: Dict[str, Any] = {}

    rgb_gpio = detect_rgb_gpio(text)
    if rgb_gpio is not None:
        reserved[str(rgb_gpio)] = _reserved_entry(
            "the on-board WS2812/RGB LED data line",
            match_bus=["ws2812", "neopixel"],
            match_device=["WS2812", "NEOPIXEL", "RGB", "LED"],
            match_function=["WS2812", "NEOPIXEL", "RGB", "LED"],
        )
        onboard["rgb_led"] = {"type": "ws2812", "gpio": rgb_gpio}

    if re.search(r"BOOT", text, re.IGNORECASE) and detected_target in (
        "esp32",
        "esp32s2",
        "esp32s3",
    ):
        reserved.setdefault(
            "0",
            _reserved_entry(
                "the BOOT/download button and GPIO0 boot strapping",
                match_function=["BOOT", "BUTTON", "KEY"],
            ),
        )
        onboard.setdefault("boot_button", {"gpio": 0})

    if chip is not None:
        for gpio in chip.usb_jtag:
            reserved.setdefault(
                str(gpio),
                _reserved_entry(
                    "native USB (USB Serial/JTAG / OTG)",
                    match_function=["USB"],
                ),
            )
        if chip.usb_jtag:
            onboard["usb_native"] = {"pins": list(chip.usb_jtag)}

        uart0: Dict[str, int] = {}
        if chip.uart0_tx is not None:
            reserved.setdefault(
                str(chip.uart0_tx),
                _reserved_entry(
                    "UART0 console TX", match_function=["TX", "TXD", "UART_TX"]
                ),
            )
            uart0["tx"] = chip.uart0_tx
        if chip.uart0_rx is not None:
            reserved.setdefault(
                str(chip.uart0_rx),
                _reserved_entry(
                    "UART0 console RX", match_function=["RX", "RXD", "UART_RX"]
                ),
            )
            uart0["rx"] = chip.uart0_rx
        if uart0:
            onboard["uart0"] = uart0

    if reserved:
        profile["reserved"] = reserved
    if onboard:
        profile["onboard"] = onboard

    headers = detect_headers(text)
    if headers:
        profile["headers"] = headers

    notes = [
        "Auto-generated by scripts/generate_board_profile.py; review against the schematic.",
        "Only values found in the PDF text layer are emitted; unlisted header pins are power/GND or unverified.",
    ]
    if "flash_size_mb" not in profile:
        notes.append(
            "Flash size not detected; pass --flash-mb (and --psram-mb) or use a module part number like N16R8."
        )
    profile["notes"] = notes
    if pdf_name:
        profile["sources"] = [pdf_name]
    return profile


def write_profile(folder: Path, profile: Dict[str, Any], force: bool = False) -> Path:
    folder = Path(folder)
    out = folder / "board.json"
    if out.exists() and not force:
        raise ValueError(f"{out} already exists (use --force to overwrite)")
    out.write_text(
        json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return out


def generate_board_profile(
    folder: Path,
    pdf: Optional[Path] = None,
    board_id: Optional[str] = None,
    name: Optional[str] = None,
    target: Optional[str] = None,
    module: Optional[str] = None,
    flash_mb: Optional[int] = None,
    psram_mb: Optional[int] = None,
    psram_mode: Optional[str] = None,
    force: bool = False,
) -> Tuple[Path, Dict[str, Any]]:
    folder = Path(folder)
    if not folder.is_dir():
        raise ValueError(f"board folder not found: {folder}")
    pdf_path = Path(pdf) if pdf else find_schematic(folder)
    if pdf_path is None or not pdf_path.is_file():
        raise ValueError("no schematic PDF found in the board folder (use --pdf)")

    text = extract_pdf_text(pdf_path)
    profile = build_profile(
        board_id or folder.name,
        text,
        pdf_name=pdf_path.name,
        target=target,
        name=name,
        module=module,
        flash_mb=flash_mb,
        psram_mb=psram_mb,
        psram_mode=psram_mode,
    )
    profile.setdefault("notes", []).append(
        "Generated " + datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    )
    out = write_profile(folder, profile, force=force)
    return out, profile
