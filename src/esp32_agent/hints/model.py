"""Hint data model."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Hint:
    code: str
    title: str
    message: str
    severity: str = "warning"
    stages: List[str] = field(default_factory=list)
    match_any: List[str] = field(default_factory=list)
    actions: List[str] = field(default_factory=list)
    commands: List[str] = field(default_factory=list)
    skill: Optional[str] = None
    reference: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Hint":
        return cls(
            code=str(data["code"]),
            title=str(data.get("title", data["code"])),
            message=str(data.get("message", "")),
            severity=str(data.get("severity", "warning")),
            stages=[str(item) for item in data.get("stages", [])],
            match_any=[str(item) for item in (data.get("match") or {}).get("any", [])],
            actions=[str(item) for item in data.get("actions", [])],
            commands=[str(item) for item in data.get("commands", [])],
            skill=(str(data["skill"]) if data.get("skill") else None),
            reference=(str(data["reference"]) if data.get("reference") else None),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "title": self.title,
            "message": self.message,
            "severity": self.severity,
            "stages": self.stages,
            "match": {"any": self.match_any},
            "actions": self.actions,
            "commands": self.commands,
            "skill": self.skill,
            "reference": self.reference,
        }
