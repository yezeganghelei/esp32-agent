"""Load the curated hint catalog."""

from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

from .model import Hint

_DATA = Path(__file__).resolve().parent / "data" / "hints.json"
_CACHE: Optional[List[Hint]] = None


def all_hints() -> List[Hint]:
    global _CACHE
    if _CACHE is None:
        if not _DATA.exists():
            _CACHE = []
        else:
            raw = json.loads(_DATA.read_text(encoding="utf-8"))
            _CACHE = [Hint.from_dict(item) for item in raw.get("hints", [])]
    return list(_CACHE)


def get_hint(code: str) -> Optional[Hint]:
    key = str(code or "").strip().lower()
    for hint in all_hints():
        if hint.code.lower() == key:
            return hint
    return None
