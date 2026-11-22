"""Small HTTP adapter for the esp-rag retrieval service.

esp-rag exposes ``POST /api/search?kind=docs|code|auto`` returning raw chunks.
We deliberately keep this dependency-free (stdlib ``urllib``) and do not vendor
the index or models.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional
from urllib import error, request

DEFAULT_BASE_URL = "http://localhost:8000"


class RagUnavailable(RuntimeError):
    """Raised when the esp-rag service cannot be reached."""


def _base_url(base_url: Optional[str]) -> str:
    return (base_url or os.environ.get("ESP32_RAG_URL") or DEFAULT_BASE_URL).rstrip("/")


def search(
    query: str,
    kind: str = "auto",
    top_n: int = 10,
    base_url: Optional[str] = None,
    timeout: float = 20.0,
) -> List[Dict[str, Any]]:
    """Return raw chunks from esp-rag.

    ``kind`` is one of ``auto``, ``docs`` or ``code``.
    """
    if kind not in ("auto", "docs", "code"):
        raise ValueError("kind must be auto, docs or code")
    if not query or not str(query).strip():
        raise ValueError("query must not be empty")

    base = _base_url(base_url)
    url = f"{base}/api/search?kind={kind}"
    payload = {"query": str(query), "top_n": int(top_n), "rewrite": False}
    data = json.dumps(payload).encode("utf-8")
    req = request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=timeout) as response:
            body = response.read().decode("utf-8")
    except error.HTTPError as exc:
        raise RagUnavailable(f"esp-rag returned HTTP {exc.code} for {url}") from exc
    except (error.URLError, OSError) as exc:
        raise RagUnavailable(
            f"esp-rag unavailable at {url}. Start it or set ESP32_RAG_URL. ({exc})"
        ) from exc

    try:
        parsed = json.loads(body)
    except json.JSONDecodeError as exc:
        raise RagUnavailable(f"esp-rag returned non-JSON response from {url}") from exc

    results = parsed.get("results", [])
    if not isinstance(results, list):
        raise RagUnavailable(f"unexpected esp-rag response shape from {url}")
    return results


def search_docs(
    query: str, top_n: int = 10, base_url: Optional[str] = None
) -> List[Dict[str, Any]]:
    return search(query, kind="docs", top_n=top_n, base_url=base_url)


def search_code(
    query: str, top_n: int = 10, base_url: Optional[str] = None
) -> List[Dict[str, Any]]:
    return search(query, kind="code", top_n=top_n, base_url=base_url)
