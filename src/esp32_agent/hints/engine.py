"""Match logs, diagnostics and explicit codes to hints."""

from __future__ import annotations

from typing import List, Optional, Set

from .catalog import all_hints, get_hint
from .model import Hint


def _score(hint: Hint, text: str, stage: Optional[str]) -> int:
    lowered = text.lower()
    hits = [pattern for pattern in hint.match_any if pattern.lower() in lowered]
    if not hits:
        return 0
    score = sum(len(pattern) for pattern in hits)
    if stage and stage in hint.stages:
        score += 10
    return score


def match_text(text: str, stage: Optional[str] = None, limit: int = 5) -> List[Hint]:
    """Return the best matching hints for a log/error string."""
    if not text:
        return []
    scored = []
    for hint in all_hints():
        if stage and hint.stages and stage not in hint.stages:
            continue
        score = _score(hint, text, stage)
        if score:
            scored.append((score, hint))
    scored.sort(key=lambda item: (-item[0], item[1].code))
    seen: Set[str] = set()
    result: List[Hint] = []
    for _, hint in scored:
        if hint.code in seen:
            continue
        seen.add(hint.code)
        result.append(hint)
        if len(result) >= limit:
            break
    return result


def match_codes(codes: List[str]) -> List[Hint]:
    result: List[Hint] = []
    seen: Set[str] = set()
    for code in codes:
        hint = get_hint(code)
        if hint and hint.code not in seen:
            seen.add(hint.code)
            result.append(hint)
    return result


def render_hints(hints: List[Hint]) -> str:
    if not hints:
        return ""
    lines: List[str] = []
    for hint in hints:
        lines.append(f"[{hint.severity.upper()}] {hint.code}: {hint.title}")
        if hint.message:
            lines.append(f"  {hint.message}")
        for action in hint.actions:
            lines.append(f"  - {action}")
        for command in hint.commands:
            lines.append(f"  $ {command}")
        if hint.reference:
            lines.append(f"  Reference: {hint.reference}")
    return "\n".join(lines)
