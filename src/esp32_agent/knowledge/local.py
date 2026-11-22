"""Local knowledge index (knowledge docs + vendored skills), usable offline."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

_DATA = Path(__file__).resolve().parent / "data" / "registry.json"
_PACKAGE = Path(__file__).resolve().parent.parent
_CACHE: Optional[Dict[str, Any]] = None


def load_local_registry() -> Dict[str, Any]:
    global _CACHE
    if _CACHE is None:
        if not _DATA.exists():
            _CACHE = {"count": 0, "docs": []}
        else:
            _CACHE = json.loads(_DATA.read_text(encoding="utf-8"))
    return _CACHE


def list_docs(
    doc_type: Optional[str] = None,
    query: Optional[str] = None,
    limit: Optional[int] = None,
) -> List[Dict[str, Any]]:
    docs = list(load_local_registry().get("docs", []))
    if doc_type:
        docs = [doc for doc in docs if doc.get("type") == doc_type]
    if query:
        docs = [doc for doc in search_docs(query, limit=limit or 20) if doc.get("kind") == "local"]
        return docs
    docs.sort(key=lambda doc: doc.get("id", ""))
    return docs[:limit] if limit else docs


def _tokens(query: str) -> List[str]:
    return [token for token in re.split(r"[^a-z0-9]+", query.lower()) if token]


def _score(query: str, title: str, text: str) -> int:
    q = query.lower().strip()
    title_l = title.lower()
    text_l = text.lower()
    score = 0
    if q and q in title_l:
        score += 10
    if q and q in text_l:
        score += 4
    for token in _tokens(query):
        if token in title_l:
            score += 3
        if token in text_l:
            score += 1
    return score


def _doc_entry(doc: Dict[str, Any], score: int) -> Dict[str, Any]:
    return {
        "kind": "local",
        "id": doc.get("id"),
        "title": doc.get("title"),
        "source": "knowledge",
        "type": doc.get("type"),
        "path": doc.get("path"),
        "snippet": doc.get("description"),
        "score": score,
    }


def _skill_entry(skill: Dict[str, Any], score: int) -> Dict[str, Any]:
    return {
        "kind": "skill",
        "id": skill.get("id"),
        "title": skill.get("id"),
        "source": skill.get("source"),
        "type": skill.get("type"),
        "path": skill.get("path"),
        "snippet": skill.get("description"),
        "score": score,
    }


def search_docs(query: str, limit: int = 10) -> List[Dict[str, Any]]:
    docs = load_local_registry().get("docs", [])
    scored = []
    for doc in docs:
        text = " ".join(
            [
                str(doc.get("title", "")),
                str(doc.get("description", "")),
                " ".join(str(item) for item in doc.get("triggers", [])),
            ]
        )
        score = _score(query, str(doc.get("title", "")), text)
        if score:
            scored.append((score, doc))
    scored.sort(key=lambda item: (-item[0], item[1].get("id", "")))
    return [_doc_entry(doc, score) for score, doc in scored[:limit]]


def _search_skills(query: str, limit: int) -> List[Dict[str, Any]]:
    from ..skills import load_registry

    scored = []
    for skill in load_registry().get("skills", []):
        text = " ".join(
            [
                str(skill.get("id", "")),
                str(skill.get("description", "")),
                " ".join(str(item) for item in skill.get("triggers", [])),
            ]
        )
        score = _score(query, str(skill.get("id", "")), text)
        if score:
            scored.append((score, skill))
    scored.sort(key=lambda item: (-item[0], item[1].get("id", "")))
    return [_skill_entry(skill, score) for score, skill in scored[:limit]]


def search_local(query: str, limit: int = 20) -> List[Dict[str, Any]]:
    """Search knowledge docs and the vendored skill registry, offline."""
    results = search_docs(query, limit=limit)
    results.extend(_search_skills(query, limit=limit))
    results.sort(key=lambda item: (-item.get("score", 0), str(item.get("id", ""))))
    return results[:limit]


def get_doc(identifier: str) -> Optional[Dict[str, Any]]:
    value = str(identifier or "").strip()
    docs = load_local_registry().get("docs", [])
    for doc in docs:
        if doc.get("id") == value:
            return doc
    matches = [
        doc
        for doc in docs
        if value.lower() in str(doc.get("id", "")).lower()
        or value.lower() in str(doc.get("title", "")).lower()
    ]
    return matches[0] if matches else None


def doc_path(entry: Dict[str, Any]) -> Path:
    return _PACKAGE / str(entry.get("path", ""))


def read_doc(entry: Dict[str, Any], max_chars: Optional[int] = None) -> str:
    path = doc_path(entry)
    if not path.exists():
        return ""
    text = path.read_text(encoding="utf-8", errors="replace")
    return text[:max_chars] if max_chars is not None else text
