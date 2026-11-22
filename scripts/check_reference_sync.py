#!/usr/bin/env python3
"""Check vendored chip facts/specs against upstream repositories (read-only).

Run from the project root:

    python scripts/check_reference_sync.py
    python scripts/check_reference_sync.py --strict
    python scripts/check_reference_sync.py --upstream-root .. --json

Exit codes:
    0  all compared copies match (or upstream is absent and not ``--strict``)
    1  a mismatch was found (or an upstream copy is missing with ``--strict``)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from esp32_agent.skills.sync import (  # noqa: E402
    compare_references,
    format_report,
    summarize,
)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--upstream-root",
        default=None,
        help="Directory containing the upstream repos (default: workspace parent)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail when an upstream copy is missing",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    results = compare_references(args.upstream_root)
    counts = summarize(results)

    if args.json:
        print(json.dumps({"summary": counts, "results": results}, ensure_ascii=False, indent=2))
    else:
        print(format_report(results))

    failed = counts["diff"] > 0 or counts["missing-local"] > 0
    if args.strict and counts["missing-upstream"] > 0:
        failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
