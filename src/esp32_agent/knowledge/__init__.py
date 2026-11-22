"""Knowledge layer adapter for esp-rag."""

from .rag_client import RagUnavailable, search, search_code, search_docs

__all__ = ["RagUnavailable", "search", "search_docs", "search_code"]
