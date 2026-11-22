"""Load chip and board facts from packaged JSON files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..models import Chip, normalize_target

_DATA_DIR = Path(__file__).resolve().parent
_CHIPS_DIR = _DATA_DIR / "chips"
_BOARDS_DIR = _DATA_DIR / "boards"

_CHIP_CACHE: Dict[str, Chip] = {}


def _read_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def list_targets() -> List[str]:
    """Return the sorted list of supported chip targets."""
    return sorted(path.stem for path in _CHIPS_DIR.glob("*.json"))


def _parse_chip(data: Dict[str, Any]) -> Chip:
    psram = data.get("psram") or {}
    usb = data.get("usb_jtag") or {}
    uart0 = data.get("uart0_default") or {}
    return Chip(
        target=str(data["target"]),
        name=str(data.get("name", data["target"])),
        arch=str(data.get("arch", "")),
        toolchain_prefix=str(data.get("toolchain_prefix", "")),
        gpios=[int(g) for g in data.get("gpios", [])],
        input_only=[int(g) for g in data.get("input_only", [])],
        no_internal_pull=[int(g) for g in data.get("no_internal_pull", [])],
        strapping={str(k): str(v) for k, v in (data.get("strapping") or {}).items()},
        flash_spi=[int(g) for g in data.get("flash_spi", [])],
        psram_pins=[int(g) for g in psram.get("pins", [])],
        psram_condition=str(psram.get("condition", "")),
        usb_jtag=[int(g) for g in usb.get("pins", [])],
        usb_note=str(usb.get("note", "")),
        jtag=[int(g) for g in data.get("jtag", [])],
        uart0_tx=(int(uart0["tx"]) if uart0.get("tx") is not None else None),
        uart0_rx=(int(uart0["rx"]) if uart0.get("rx") is not None else None),
        adc1={int(k): int(v) for k, v in (data.get("adc1") or {}).items()},
        adc2={int(k): int(v) for k, v in (data.get("adc2") or {}).items()},
        adc2_wifi_conflict=data.get("adc2_wifi_conflict"),
        has_wifi=bool(data.get("has_wifi", False)),
        has_ble=bool(data.get("has_ble", False)),
        has_bt_classic=bool(data.get("has_bt_classic", False)),
        notes=[str(n) for n in data.get("notes", [])],
        sources=[str(s) for s in data.get("sources", [])],
    )


def load_chip(target: str) -> Chip:
    """Load a chip by target name (e.g. ``esp32s3`` or ``ESP32-S3``)."""
    key = normalize_target(target)
    if key in _CHIP_CACHE:
        return _CHIP_CACHE[key]
    path = _CHIPS_DIR / f"{key}.json"
    if not path.exists():
        supported = ", ".join(list_targets())
        raise ValueError(f"unsupported target '{target}'. Supported: {supported}")
    chip = _parse_chip(_read_json(path))
    _CHIP_CACHE[key] = chip
    return chip


def load_board(name: str) -> Optional[Dict[str, Any]]:
    """Load an optional board profile. Returns ``None`` if unknown.

    A board profile is either a flat ``<id>.json`` file or, preferably, a
    ``<id>/board.json`` inside a per-board folder that also holds its README and
    schematic PDFs.
    """
    if not name:
        return None
    key = str(name).strip().lower().replace("_", "-").replace(" ", "-")
    candidates = list(_BOARDS_DIR.glob("*.json")) + list(
        _BOARDS_DIR.glob("*/board.json")
    )
    for path in candidates:
        data = _read_json(path)
        field = (
            str(data.get("board", ""))
            .strip()
            .lower()
            .replace("_", "-")
            .replace(" ", "-")
        )
        if field == key or field.replace("-", "") == key.replace("-", ""):
            return data
    return None
