from esp32_agent.codegen import generate_project_result
from esp32_agent.facts import load_chip
from esp32_agent.models import PinAssignment, ProjectSpec
from esp32_agent.validate import format_report, validate_pinmap

CHIP = load_chip("esp32s3")
BOARD = "yd-esp32s3-coreboard-v1.4"


def test_validate_summary_includes_board():
    spec = ProjectSpec(
        target="esp32s3",
        board=BOARD,
        pins=[PinAssignment(5, "STATUS_LED", "gpio", "LED", "output")],
    )
    report = validate_pinmap(spec, CHIP)
    assert report.summary["board"] == "YD-ESP32-S3-COREBOARD V1.4"
    assert report.summary["board_id"] == BOARD
    assert "YD-ESP32-S3-COREBOARD V1.4" in format_report(report, CHIP)


def test_generate_readme_includes_board():
    spec = ProjectSpec(target="esp32s3", framework="espidf", name="demo", board=BOARD)
    result = generate_project_result(spec, CHIP)
    assert "YD-ESP32-S3-COREBOARD V1.4" in result.files["README.md"]
