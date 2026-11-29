from pathlib import Path

import esp32_agent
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


def test_camera_sccb_skill_is_indexed():
    entry = get_skill("esp32-camera-sccb-probe-failure")
    assert entry is not None
    assert entry["source"] == "esp32-agent-skills"
    assert skill_path(entry).exists()


def test_esphome_skills_indexed():
    for identifier in (
        "esp32-esphome-yaml-validation",
        "esp32-esphome-build-flash",
        "esp32-esphome-camera-web-server",
        "esp32-esphome-pin-conflicts",
    ):
        entry = get_skill(identifier)
        assert entry is not None, identifier
        assert entry["source"] == "esp32-agent-skills"
        assert skill_path(entry).exists()


def test_hc_sr501_skill_indexed():
    entry = get_skill("esp32-hc-sr501-pir-triage")
    assert entry is not None
    assert entry["source"] == "esp32-agent-skills"
    assert skill_path(entry).exists()


def test_registry_covers_every_corpus_skill():
    package = Path(esp32_agent.__file__).parent
    corpus = package / "skills" / "corpus"
    registered = {entry["path"] for entry in load_registry()["skills"]}
    missing = [
        skill_md.relative_to(package).as_posix()
        for skill_md in corpus.rglob("SKILL.md")
        if skill_md.relative_to(package).as_posix() not in registered
    ]
    assert not missing
