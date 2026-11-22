"""Classify build / flash / boot logs into hints."""

from __future__ import annotations

from typing import List, Optional

from ..hints import Hint, match_codes, match_text


def classify_log(
    text: str,
    stage: Optional[str] = None,
    codes: Optional[List[str]] = None,
    limit: int = 5,
) -> List[Hint]:
    hints: List[Hint] = []
    seen = set()
    if codes:
        for hint in match_codes(codes):
            if hint.code not in seen:
                seen.add(hint.code)
                hints.append(hint)
    for hint in match_text(text or "", stage=stage, limit=limit):
        if hint.code not in seen:
            seen.add(hint.code)
            hints.append(hint)
    return hints[:limit]
