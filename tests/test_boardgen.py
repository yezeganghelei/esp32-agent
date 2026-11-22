import pytest

from esp32_agent.facts.boardgen import (
    build_profile,
    detect_camera,
    detect_headers,
    detect_module_flash,
    detect_name,
    detect_rgb_gpio,
    detect_sdcard,
    detect_target,
    parse_pinout,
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
    assert profile["module"] == "ESP32-S3-WROOM-1-N16R8"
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


CAMERA_TEXT = """
#define PWDN_GPIO_NUM -1
#define RESET_GPIO_NUM -1
#define XCLK_GPIO_NUM 15
#define SIOD_GPIO_NUM 4
#define SIOC_GPIO_NUM 5
#define Y2_GPIO_NUM 11
#define Y3_GPIO_NUM 9
#define Y4_GPIO_NUM 8
#define Y5_GPIO_NUM 10
#define Y6_GPIO_NUM 12
#define Y7_GPIO_NUM 18
#define Y8_GPIO_NUM 17
#define VSYNC_GPIO_NUM 6
#define Y9_GPIO_NUM 16
#define HREF_GPIO_NUM 7
#define PCLK_GPIO_NUM 13
SD_HOST_CMD SD_HOST_CLK SD_HOST_DATA
WS2812B
"""


def test_detect_camera():
    camera = detect_camera(CAMERA_TEXT)
    assert camera is not None
    assert camera["interface"] == "DVP"
    assert camera["xclk"] == 15
    assert camera["siod"] == 4 and camera["sioc"] == 5
    assert camera["vsync"] == 6 and camera["pclk"] == 13
    assert camera["y2"] == 11 and camera["y9"] == 16
    assert "pwdn" not in camera  # -1 is omitted


def test_detect_sdcard():
    sdcard = detect_sdcard(CAMERA_TEXT)
    assert sdcard is not None
    assert sdcard["interface"] == "SDMMC"
    assert sdcard["nets"]["cmd"] == "SD_HOST_CMD"


def test_build_profile_camera_and_sdcard():
    profile = build_profile("cam", CAMERA_TEXT)
    assert profile["onboard"]["camera"]["xclk"] == 15
    assert profile["onboard"]["i2c_camera"] == {"sda": 4, "scl": 5}
    assert profile["onboard"]["sdcard"]["interface"] == "SDMMC"
    assert profile["onboard"]["rgb_led"]["type"] == "ws2812"
    assert profile["reserved"]["15"]["reason"] == "the camera/DVP signal XCLK"


def test_parse_pinout_table():
    items = [
        {"text": "T4", "x": 624, "y": 332},
        {"text": "ADC1_CH3", "x": 734, "y": 332},
        {"text": "CAM_SIOD", "x": 853, "y": 332},
        {"text": "GPIO4", "x": 965, "y": 332},
        {"text": "GPIO48", "x": 1488, "y": 692},
        {"text": "WS2812", "x": 1609, "y": 692},
        {"text": "GPIO38", "x": 1488, "y": 513},
        {"text": "SD_CMD", "x": 1607, "y": 513},
        {"text": "3V3", "x": 965, "y": 272},
    ]
    pin_functions = parse_pinout(items, 2000, 1000)
    assert "CAM_SIOD" in pin_functions["4"]
    assert "ADC1_CH3" in pin_functions["4"]
    assert "WS2812" in pin_functions["48"]
    assert "SD_CMD" in pin_functions["38"]
    assert "3V3" not in pin_functions.get("4", [])


def test_build_profile_uses_pin_functions():
    pin_functions = {
        "2": ["LED ON"],
        "4": ["CAM_SIOD"],
        "5": ["CAM_SIOC"],
        "15": ["CAM_XCLK"],
        "38": ["SD_CMD"],
        "39": ["SD_CLK"],
        "40": ["SD_DATA"],
        "48": ["WS2812"],
    }
    profile = build_profile("cam", "", pin_functions=pin_functions)
    assert profile["pin_functions"]["48"] == ["WS2812"]
    assert profile["onboard"]["rgb_led"] == {"type": "ws2812", "gpio": 48}
    assert profile["onboard"]["camera"]["xclk"] == 15
    assert profile["onboard"]["camera"]["siod"] == 4
    assert profile["onboard"]["sdcard"]["pins"] == {"cmd": 38, "clk": 39, "data": 40}
    assert profile["onboard"]["led"]["gpio"] == 2
    assert "48" in profile["reserved"]
