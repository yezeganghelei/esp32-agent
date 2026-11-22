import json
from pathlib import Path

import pytest

from esp32_agent.knowledge import search_local_docs

FIXTURE = Path(__file__).parent / "fixtures" / "knowledge_questions.json"
DATA = json.loads(FIXTURE.read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    "case",
    DATA["questions"],
    ids=[case["query"] for case in DATA["questions"]],
)
def test_local_knowledge_query(case):
    results = search_local_docs(case["query"], limit=DATA["top_k"])
    ids = [item["id"] for item in results]
    assert case["expected"] in ids, f"query={case['query']!r} got={ids}"
