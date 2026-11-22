#!/usr/bin/env python3
"""Build src/esp32_agent/skills/data/registry.json from the vendored corpus.

Run from the project root:

    python scripts/build_skill_registry.py

The registry is metadata only. Runtime code never parses free-form markdown.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "src" / "esp32_agent" / "skills" / "corpus"
OUT = ROOT / "src" / "esp32_agent" / "skills" / "data" / "registry.json"

CHECK_TERMS = (
    "pin",
    "gpio",
    "strapping",
    "pinmux",
    "partition",
    "flash-layout",
    "flash-mode",
    "flash-size",
    "i2c-address",
    "sdkconfig",
    "stack",
    "heap",
    "psram",
    "adc-calibration",
    "oversampling",
    "power-budget",
    "brownout",
    "thermal",
    "battery",
    "fuel-gauge",
)
PLAYBOOK_TERMS = (
    "build-fix",
    "build-environment",
    "flash",
    "usb",
    "uart",
    "serial",
    "crash",
    "panic",
    "watchdog",
    "log",
    "debug",
    "boot",
    "triage",
    "recover",
    "diagnos",
)
WORKFLOW_TERMS = (
    "test-plan",
    "test",
    "validation",
    "factory",
    "manufacturing",
    "release",
    "pr-",
    "bringup",
    "provision",
    "mission",
    "contract",
    "plan",
)

STAGES = {
    "check": ["generate", "validate", "flash"],
    "playbook": ["build", "flash", "boot", "monitor", "debug"],
    "workflow": ["plan", "release", "test"],
    "advisory": ["plan", "design"],
    "reference": ["plan", "design", "debug"],
}

STOP = {"esp32", "the", "and", "for", "with", "from", "into", "your", "this"}


def parse_frontmatter(text: str) -> Tuple[Dict[str, str], str]:
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    block = text[3:end].strip().splitlines()
    data: Dict[str, str] = {}
    for line in block:
        if ":" not in line or line.startswith((" ", "\t")):
            continue
        key, value = line.split(":", 1)
        data[key.strip()] = value.strip().strip('"').strip("'")
    return data, text[end + 4 :]


def first_heading(text: str) -> str:
    match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    return match.group(1).strip() if match else ""


def classify(identifier: str, description: str, source: str) -> str:
    # Classify on the identifier first: descriptions mention many unrelated
    # words (e.g. "app partition" inside a build-fix playbook).
    text = identifier.lower()
    if source == "esp32-ai-agent-skill":
        return "reference"
    if any(term in text for term in CHECK_TERMS):
        return "check"
    if any(term in text for term in PLAYBOOK_TERMS):
        return "playbook"
    if any(term in text for term in WORKFLOW_TERMS):
        return "workflow"
    return "advisory"


def triggers(identifier: str, description: str) -> List[str]:
    tokens = [token for token in identifier.lower().split("-") if len(token) > 2 and token not in STOP]
    words = [
        word
        for word in re.findall(r"[a-z][a-z0-9_-]{3,}", description.lower())
        if word not in STOP
    ]
    seen = []
    for token in tokens + words[:8]:
        if token not in seen:
            seen.append(token)
    return seen[:12]


def relative(path: Path) -> str:
    return path.relative_to(ROOT / "src" / "esp32_agent").as_posix()


def build() -> Dict:
    entries: List[Dict] = []
    seen_ids: Dict[str, int] = {}

    for skill_md in sorted(CORPUS.rglob("SKILL.md")):
        text = skill_md.read_text(encoding="utf-8", errors="replace")
        front, body = parse_frontmatter(text)
        source = skill_md.relative_to(CORPUS).parts[0]
        identifier = front.get("name") or skill_md.parent.name
        description = front.get("description") or first_heading(body) or identifier
        key = identifier
        if key in seen_ids:
            seen_ids[key] += 1
            key = f"{identifier}#{seen_ids[key]}"
        else:
            seen_ids[key] = 1
        skill_type = classify(identifier, description, source)
        entries.append(
            {
                "id": key,
                "source": source,
                "type": skill_type,
                "description": description,
                "path": relative(skill_md),
                "stages": STAGES[skill_type],
                "triggers": triggers(identifier, description),
            }
        )

    # Top-level reference documents (e.g. ESP32-AI-Agent-Skill/references).
    ai_refs = CORPUS / "esp32-ai-agent-skill" / "references"
    if ai_refs.exists():
        for doc in sorted(ai_refs.rglob("*.md")):
            rel = doc.relative_to(ai_refs).with_suffix("").as_posix()
            text = doc.read_text(encoding="utf-8", errors="replace")
            heading = first_heading(text) or rel
            entries.append(
                {
                    "id": f"ref:{rel}",
                    "source": "esp32-ai-agent-skill",
                    "type": "reference",
                    "description": heading,
                    "path": relative(doc),
                    "stages": STAGES["reference"],
                    "triggers": [part for part in rel.lower().split("/") if part],
                }
            )

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "corpus": relative(CORPUS),
        "count": len(entries),
        "skills": entries,
    }


def main() -> None:
    if not CORPUS.exists():
        raise SystemExit(f"corpus not found: {CORPUS}")
    data = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    by_type: Dict[str, int] = {}
    for entry in data["skills"]:
        by_type[entry["type"]] = by_type.get(entry["type"], 0) + 1
    print(f"wrote {OUT}")
    print(f"entries: {data['count']}")
    for key in sorted(by_type):
        print(f"  {key}: {by_type[key]}")


if __name__ == "__main__":
    main()
