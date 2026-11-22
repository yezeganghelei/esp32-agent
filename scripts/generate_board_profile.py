#!/usr/bin/env python3
"""Generate board.json from the PDFs in a board folder.

Usage:
    python scripts/generate_board_profile.py src/esp32_agent/facts/boards/<id>
    python scripts/generate_board_profile.py <folder> --flash-mb 16 --psram-mb 8
    python scripts/generate_board_profile.py <folder> --ocr

Text extraction needs pypdf. Image-based pinouts additionally need OCR extras:
    pip install 'esp32-agent[pdf,ocr]'
Image-only PDFs are OCR'd automatically when their text layer is missing.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from esp32_agent.facts.boardgen import generate_board_profile  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", help="board folder containing the schematic PDF(s)")
    parser.add_argument("--pdf", help="specific PDF (default: *SCH*.pdf or any *.pdf)")
    parser.add_argument("--board-id", help="board id (default: folder name)")
    parser.add_argument("--name", help="human board name")
    parser.add_argument("--target", help="chip target (default: detected, else esp32s3)")
    parser.add_argument("--module", help="module part number, e.g. ESP32-S3-WROOM-1-N16R8")
    parser.add_argument("--flash-mb", type=int, help="flash size in MB")
    parser.add_argument("--psram-mb", type=int, help="PSRAM size in MB")
    parser.add_argument("--psram-mode", choices=["oct", "quad"])
    parser.add_argument(
        "--force", action="store_true", help="overwrite an existing board.json"
    )
    parser.add_argument("--json", action="store_true", help="print the generated profile")
    parser.add_argument(
        "--ocr",
        action="store_true",
        help="force OCR on all PDFs (image-based pinouts)",
    )
    args = parser.parse_args(argv)

    try:
        out, profile = generate_board_profile(
            Path(args.folder),
            pdf=(Path(args.pdf) if args.pdf else None),
            board_id=args.board_id,
            name=args.name,
            target=args.target,
            module=args.module,
            flash_mb=args.flash_mb,
            psram_mb=args.psram_mb,
            psram_mode=args.psram_mode,
            force=args.force,
            ocr=args.ocr,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(f"wrote {out}")
    if args.json:
        print(json.dumps(profile, ensure_ascii=False, indent=2))
    else:
        for note in profile.get("notes", []):
            print(f"note: {note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
