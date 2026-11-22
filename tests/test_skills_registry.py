from esp32_agent.skills import get_skill, load_registry, search_skills, skill_path


def test_registry_is_large():
    registry = load_registry()
    assert registry["count"] > 600
    assert len(registry["skills"]) == registry["count"]


def test_search_finds_usb_skill():
    results = search_skills("usb serial jtag", limit=10)
    assert results
    assert any("usb" in item["id"] for item in results)


def test_get_known_skill_and_path():
    entry = get_skill("esp32-build-fix")
    assert entry is not None
    assert entry["source"] == "esp32-claude-workbench"
    assert skill_path(entry).exists()


def test_own_triage_skill_is_indexed():
    entry = get_skill("esp32-no-serial-port-enumeration-triage")
    assert entry is not None
    assert entry["source"] == "esp32-agent"
    assert skill_path(entry).exists()
