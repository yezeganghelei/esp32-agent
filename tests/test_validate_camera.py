from esp32_agent.facts import load_chip
from esp32_agent.models import DeviceSpec, ProjectSpec
from esp32_agent.validate import validate_pinmap

CHIP = load_chip("esp32s3")
BOARD = "esp32s3-camera-coreboard-v1.0"


def _spec(pins=None, board=BOARD, psram=False, **params):
    return ProjectSpec(
        target="esp32s3",
        board=board,
        psram=psram,
        devices=[DeviceSpec(kind="camera", pins=pins or {}, params=params)],
    )


def test_camera_board_default_is_valid():
    report = validate_pinmap(_spec(), CHIP)
    assert report.valid
    codes = {issue.code for issue in report.warnings}
    assert "CAMERA_PINS_MISSING" not in codes
    assert report.summary["board"] == "ESP32-S3-Camera N16R8"


def test_camera_pin_mismatch_warns():
    report = validate_pinmap(_spec({"xclk": 48}), CHIP)
    assert any(issue.code == "CAMERA_BOARD_MISMATCH" for issue in report.warnings)


def test_camera_sd_conflict_is_error():
    report = validate_pinmap(_spec({"d0": 38}), CHIP)
    assert not report.valid
    assert any(issue.code == "CAMERA_SD_CONFLICT" for issue in report.errors)


def test_camera_needs_psram_on_board_without_psram():
    pins = {
        "xclk": 15,
        "siod": 4,
        "sioc": 5,
        "vsync": 6,
        "href": 7,
        "pclk": 13,
        "d0": 11,
        "d1": 9,
        "d2": 8,
        "d3": 10,
        "d4": 12,
        "d5": 18,
        "d6": 17,
        "d7": 16,
    }
    report = validate_pinmap(
        _spec(pins, board="esp32s3-devkitc-1", frame_size="UXGA"), CHIP
    )
    assert any(issue.code == "CAMERA_NEEDS_PSRAM" for issue in report.warnings)
