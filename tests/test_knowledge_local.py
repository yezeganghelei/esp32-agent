import esp32_agent.knowledge as knowledge
from esp32_agent.knowledge import (
    get_doc,
    load_local_registry,
    read_doc,
    search_auto,
    search_local,
)


def test_local_registry_has_docs():
    registry = load_local_registry()
    assert registry["count"] >= 15
    assert len(registry["docs"]) == registry["count"]


def test_local_search_casebook():
    results = search_local("field failure", limit=5)
    assert any("field-failure-casebook" in str(item.get("id", "")) for item in results)


def test_local_search_rs485():
    results = search_local("RS485 direction", limit=5)
    assert results


def test_get_and_read_doc():
    doc = get_doc("field-failure-casebook")
    assert doc is not None
    text = read_doc(doc)
    assert text
    assert "Field Failure" in text


def test_auto_falls_back_to_local(monkeypatch):
    def unavailable(*args, **kwargs):
        raise knowledge.RagUnavailable("rag down")

    monkeypatch.setattr(knowledge, "search", unavailable)
    results, used = search_auto("field failure")
    assert used == "local"
    assert results
