"""Structured troubleshooting hints derived from the skill corpus."""

from .catalog import all_hints, get_hint
from .engine import match_codes, match_text, render_hints
from .model import Hint

__all__ = [
    "Hint",
    "all_hints",
    "get_hint",
    "match_text",
    "match_codes",
    "render_hints",
]
