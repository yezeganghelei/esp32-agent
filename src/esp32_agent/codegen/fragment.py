"""Code-generation fragments shared by device generators."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from ..models import Chip, DeviceSpec, ProjectSpec


def _unique(items: List[str]) -> List[str]:
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


@dataclass
class CodeFragment:
    includes: List[str] = field(default_factory=list)
    defines: List[str] = field(default_factory=list)
    globals: List[str] = field(default_factory=list)
    setup: List[str] = field(default_factory=list)
    loop: List[str] = field(default_factory=list)
    init_functions: List[str] = field(default_factory=list)
    platformio_libs: List[str] = field(default_factory=list)
    micropython_libs: List[str] = field(default_factory=list)
    micropython_files: Dict[str, str] = field(default_factory=dict)
    idf_components: List[str] = field(default_factory=list)
    idf_requires: List[str] = field(default_factory=list)
    sdkconfig: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    references: List[str] = field(default_factory=list)

    @classmethod
    def merge(cls, fragments: List["CodeFragment"]) -> "CodeFragment":
        out = cls()
        for fragment in fragments:
            out.includes.extend(fragment.includes)
            out.defines.extend(fragment.defines)
            out.globals.extend(fragment.globals)
            out.setup.extend(fragment.setup)
            out.loop.extend(fragment.loop)
            out.init_functions.extend(fragment.init_functions)
            out.platformio_libs.extend(fragment.platformio_libs)
            out.micropython_libs.extend(fragment.micropython_libs)
            out.micropython_files.update(fragment.micropython_files)
            out.idf_components.extend(fragment.idf_components)
            out.idf_requires.extend(fragment.idf_requires)
            out.sdkconfig.extend(fragment.sdkconfig)
            out.warnings.extend(fragment.warnings)
            out.references.extend(fragment.references)
        for name in (
            "includes",
            "defines",
            "globals",
            "setup",
            "loop",
            "init_functions",
            "platformio_libs",
            "micropython_libs",
            "idf_components",
            "idf_requires",
            "sdkconfig",
            "warnings",
            "references",
        ):
            setattr(out, name, _unique(getattr(out, name)))
        return out


@dataclass
class GenerationContext:
    spec: ProjectSpec
    chip: Chip
    device: DeviceSpec
    symbols: Dict[int, str]

    def symbol(self, role: str, gpio: int, prefix: str) -> Tuple[str, Optional[str]]:
        if gpio in self.symbols:
            return self.symbols[gpio], None
        name = f"PIN_{prefix}_{role}".upper().replace("-", "_").replace(" ", "_")
        return name, f"#define {name} {gpio}"


@dataclass
class GeneratedProject:
    files: Dict[str, str]
    warnings: List[str] = field(default_factory=list)
    references: List[str] = field(default_factory=list)
    dependencies: Dict[str, List[str]] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "files": sorted(self.files),
            "warnings": self.warnings,
            "references": self.references,
            "dependencies": self.dependencies,
        }
