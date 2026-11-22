#!/usr/bin/env python3
"""Verify the local knowledge index and optional esp-rag connectivity."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from esp32_agent.knowledge import (  # noqa: E402
    RagUnavailable,
    load_local_registry,
    search as rag_search,
    search_auto,
    search_local_docs,
)

FIXTURE = ROOT / "tests" / "fixtures" / "knowledge_questions.json"


def check_registry() -> Dict[str, Any]:
    registry = load_local_registry()
    docs = registry.get("docs", [])
    failures: List[str] = []
    if registry.get("count") != len(docs):
        failures.append(f"count mismatch: registry={registry.get('count')} docs={len(docs)}")
    package = ROOT / "src" / "esp32_agent"
    for doc in docs:
        if not (package / str(doc.get("path", ""))).exists():
            failures.append(f"missing file: {doc.get('path')}")
    ids = [str(doc.get("id", "")) for doc in docs]
    duplicates = sorted({item for item in ids if ids.count(item) > 1})
    if duplicates:
        failures.append(f"duplicate ids: {duplicates}")
    empty = [
        str(doc.get("id"))
        for doc in docs
        if not str(doc.get("title") or "").strip() or not str(doc.get("description") or "").strip()
    ]
    if empty:
        failures.append(f"empty title/description: {empty}")
    return {"ok": not failures, "count": len(docs), "failures": failures}


def check_queries(top_k: int) -> Dict[str, Any]:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    limit = top_k or int(data.get("top_k", 3))
    failures: List[str] = []
    passed = 0
    for case in data.get("questions", []):
        results = search_local_docs(case["query"], limit=limit)
        ids = [str(item.get("id")) for item in results]
        if case["expected"] in ids:
            passed += 1
        else:
            failures.append(
                f"query={case['query']!r} expected={case['expected']} got={ids}"
            )
    total = len(data.get("questions", []))
    return {"ok": not failures, "passed": passed, "total": total, "failures": failures}


def check_fallback() -> Dict[str, Any]:
    results, used = search_auto(
        "field failure",
        base_url="http://127.0.0.1:9",
        local_limit=3,
    )
    failures = []
    if used != "local":
        failures.append(f"expected local fallback, used={used}")
    if not results:
        failures.append("fallback returned no results")
    return {"ok": not failures, "used": used, "results": len(results), "failures": failures}


def check_rag(base_url: str) -> Dict[str, Any]:
    try:
        results = rag_search("brownout", top_n=2, base_url=base_url)
    except RagUnavailable as exc:
        return {"ok": False, "failures": [str(exc)]}
    return {
        "ok": bool(results),
        "results": len(results),
        "failures": [] if results else ["RAG returned no results"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify esp32-agent knowledge.")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--rag", action="store_true", help="Also query a live esp-rag service")
    parser.add_argument("--rag-url", default="http://localhost:8000")
    parser.add_argument("--top", type=int, default=0, help="Override top_k for query checks")
    args = parser.parse_args()

    checks = {
        "registry": check_registry(),
        "queries": check_queries(args.top),
        "fallback": check_fallback(),
    }
    if args.rag:
        checks["rag"] = check_rag(args.rag_url)

    ok = all(check.get("ok") for check in checks.values())
    if args.json:
        print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False, indent=2))
        return 0 if ok else 1

    print("Knowledge verification")
    print(f"  registry: {'OK' if checks['registry']['ok'] else 'FAIL'} ({checks['registry']['count']} docs)")
    print(
        "  queries : "
        + ("OK" if checks["queries"]["ok"] else "FAIL")
        + f" ({checks['queries']['passed']}/{checks['queries']['total']})"
    )
    print(f"  fallback: {'OK' if checks['fallback']['ok'] else 'FAIL'} (used={checks['fallback']['used']})")
    if "rag" in checks:
        print(f"  rag     : {'OK' if checks['rag']['ok'] else 'FAIL'} ({checks['rag'].get('results', 0)} results)")

    for name, check in checks.items():
        for failure in check.get("failures", []):
            print(f"  [{name}] {failure}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
