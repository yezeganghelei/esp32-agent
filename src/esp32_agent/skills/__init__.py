"""Vendored skill corpus and searchable registry."""

from .registry import (
    get_skill,
    list_skills,
    load_registry,
    read_skill,
    search_skills,
    skill_path,
)
from .specs import (
    has_spec,
    spec_reference_path,
    spec_skill_id,
    variant_of,
)

__all__ = [
    "load_registry",
    "list_skills",
    "search_skills",
    "get_skill",
    "skill_path",
    "read_skill",
    "has_spec",
    "spec_reference_path",
    "spec_skill_id",
    "variant_of",
]
