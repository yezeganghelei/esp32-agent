"""Knowledge layer: esp-rag HTTP adapter + local offline index."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from .local import (
    doc_path,
    get_doc,
    list_docs,
    load_local_registry,
    read_doc,
    search_docs as search_local_docs,
    search_local,
)
from .rag_client import RagUnavailable, search, search_code, search_docs

__all__ = [
    "RagUnavailable",
    "search",
    "search_docs",
    "search_code",
    "search_auto",
    "normalize_rag_results",
    "search_local",
    "search_local_docs",
    "list_docs",
    "get_doc",
    "doc_path",
    "read_doc",
    "load_local_registry",
]


def normalize_rag_results(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    results = []
    for item in items:
        results.append(
            {
                "kind": "rag",
                "id": item.get("id"),
                "title": item.get("doc_title") or item.get("source") or "",
                "source": item.get("source") or "",
                "type": item.get("doc_type") or "",
                "path": item.get("source") or "",
                "snippet": (item.get("text") or "")[:300],
                "score": item.get("score", 0),
            }
        )
    return results


def search_auto(
    query: str,
    top_n: int = 10,
    kind: str = "auto",
    base_url: Optional[str] = None,
    local_limit: int = 10,
) -> Tuple[List[Dict[str, Any]], str]:
    """Try esp-rag, fall back to the local index when unavailable/empty."""
    try:
        results = search(query, kind=kind, top_n=top_n, base_url=base_url)
        if results:
            return normalize_rag_results(results), "rag"
    except RagUnavailable:
        pass
    return search_local(query, limit=local_limit), "local"
