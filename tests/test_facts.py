import pytest

from esp32_agent.facts import list_targets, load_chip
from esp32_agent.models import normalize_target


def test_nine_targets():
    targets = list_targets()
    assert len(targets) == 9
    assert "esp32s3" in targets
    assert "esp32p4" in targets


def test_normalize_target():
    assert normalize_target("ESP32-S3") == "esp32s3"
    assert normalize_target("esp32_c6") == "esp32c6"


def test_load_s3():
    chip = load_chip("ESP32-S3")
    assert chip.target == "esp32s3"
    assert 27 in chip.flash_spi
    assert 45 in chip.strapping_set
    assert chip.uart0_tx == 43
    assert chip.input_only == []


def test_unknown_target():
    with pytest.raises(ValueError):
        load_chip("esp32x9")
