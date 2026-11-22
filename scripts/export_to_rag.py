#!/usr/bin/env python3
"""Copy local knowledge/skill corpora into esp-rag and trigger an incremental docs build.

This does not touch the esp-rag code DB. The copied files live under
``<esp-rag>/source/esp32-agent/`` (esp-rag's source directory is not tracked).
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORPORA = [
    (ROOT / "src" / "esp32_agent" / "knowledge" / "corpus", "knowledge"),
    (ROOT / "src" / "esp32_agent" / "skills" / "corpus", "skills"),
]


def count_files(path: Path) -> int:
    return sum(1 for item in path.rglob("*") if item.is_file())


def main() -> int:
    parser = argparse.ArgumentParser(description="Export esp32-agent corpora into esp-rag.")
    parser.add_argument(
        "--esp-rag",
        default=os.environ.get("ESP_RAG_DIR", r"D:\09.WorkSpace\esp-rag"),
        help="Path to the esp-rag repository",
    )
    parser.add_argument("--dry-run", action="store_true", help="Only print what would be copied")
    parser.add_argument("--no-build", action="store_true", help="Copy files but do not rebuild the index")
    args = parser.parse_args()

    esp_rag = Path(args.esp_rag)
    if not (esp_rag / "scripts" / "build" / "run.py").exists():
        print(f"ERROR: esp-rag not found at {esp_rag}", file=sys.stderr)
        return 2

    destination = esp_rag / "source" / "esp32-agent"
    total = 0
    for source, name in CORPORA:
        if not source.exists():
            print(f"skip missing corpus: {source}")
            continue
        target = destination / name
        files = count_files(source)
        total += files
        print(f"{source} -> {target} ({files} files)")
        if not args.dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(source, target, dirs_exist_ok=True)

    print(f"total files: {total}")
    if args.dry_run:
        print("dry-run: no files copied, no build started")
        return 0
    if args.no_build:
        print("files copied; --no-build set, index not rebuilt")
        return 0

    env = dict(os.environ)
    env.pop("RAG_DOCS_DIR", None)  # let esp-rag use its own source/ directory
    command = [sys.executable, "-m", "scripts.build.run"]
    print(f"running: {' '.join(command)} (cwd={esp_rag})")
    completed = subprocess.run(command, cwd=esp_rag, env=env)
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
