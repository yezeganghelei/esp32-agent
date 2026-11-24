import json

from esp32_agent.cli import main
from esp32_agent.facts import load_board, load_chip
from esp32_agent.models import PinAssignment, ProjectSpec
from esp32_agent.validate import validate_pinmap

CHIP = load_chip("esp32s3")
BOARD = "yd-esp32s3-coreboard-v1.4"


def _codes(pins):
    spec = ProjectSpec(target="esp32s3", board=BOARD, pins=pins)
    report = validate_pinmap(spec, CHIP)
    return {issue.code for issue in report.warnings}


def test_board_profile_loads():
    board = load_board(BOARD)
    assert board is not None
    assert board["target"] == "esp32s3"
    assert board["onboard"]["rgb_led"]["gpio"] == 48


def test_pinout_headers_and_functions():
    board = load_board(BOARD)
    assert board["headers"]["J1"]["2"] == "3V3"
    assert board["headers"]["J1"]["21"] == "5V0"
    assert board["headers"]["J2"]["1"] == "GND"
    assert board["pin_functions"]["4"] == ["ADC1_3", "TOUCH4", "RTC"]
    assert "RGB_LED" in board["pin_functions"]["48"]
    assert "ESP32-S3-Pinout.jpg" in board["sources"]


def test_onboard_rgb_is_allowed_on_48():
    codes = _codes([PinAssignment(48, "WS2812_DATA", "ws2812", "WS2812", "output")])
    assert "BOARD_RESERVED" not in codes


def test_using_rgb_pin_for_other_function_warns():
    codes = _codes([PinAssignment(48, "SDA", "i2c", "BME280", "inout")])
    assert "BOARD_RESERVED" in codes


def test_uart_bridge_pins_allowed_for_uart():
    codes = _codes(
        [
            PinAssignment(43, "UART_TX", "uart", "CH343", "output"),
            PinAssignment(44, "UART_RX", "uart", "CH343", "input"),
        ]
    )
    assert "BOARD_RESERVED" not in codes


def test_uart_bridge_pin_for_other_function_warns():
    codes = _codes([PinAssignment(43, "SDA", "i2c", "BME280", "inout")])
    assert "BOARD_RESERVED" in codes


def test_boot_button_ok_but_other_use_warns():
    ok = _codes([PinAssignment(0, "BOOT_BUTTON", "gpio", "BUTTON", "input")])
    assert "BOARD_RESERVED" not in ok

    bad = _codes([PinAssignment(0, "STATUS_LED", "gpio", "LED", "output")])
    assert "BOARD_RESERVED" in bad


def test_generate_reports_board_conflict(tmp_path, capsys):
    spec = {
        "target": "esp32s3",
        "framework": "espidf",
        "board": BOARD,
        "pins": [
            {
                "gpio": 48,
                "function": "SDA",
                "protocol_bus": "i2c",
                "device": "BME280",
                "direction": "inout",
                "pull": "external_up",
            }
        ],
    }
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(spec), encoding="utf-8")

    assert main(["generate", str(path), "-o", str(tmp_path / "out"), "--force"]) == 0
    assert "BOARD_RESERVED" in capsys.readouterr().err


def test_ws2812_on_onboard_pin_has_no_rgb_pin_warning():
    codes = _codes([PinAssignment(48, "WS2812_DATA", "ws2812", "WS2812", "output")])
    assert "BOARD_RGB_PIN" not in codes


def test_ws2812_on_wrong_pin_warns_rgb_pin():
    codes = _codes([PinAssignment(45, "WS2812_DATA", "ws2812", "WS2812", "output")])
    assert "BOARD_RGB_PIN" in codes
