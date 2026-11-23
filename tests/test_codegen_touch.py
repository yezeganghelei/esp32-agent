import pytest

from esp32_agent.codegen import generate_project_result
from esp32_agent.facts import load_chip
from esp32_agent.models import DeviceSpec, ProjectSpec

CHIP = load_chip("esp32s3")


def _spec(**params):
    return ProjectSpec(
        target="esp32s3",
        framework="espidf",
        name="touch_demo",
        devices=[DeviceSpec(kind="touch", params=params)],
    )


def test_touch_codegen():
    result = generate_project_result(_spec(channels=[1, 2, 3]), CHIP)
    main = result.files["main/main.c"]
    assert "touch_pad_config((touch_pad_t)1);" in main
    assert "touch_pad_fsm_start();" in main
    assert "touch_pad_read_raw_data((touch_pad_t)3" in main
    assert any("esp32-touch-and-input" in ref for ref in result.references)


def test_touch_requires_channels():
    with pytest.raises(ValueError):
        generate_project_result(_spec(), CHIP)


def test_touch_arduino():
    spec = ProjectSpec(
        target="esp32s3",
        framework="arduino",
        devices=[DeviceSpec(kind="touch", params={"channels": [1, 2]})],
    )
    result = generate_project_result(spec, CHIP)
    main = result.files["src/main.cpp"]
    assert "touchRead(1)" in main
    assert "touchRead(2)" in main
    assert "touch CH1 raw=" in main
