"""Load and query the generated skill registry (no markdown parsing at runtime)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

_DATA = Path(__file__).resolve().parent / "data" / "registry.json"
_PACKAGE = Path(__file__).resolve().parent.parent

_CACHE: Optional[Dict[str, Any]] = None


def load_registry() -> Dict[str, Any]:
    global _CACHE
    if _CACHE is None:
        if not _DATA.exists():
            _CACHE = {"count": 0, "skills": []}
        else:
            _CACHE = json.loads(_DATA.read_text(encoding="utf-8"))
    return _CACHE


def _entries() -> List[Dict[str, Any]]:
    return list(load_registry().get("skills", []))


def list_skills(
    source: Optional[str] = None,
    skill_type: Optional[str] = None,
    query: Optional[str] = None,
    limit: Optional[int] = None,
) -> List[Dict[str, Any]]:
    entries = _entries()
    if source:
        entries = [entry for entry in entries if entry.get("source") == source]
    if skill_type:
        entries = [entry for entry in entries if entry.get("type") == skill_type]
    if query:
        entries = search_skills(query, limit=limit, source=source, skill_type=skill_type)
        return entries
    entries.sort(key=lambda entry: (entry.get("source", ""), entry.get("id", "")))
    return entries[:limit] if limit else entries


def search_skills(
    query: str,
    limit: int = 20,
    source: Optional[str] = None,
    skill_type: Optional[str] = None,
) -> List[Dict[str, Any]]:
    text = str(query or "").strip().lower()
    tokens = [token for token in re.split(r"[^a-z0-9]+", text) if token]
    scored: List[tuple] = []
    for entry in _entries():
        if source and entry.get("source") != source:
            continue
        if skill_type and entry.get("type") != skill_type:
            continue
        identifier = str(entry.get("id", "")).lower()
        description = str(entry.get("description", "")).lower()
        score = 0
        if text:
            if text in identifier:
                score += 10
            if text in description:
                score += 4
            for token in tokens:
                if token in identifier:
                    score += 3
                if token in description:
                    score += 1
        else:
            score = 1
        if score > 0:
            scored.append((score, entry))
    scored.sort(key=lambda item: (-item[0], item[1].get("id", "")))
    return [entry for _, entry in scored[:limit]]


def get_skill(identifier: str) -> Optional[Dict[str, Any]]:
    value = str(identifier or "").strip()
    if not value:
        return None
    entries = _entries()
    for entry in entries:
        if entry.get("id") == value:
            return entry
    if "/" in value:
        source, rest = value.split("/", 1)
        for entry in entries:
            if entry.get("source") == source and entry.get("id") == rest:
                return entry
    matches = [entry for entry in entries if value.lower() in str(entry.get("id", "")).lower()]
    if len(matches) == 1:
        return matches[0]
    if matches:
        return matches[0]
    return None


def skill_path(entry: Dict[str, Any]) -> Path:
    return _PACKAGE / str(entry.get("path", ""))


def read_skill(entry: Dict[str, Any], max_chars: Optional[int] = None) -> str:
    path = skill_path(entry)
    if not path.exists():
        return ""
    text = path.read_text(encoding="utf-8", errors="replace")
    if max_chars is not None:
        return text[:max_chars]
    return text
