from esp32_agent.codegen import generate_project_result
from esp32_agent.facts import load_chip
from esp32_agent.models import ProjectSpec

CHIP = load_chip("esp32s3")
BOARD = "yd-esp32s3-coreboard-v1.4"


def test_board_flash_settings_in_sdkconfig():
    spec = ProjectSpec(target="esp32s3", framework="espidf", name="demo", board=BOARD)
    text = generate_project_result(spec, CHIP).files["sdkconfig.defaults"]
    assert 'CONFIG_IDF_TARGET="esp32s3"' in text
    assert "CONFIG_ESPTOOLPY_FLASHSIZE_16MB=y" in text
    assert "CONFIG_ESPTOOLPY_FLASHMODE_DIO=y" in text
    assert "CONFIG_ESPTOOLPY_FLASHFREQ_80M=y" in text
    assert "CONFIG_SPIRAM=y" in text
    assert "CONFIG_SPIRAM_MODE_OCT=y" in text
    assert "CONFIG_SPIRAM_SPEED_80M=y" in text
    assert "YD-ESP32-S3-COREBOARD V1.4" in text


def test_spec_sdkconfig_overrides_board_choice():
    spec = ProjectSpec(
        target="esp32s3",
        framework="espidf",
        name="demo",
        board=BOARD,
        sdkconfig=["CONFIG_ESPTOOLPY_FLASHSIZE_8MB=y"],
    )
    text = generate_project_result(spec, CHIP).files["sdkconfig.defaults"]
    assert "CONFIG_ESPTOOLPY_FLASHSIZE_8MB=y" in text
    assert "CONFIG_ESPTOOLPY_FLASHSIZE_16MB=y" not in text


def test_no_board_has_no_derived_flash_size():
    spec = ProjectSpec(target="esp32s3", framework="espidf", name="demo")
    text = generate_project_result(spec, CHIP).files["sdkconfig.defaults"]
    assert "CONFIG_ESPTOOLPY_FLASHSIZE" not in text
