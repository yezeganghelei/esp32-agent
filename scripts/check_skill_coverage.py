#!/usr/bin/env python3
"""Check that every corpus skill is registered and hints point at real skills.

Also reports upstream skills (from sibling repos) that are not vendored into the
esp32-agent corpus. Read-only.

    python scripts/check_skill_coverage.py
    python scripts/check_skill_coverage.py --upstream-root .. --strict
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from esp32_agent.hints import all_hints  # noqa: E402
from esp32_agent.skills import load_registry  # noqa: E402

PKG = ROOT / "src" / "esp32_agent"
CORPUS = PKG / "skills" / "corpus"

UPSTREAM = (
    ("esp32-agent-skills", "esp32-agent-skills", "skills"),
    ("esp32-claude-workbench", "esp32-claude-workbench", "skills"),
    ("esp32-ai-agent-skill", "ESP32-AI-Agent-Skill", "skills"),
)


def _skill_ids(base: Path):
    return {path.parent.name for path in base.rglob("SKILL.md")} if base.exists() else set()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--upstream-root",
        default=str(ROOT.parent),
        help="directory containing the sibling skill repos",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="fail when an upstream skill is not vendored",
    )
    args = parser.parse_args(argv)

    registry = load_registry()
    entries = registry["skills"]
    registered_paths = {entry["path"] for entry in entries}
    registered_ids = {entry["id"] for entry in entries}

    missing = [
        skill_md.relative_to(PKG).as_posix()
        for skill_md in CORPUS.rglob("SKILL.md")
        if skill_md.relative_to(PKG).as_posix() not in registered_paths
    ]
    broken_hints = [
        (hint.code, hint.skill)
        for hint in all_hints()
        if hint.skill and hint.skill not in registered_ids
    ]
    missing_refs = [
        hint.reference
        for hint in all_hints()
        if hint.reference and not (PKG / hint.reference).exists()
    ]

    print(f"registry entries: {registry['count']}")
    print(f"corpus SKILL.md not registered: {len(missing)}")
    for item in missing:
        print("  ", item)
    print(f"hints with unknown skill: {len(broken_hints)}")
    for code, skill in broken_hints:
        print(f"   {code} -> {skill}")
    print(f"hints with missing reference file: {len(missing_refs)}")
    for ref in missing_refs:
        print("  ", ref)

    upstream_missing = 0
    root = Path(args.upstream_root)
    print("upstream skills not vendored:")
    for source, repo, sub in UPSTREAM:
        base = root / repo / sub
        if not base.exists():
            print(f"   {source}: (upstream missing)")
            continue
        upstream = _skill_ids(base)
        local = {entry["id"] for entry in entries if entry.get("source") == source}
        absent = sorted(upstream - local)
        upstream_missing += len(absent)
        print(
            f"   {source}: upstream={len(upstream)} vendored={len(local)} "
            f"missing={len(absent)}"
        )
        for item in absent[:10]:
            print("      -", item)

    failed = bool(missing or broken_hints or missing_refs)
    if args.strict and upstream_missing:
        failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
