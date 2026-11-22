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
from typing import Any, Dict, List, Optional, Tuple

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
    r"(ESP32-[A-Z0-9]+-(?:WROOM|WROVER)-[0-9]+[A-Z]?(?:-N\d+R\d+)?(?![A-Z]))",
    re.IGNORECASE,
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


_PINOUT_STOPWORDS = {
    "FREENOVE",
    "ESP32-S3",
    "ESP32S3",
    "WROOM",
    "PINOUT",
    "3V3",
    "5V",
    "GND",
    "RST",
}


def extract_pdf_ocr(path: Path) -> Tuple[List[Dict[str, Any]], int, int]:
    """Render the first page and OCR it (requires the optional OCR extras).

    Returns ``(items, width, height)`` where each item has ``text``/``x``/``y``.
    """
    try:
        import numpy as np
        import pypdfium2 as pdfium
        from rapidocr_onnxruntime import RapidOCR
    except ImportError as exc:  # pragma: no cover - only without extras
        raise RuntimeError(
            "OCR requires extra packages. Install with: "
            "pip install 'esp32-agent[ocr]'  (pypdfium2 + rapidocr-onnxruntime)"
        ) from exc

    pdf = pdfium.PdfDocument(str(path))
    page = pdf[0]
    bitmap = page.render(scale=300 / 72.0)
    image = bitmap.to_pil()
    width, height = image.size
    engine = RapidOCR()
    result, _ = engine(np.array(image))

    items: List[Dict[str, Any]] = []
    for box, text, score in result or []:
        xs = [point[0] for point in box]
        ys = [point[1] for point in box]
        items.append(
            {
                "text": str(text),
                "x": sum(xs) / len(xs),
                "y": sum(ys) / len(ys),
                "score": float(score),
            }
        )
    return items, width, height


def ocr_text(items: List[Dict[str, Any]]) -> str:
    return "\n".join(item["text"] for item in items)


def _gpio_number(text: str) -> Optional[int]:
    token = str(text).strip().upper().replace(" ", "")
    if not (token.startswith("GP") or token.startswith("IO")):
        return None
    digits = re.sub(r"\D", "", token)
    if not digits:
        return None
    value = int(digits[-2:]) if len(digits) >= 2 else int(digits)
    return value if 0 <= value <= 64 else None


def _is_pinout_function(text: str) -> bool:
    value = str(text).strip()
    upper = value.upper()
    if not value or upper in _PINOUT_STOPWORDS or "FREENOVE" in upper:
        return False
    if re.fullmatch(r"[-*]?\d+[-*]?", value):
        return False
    if not re.search(r"[A-Za-z]", value):
        return False
    return len(value) >= 2


def parse_pinout(
    items: List[Dict[str, Any]], width: int, height: int
) -> Dict[str, List[str]]:
    """Associate pinout-table function labels with their GPIO numbers.

    Rows are grouped by OCR ``y``; each function label is assigned to the
    nearest GPIO token in the same row. Returns ``gpio -> [functions]``.
    """
    if not items or width <= 0 or height <= 0:
        return {}
    filtered = [
        item
        for item in items
        if item["x"] > 0.28 * width
        and item["y"] > 0.10 * height
        and not (0.55 * width < item["x"] < 0.66 * width)
    ]
    filtered.sort(key=lambda item: item["y"])

    rows: List[List[Dict[str, Any]]] = []
    current: List[Dict[str, Any]] = []
    row_y = None
    for item in filtered:
        if row_y is None or abs(item["y"] - row_y) <= 14:
            current.append(item)
            if row_y is None:
                row_y = item["y"]
        else:
            rows.append(current)
            current = [item]
            row_y = item["y"]
    if current:
        rows.append(current)

    functions: Dict[str, set] = {}
    for row in rows:
        gpios = [
            (gpio, item["x"])
            for item in row
            for gpio in [_gpio_number(item["text"])]
            if gpio is not None
        ]
        if not gpios:
            continue
        for item in row:
            if _gpio_number(item["text"]) is not None:
                continue
            if not _is_pinout_function(item["text"]):
                continue
            gpio = min(gpios, key=lambda pair: abs(pair[1] - item["x"]))[0]
            functions.setdefault(str(gpio), set()).add(item["text"].strip())
    return {
        gpio: sorted(values)
        for gpio, values in sorted(functions.items(), key=lambda pair: int(pair[0]))
    }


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


def detect_name(text: str, board_id: str, filename: Optional[str] = None) -> str:
    for raw in text.splitlines():
        line = " ".join(raw.split())
        if re.search(r"ESP32", line, re.IGNORECASE) and re.search(
            r"(CORE)?BOARD", line, re.IGNORECASE
        ):
            return line
    if filename:
        stem = re.sub(r"\.pdf$", "", filename, flags=re.IGNORECASE)
        stem = re.sub(
            r"[_-]?(schematic|schema|sch|pinout)\b", "", stem, flags=re.IGNORECASE
        )
        stem = " ".join(stem.replace("_", " ").split()).strip(" -_")
        if re.search(r"ESP32", stem, re.IGNORECASE):
            return stem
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


