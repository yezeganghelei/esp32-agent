"""Read-only consistency checks for vendored chip facts and specs.

The structured chip facts (``facts/chips/*.json``) and the per-chip specs
(``skills/corpus/.../references/esp32-*/specs.md``) are copies of upstream
repositories. These helpers compare the vendored copies against the upstream
source tree so drift is caught early. Nothing is written or modified.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..facts.loader import list_targets
from .specs import has_spec, spec_file, variant_of

FACTS_UPSTREAM = (
    Path("esp32-claude-workbench")
    / "src"
    / "esp32_workbench"
    / "data"
    / "chips"
)
SPECS_UPSTREAM = Path("ESP32-AI-Agent-Skill") / "references"

STATUSES = ("same", "diff", "missing-local", "missing-upstream")


def _repo_root() -> Path:
    # .../src/esp32_agent/skills/sync.py -> repo root
    return Path(__file__).resolve().parents[3]


def _facts_dir() -> Path:
    return _repo_root() / "src" / "esp32_agent" / "facts" / "chips"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _compare(
    kind: str,
    target: str,
    local: Optional[Path],
    upstream: Path,
) -> Dict[str, Any]:
    record: Dict[str, Any] = {
        "kind": kind,
        "target": target,
        "local": str(local) if local is not None else None,
        "upstream": str(upstream),
    }
    if local is None or not Path(local).is_file():
        record["status"] = "missing-local"
        return record
    if not upstream.is_file():
        record["status"] = "missing-upstream"
        return record
    record["status"] = (
        "same" if _sha256(Path(local)) == _sha256(upstream) else "diff"
    )
    return record


def compare_references(upstream_root: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Compare every vendored facts/specs copy against upstream.

    ``upstream_root`` defaults to the parent of this repository (the workspace
    that also contains ``esp32-claude-workbench`` and ``ESP32-AI-Agent-Skill``).
    """
    root = Path(upstream_root) if upstream_root else _repo_root().parent
    facts_upstream = root / FACTS_UPSTREAM
    specs_upstream = root / SPECS_UPSTREAM

    results: List[Dict[str, Any]] = []
    for target in list_targets():
        results.append(
            _compare(
                "facts",
                target,
                _facts_dir() / f"{target}.json",
                facts_upstream / f"{target}.json",
            )
        )
        local_spec = spec_file(target) if has_spec(target) else None
        results.append(
            _compare(
                "specs",
                target,
                local_spec,
                specs_upstream / variant_of(target) / "specs.md",
            )
        )
    return results


def summarize(results: List[Dict[str, Any]]) -> Dict[str, int]:
    counts = {status: 0 for status in STATUSES}
    for item in results:
        status = str(item.get("status"))
        counts[status] = counts.get(status, 0) + 1
    return counts


def format_report(results: List[Dict[str, Any]]) -> str:
    lines = ["reference sync check (read-only):", ""]
    for item in results:
        lines.append(
            f"  [{item['status']:>16}] {item['kind']:<5} "
            f"{item['target']:<8} -> {item['upstream']}"
        )
    counts = summarize(results)
    lines.append("")
    lines.append(
        "same={same} diff={diff} missing-local={missing-local} "
        "missing-upstream={missing-upstream}".format(**counts)
    )
    return "\n".join(lines)
