#!/usr/bin/env python3
"""Build src/esp32_agent/knowledge/data/registry.json from vendored knowledge docs."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "src" / "esp32_agent" / "knowledge" / "corpus"
OUT = ROOT / "src" / "esp32_agent" / "knowledge" / "data" / "registry.json"

STOP = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "this",
    "that",
    "are",
    "was",
    "use",
    "when",
    "into",
    "your",
}


def parse_frontmatter(text: str) -> Tuple[Dict[str, str], str]:
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    data: Dict[str, str] = {}
    for line in text[3:end].strip().splitlines():
        if ":" not in line or line.startswith((" ", "\t")):
            continue
        key, value = line.split(":", 1)
        data[key.strip()] = value.strip().strip('"').strip("'")
    return data, text[end + 4 :]


def first_heading(text: str) -> str:
    match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    return match.group(1).strip() if match else ""


def first_paragraph(text: str) -> str:
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "|", "```", ">", "-", "*")):
            continue
        line = re.sub(r"[`*_>#]", "", line).strip()
        if line:
            return line[:220]
    return ""


def classify(relative: str) -> str:
    value = relative.lower()
    if "field-failure-casebook" in value:
        return "casebook"
    if "evidence-policy" in value:
        return "evidence"
    if "/components/" in value:
        return "component"
    if "/protocols/" in value:
        return "protocol"
    if "/templates/" in value:
        return "template"
    if value.startswith("research/"):
        return "research"
    if value == "hardware.md":
        return "hardware"
    return "knowledge"


def triggers(relative: str, title: str, description: str) -> List[str]:
    tokens = []
    for token in re.split(r"[^a-z0-9]+", relative.lower()):
        if len(token) > 2 and token not in STOP:
            tokens.append(token)
    for token in re.split(r"[^a-z0-9]+", f"{title} {description}".lower()):
        if len(token) > 2 and token not in STOP and token not in tokens:
            tokens.append(token)
    return tokens[:18]


def build() -> Dict:
    docs: List[Dict] = []
    for path in sorted(CORPUS.rglob("*.md")):
        text = path.read_text(encoding="utf-8", errors="replace")
        front, body = parse_frontmatter(text)
        relative = path.relative_to(CORPUS).as_posix()
        title = front.get("title") or first_heading(body) or path.stem
        description = first_paragraph(body) or title
        source = relative.split("/", 1)[0]
        doc_type = classify(relative)
        doc_id = "doc:" + relative[:-3]
        docs.append(
            {
                "id": doc_id,
                "title": title,
                "description": description,
                "type": doc_type,
                "source": source,
                "path": "knowledge/corpus/" + relative,
                "triggers": triggers(relative, title, description),
            }
        )
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "corpus": "knowledge/corpus",
        "count": len(docs),
        "docs": docs,
    }


def main() -> None:
    if not CORPUS.exists():
        raise SystemExit(f"knowledge corpus not found: {CORPUS}")
    data = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    by_type: Dict[str, int] = {}
    for doc in data["docs"]:
        by_type[doc["type"]] = by_type.get(doc["type"], 0) + 1
    print(f"wrote {OUT}")
    print(f"docs: {data['count']}")
    for key in sorted(by_type):
        print(f"  {key}: {by_type[key]}")


if __name__ == "__main__":
    main()