_CAMERA_DEFINE_RE = re.compile(
    r"#define\s+([A-Z0-9_]+)_GPIO_NUM\s+(-?\d+)", re.IGNORECASE
)


def detect_camera(text: str) -> Optional[Dict[str, Any]]:
    """Detect a DVP camera connector (e.g. CAMERA_MODEL_ESP32S3_EYE defines)."""
    signals: Dict[str, Any] = {}
    for match in _CAMERA_DEFINE_RE.finditer(text):
        name = match.group(1).strip().lower()
        gpio = int(match.group(2))
        if gpio >= 0:
            signals[name] = gpio
    if not any(key in signals for key in ("xclk", "pclk", "vsync", "href")):
        return None
    camera: Dict[str, Any] = {"interface": "DVP"}
    camera.update(signals)
    if re.search(r"CAMERA_MODEL_ESP32S3_EYE", text, re.IGNORECASE):
        camera["model_hint"] = "CAMERA_MODEL_ESP32S3_EYE"
    return camera


def detect_sdcard(text: str) -> Optional[Dict[str, Any]]:
    """Detect an SD card socket by its SD_HOST_* nets."""
    nets: Dict[str, str] = {}
    for key, net in (
        ("cmd", "SD_HOST_CMD"),
        ("clk", "SD_HOST_CLK"),
        ("data", "SD_HOST_DATA"),
    ):
        if re.search(r"\b" + net + r"\b", text):
            nets[key] = net
    if len(nets) < 2:
        return None
    return {
        "interface": "SDMMC",
        "nets": nets,
        "note": "SD card socket present; GPIO mapping not in the PDF text layer",
    }


