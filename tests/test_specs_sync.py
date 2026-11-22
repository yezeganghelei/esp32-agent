from pathlib import Path

import esp32_agent
from esp32_agent.cli import main
from esp32_agent.codegen import generate_project_result
from esp32_agent.facts import load_chip
from esp32_agent.models import ProjectSpec
from esp32_agent.skills.specs import has_spec, spec_reference_path, variant_of
from esp32_agent.skills.sync import compare_references

PKG = Path(esp32_agent.__file__).parent


def test_variant_of():
    assert variant_of("esp32s3") == "esp32-s3"
    assert variant_of("ESP32-S3") == "esp32-s3"
    assert variant_of("esp32") == "esp32"


def test_spec_reference_path():
    assert has_spec("esp32s3")
    assert spec_reference_path("esp32s3").endswith("esp32-s3/specs.md")


def test_chip_text_lists_spec(capsys):
    assert main(["chip", "esp32s3"]) == 0
    out = capsys.readouterr().out
    assert "ref:esp32-s3/specs" in out


def test_codegen_adds_spec_reference_and_readme():
    spec = ProjectSpec(target="esp32s3", framework="espidf", name="demo")
    result = generate_project_result(spec, load_chip("esp32s3"))
    assert any("esp32-s3/specs.md" in ref for ref in result.references)
    assert "README.md" in result.files
    assert "esp32-s3/specs.md" in result.files["README.md"]


def test_compare_references_same_and_diff(tmp_path):
    facts_local = PKG / "facts" / "chips" / "esp32s3.json"
    facts_up = (
        tmp_path
        / "esp32-claude-workbench"
        / "src"
        / "esp32_workbench"
        / "data"
        / "chips"
        / "esp32s3.json"
    )
    facts_up.parent.mkdir(parents=True)
    facts_up.write_bytes(facts_local.read_bytes())

    spec_local = (
        PKG
        / "skills"
        / "corpus"
        / "esp32-ai-agent-skill"
        / "references"
        / "esp32-s3"
        / "specs.md"
    )
    spec_up = (
        tmp_path
        / "ESP32-AI-Agent-Skill"
        / "references"
        / "esp32-s3"
        / "specs.md"
    )
    spec_up.parent.mkdir(parents=True)
    spec_up.write_bytes(spec_local.read_bytes())

    status = {
        (item["kind"], item["target"]): item["status"]
        for item in compare_references(tmp_path)
    }
    assert status[("facts", "esp32s3")] == "same"
    assert status[("specs", "esp32s3")] == "same"
    # Targets without an upstream fixture are reported, not failed.
    assert status[("facts", "esp32c3")] == "missing-upstream"

    facts_up.write_bytes(b"{}")
    status = {
        (item["kind"], item["target"]): item["status"]
        for item in compare_references(tmp_path)
    }
    assert status[("facts", "esp32s3")] == "diff"
