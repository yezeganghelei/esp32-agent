import pytest

from esp32_agent.codegen import (
    UnsupportedCapabilityError,
    generate_project,
    generate_project_result,
    supported_capabilities,
)
from esp32_agent.facts import load_chip
from esp32_agent.models import PinAssignment, ProjectSpec


def test_unknown_protocol_is_rejected():
    spec = ProjectSpec(
        target="esp32s3",
        framework="arduino",
        pins=[PinAssignment(48, "UNKNOWN", "ws9999", "X", "output")],
    )
    with pytest.raises(UnsupportedCapabilityError) as exc:
        generate_project(spec, load_chip("esp32s3"))
    assert "ws9999" in str(exc.value)


def test_allow_unsupported_generates_scaffold_without_gpio_fallback():
    spec = ProjectSpec(
        target="esp32s3",
        framework="arduino",
        pins=[PinAssignment(48, "UNKNOWN", "ws9999", "X", "output")],
    )
    result = generate_project_result(spec, load_chip("esp32s3"), allow_unsupported=True)
    main = result.files["src/main.cpp"]
    assert "TODO: unsupported" in main
    assert "ws9999" in main
    assert "digitalWrite(PIN_UNKNOWN, LOW)" not in main
    assert result.warnings


def test_ws2812_arduino_generator():
    spec = ProjectSpec(
        target="esp32s3",
        framework="arduino",
        pins=[PinAssignment(48, "WS2812_DATA", "ws2812", "WS2812", "output")],
    )
    result = generate_project_result(spec, load_chip("esp32s3"))
    main = result.files["src/main.cpp"]
    assert "neopixelWrite(PIN_WS2812_DATA, 255, 165, 0)" in main
    assert "digitalWrite(PIN_WS2812_DATA, LOW)" not in main
    assert result.references


def test_ws2812_espidf_generator():
    spec = ProjectSpec(
        target="esp32s3",
        framework="espidf",
        pins=[PinAssignment(48, "WS2812_DATA", "ws2812", "WS2812", "output")],
    )
    result = generate_project_result(spec, load_chip("esp32s3"))
    main = result.files["main/main.c"]
    assert "led_strip" in main
    assert "ws2812_init();" in main
    assert "espressif/led_strip" in result.files["main/idf_component.yml"]


def test_supported_capabilities_include_ws2812():
    capabilities = supported_capabilities()
    assert "ws2812" in capabilities
    assert "i2c" in capabilities