def detect_ws2812(text: str) -> Optional[Dict[str, Any]]:
    """Detect an on-board WS2812 when its data GPIO is not identifiable."""
    if re.search(r"WS2812", text, re.IGNORECASE):
        return {
            "type": "ws2812",
            "note": "on-board WS2812 present; data GPIO not in the PDF text layer",
        }
    return None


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
    pin_functions: Optional[Dict[str, List[str]]] = None,
    sources: Optional[List[str]] = None,
) -> Dict[str, Any]:
    detected_target = target or detect_target(text) or "esp32s3"
    chip = None
    try:
        chip = load_chip(detected_target)
    except ValueError:
        chip = None

    profile: Dict[str, Any] = {
        "board": board_id,
        "name": name or detect_name(text, board_id, pdf_name),
        "target": detected_target,
    }

    detected_module, detected_flash, detected_psram = detect_module_flash(text)
    if module:
        detected_module = module
    if flash_mb is not None:
        detected_flash = flash_mb
    if psram_mb is not None:
        detected_psram = psram_mb

    if detected_module and detected_flash and detected_psram:
        base = re.sub(r"[-_ ]?N\d+R\d+$", "", detected_module)
        detected_module = (
            base
            + "-N"
            + str(int(detected_flash))
            + "R"
            + str(int(detected_psram))
        )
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

    camera = detect_camera(text)
    if camera:
        onboard["camera"] = camera
        for signal, value in camera.items():
            if signal in ("interface", "model_hint"):
                continue
            reserved.setdefault(
                str(value),
                _reserved_entry(
                    "the camera/DVP signal " + signal.upper(),
                    match_bus=["camera", "dvp"],
                    match_function=[signal.upper(), "CAMERA", "DVP", "CSI"],
                ),
            )
        if "siod" in camera and "sioc" in camera:
            onboard["i2c_camera"] = {"sda": camera["siod"], "scl": camera["sioc"]}

    sdcard = detect_sdcard(text)
    if sdcard:
        onboard["sdcard"] = sdcard

    if "rgb_led" not in onboard:
        ws2812 = detect_ws2812(text)
        if ws2812:
            onboard["rgb_led"] = ws2812

    if pin_functions:
        profile["pin_functions"] = pin_functions
        camera_entry = onboard.get("camera")
        for gpio, funcs in pin_functions.items():
            for func in funcs:
                normalized = func.upper().replace(" ", "_")
                if normalized.startswith("CAM_"):
                    signal = normalized[4:].lower()
                    signal = {
                        "vysnc": "vsync",
                        "vsyn": "vsync",
                        "vysn": "vsync",
                    }.get(signal, signal)
                    if camera_entry is None:
                        camera_entry = {"interface": "DVP"}
                        onboard["camera"] = camera_entry
                    camera_entry[signal] = int(gpio)
                    reserved.setdefault(
                        gpio,
                        _reserved_entry(
                            "the camera/DVP signal " + signal.upper(),
                            match_bus=["camera", "dvp"],
                            match_function=[signal.upper(), "CAMERA", "DVP", "CSI"],
                        ),
                    )
                elif normalized in ("SD_CMD", "SD_CLK", "SD_DATA"):
                    role = {
                        "SD_CMD": "cmd",
                        "SD_CLK": "clk",
                        "SD_DATA": "data",
                    }[normalized]
                    sdcard_entry = onboard.setdefault(
                        "sdcard", {"interface": "SDMMC"}
                    )
                    sdcard_entry.setdefault("pins", {})[role] = int(gpio)
                    sdcard_entry["note"] = (
                        "SD card socket (SDMMC); verify bus width against the schematic."
                    )
                    reserved.setdefault(
                        gpio,
                        _reserved_entry(
                            "the SD card " + role.upper() + " line",
                            match_bus=["sdmmc", "sd"],
                            match_function=["SD", "SDMMC", normalized],
                        ),
                    )
                elif "WS2812" in normalized:
                    onboard["rgb_led"] = {"type": "ws2812", "gpio": int(gpio)}
                    reserved.setdefault(
                        gpio,
                        _reserved_entry(
                            "the on-board WS2812/RGB LED data line",
                            match_bus=["ws2812", "neopixel"],
                            match_device=["WS2812", "NEOPIXEL", "RGB", "LED"],
                            match_function=["WS2812", "NEOPIXEL", "RGB", "LED"],
                        ),
                    )
                elif normalized in ("LED_ON", "LED"):
                    onboard["led"] = {"gpio": int(gpio), "note": "on-board LED"}
                    reserved.setdefault(
                        gpio,
                        _reserved_entry(
                            "the on-board LED",
                            match_function=["LED"],
                        ),
                    )
        camera_entry = onboard.get("camera") or {}
        if "siod" in camera_entry and "sioc" in camera_entry:
            onboard["i2c_camera"] = {
                "sda": camera_entry["siod"],
                "scl": camera_entry["sioc"],
            }

    has_boot_button = bool(re.search(r"BOOT", text, re.IGNORECASE)) or (
        re.search(r"GPIO0\b", text) is not None
        and re.search(r"SWITCH|BUTTON|KEY", text, re.IGNORECASE) is not None
    )
    if has_boot_button and detected_target in (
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
    if "module" in profile:
        notes.append(
            "Module/flash/PSRAM variant prefers the PDF filename; verify against the physical module marking."
        )
    profile["notes"] = notes
    if sources:
        profile["sources"] = list(sources)
    elif pdf_name:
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
    ocr: bool = False,
) -> Tuple[Path, Dict[str, Any]]:
    folder = Path(folder)
    if not folder.is_dir():
        raise ValueError(f"board folder not found: {folder}")

    if pdf:
        pdfs = [Path(pdf)]
    else:
        pdfs = sorted(folder.glob("*.pdf")) + sorted(folder.glob("*.PDF"))
    if not pdfs:
        raise ValueError("no PDF found in the board folder (use --pdf)")

    texts: List[str] = []
    pin_functions: Dict[str, set] = {}
    sources: List[str] = []
    ocr_used = False
    ocr_skipped = False

    for path in pdfs:
        sources.append(path.name)
        text = extract_pdf_text(path)
        # Prefix the filename so module/flash part numbers in it (e.g. N16R8)
        # are picked up even when the text layer omits the module suffix.
        texts.append(path.name + "\n" + text)
        if ocr or len(text.strip()) < 200:
            try:
                items, width, height = extract_pdf_ocr(path)
            except Exception:
                ocr_skipped = True
                continue
            ocr_used = True
            texts.append(ocr_text(items))
            for gpio, funcs in parse_pinout(items, width, height).items():
                pin_functions.setdefault(gpio, set()).update(funcs)

    merged_pin_functions = {
        gpio: sorted(values)
        for gpio, values in sorted(
            pin_functions.items(), key=lambda pair: int(pair[0])
        )
    }
    profile = build_profile(
        board_id or folder.name,
        "\n".join(texts),
        pdf_name=pdfs[0].name,
        target=target,
        name=name,
        module=module,
        flash_mb=flash_mb,
        psram_mb=psram_mb,
        psram_mode=psram_mode,
        pin_functions=merged_pin_functions or None,
        sources=sources,
    )
    if ocr_used:
        profile.setdefault("notes", []).append(
            "Pin functions were OCR'd from image-based pinout PDF(s); verify against the drawing."
        )
    if ocr_skipped:
        profile.setdefault("notes", []).append(
            "Some image-based PDFs were not OCR'd; install 'esp32-agent[ocr]' for pin extraction."
        )
    profile.setdefault("notes", []).append(
        "Generated " + datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    )
    out = write_profile(folder, profile, force=force)
    return out, profile
