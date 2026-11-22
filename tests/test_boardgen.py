import pytest

from esp32_agent.facts.boardgen import (
    build_profile,
    detect_headers,
    detect_module_flash,
    detect_name,
    detect_rgb_gpio,
    detect_target,
    write_profile,
)

SAMPLE = """
YD-ESP32-S3-COREBOARD  V1.4
U4 ESP32-S3-WROOM-1
RGB_CTRLGPIO48
PIJ2016 PIRGB02 PIU4025 NLGPIO48
PIJ2015 PIU4026 NLGPIO45
PIJ202 PIU4037 NLU0TXD
PIBOOT02 PIJ2014 PIU4027 NLGPIO0
"""


def test_detect_basics():
    assert detect_target(SAMPLE) == "esp32s3"
    assert detect_name(SAMPLE, "x") == "YD-ESP32-S3-COREBOARD V1.4"
    assert detect_rgb_gpio(SAMPLE) == 48
    module, flash, psram = detect_module_flash(SAMPLE)
    assert module == "ESP32-S3-WROOM-1"
    assert flash is None and psram is None


def test_detect_headers():
    headers = detect_headers(SAMPLE)
    assert headers["J2"]["16"] == 48
    assert headers["J2"]["15"] == 45
    assert headers["J2"]["14"] == 0


MULTILINE = """
PIJ2015
PIU4026
NLGPIO45 PIJ1014
PIU4016
NLGPIO46 PIJ2017
PIU4024
NLGPIO47 PIJ2016
PIRGB02
PIU4025
NLGPIO48
PIJ202
PIU4037
NLU0TXD
PIBOOT02
PIJ2014
PIU4027
NLGPIO0
"""


def test_detect_headers_multiline():
    headers = detect_headers(MULTILINE)
    assert headers["J2"]["15"] == 45
    assert headers["J1"]["14"] == 46
    assert headers["J2"]["17"] == 47
    assert headers["J2"]["16"] == 48
    assert headers["J2"]["14"] == 0


GND_POLLUTION = """
PIC102 PIJ1022 PIJ201 PIJ2021 PIJ2022 PIBOOT02 PIC802 PIJ2014 PIQ203 PIU4027 NLGPIO0
"""


def test_detect_headers_ignores_gnd_pads():
    headers = detect_headers(GND_POLLUTION)
    assert headers["J2"]["14"] == 0
    assert "22" not in headers.get("J1", {})
    assert "1" not in headers.get("J2", {})
    assert "21" not in headers.get("J2", {})
    assert "22" not in headers.get("J2", {})


def test_module_n16r8():
    module, flash, psram = detect_module_flash("chip ESP32-S3-WROOM-1-N16R8")
    assert module == "ESP32-S3-WROOM-1-N16R8"
    assert (flash, psram) == (16, 8)


def test_build_profile():
    profile = build_profile("yd-test", SAMPLE, pdf_name="SCH.pdf", flash_mb=16, psram_mb=8)
    assert profile["board"] == "yd-test"
    assert profile["target"] == "esp32s3"
    assert profile["module"] == "ESP32-S3-WROOM-1"
    assert profile["flash_size_mb"] == 16
    assert profile["psram_mb"] == 8
    assert profile["psram_mode"] == "oct"
    assert profile["reserved"]["48"]["match_bus"] == ["ws2812", "neopixel"]
    assert "0" in profile["reserved"]
    assert "19" in profile["reserved"] and "43" in profile["reserved"]
    assert profile["onboard"]["rgb_led"]["gpio"] == 48
    assert profile["onboard"]["boot_button"]["gpio"] == 0
    assert profile["headers"]["J2"]["16"] == 48


def test_write_profile_force(tmp_path):
    out = write_profile(tmp_path, {"board": "x"}, force=False)
    assert out.exists()
    with pytest.raises(ValueError):
        write_profile(tmp_path, {"board": "x"}, force=False)
    write_profile(tmp_path, {"board": "y"}, force=True)
