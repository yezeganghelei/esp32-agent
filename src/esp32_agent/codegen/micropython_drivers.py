"""Load bundled MicroPython driver sources for generated projects."""

from __future__ import annotations

from pathlib import Path
from typing import Dict

_DRIVER_DIR = Path(__file__).with_name("drivers")


def driver_files(*names: str) -> Dict[str, str]:
    files: Dict[str, str] = {}
    for name in names:
        files[f"lib/{name}"] = (_DRIVER_DIR / name).read_text(encoding="utf-8")
    return files
