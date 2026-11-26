"""ESPHome YAML fragments for device generators."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class EsphomeFragment:
    config: Dict[str, List[Any]] = field(default_factory=dict)
    on_boot: List[Any] = field(default_factory=list)
    secrets: Dict[str, str] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)
    references: List[str] = field(default_factory=list)

    @classmethod
    def merge(cls, fragments: List["EsphomeFragment"]) -> "EsphomeFragment":
        out = cls()
        for fragment in fragments:
            for key, items in fragment.config.items():
                out.config.setdefault(key, []).extend(items)
            out.on_boot.extend(fragment.on_boot)
            out.secrets.update(fragment.secrets)
            out.warnings.extend(fragment.warnings)
            out.references.extend(fragment.references)
        out.warnings = list(dict.fromkeys(out.warnings))
        out.references = list(dict.fromkeys(out.references))
        return out
