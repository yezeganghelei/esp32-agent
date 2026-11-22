from esp32_agent.codegen import generate_project_result
from esp32_agent.facts import load_chip
from esp32_agent.models import DeviceSpec, ProjectSpec

CHIP = load_chip("esp32s3")
SPI_PINS = {"mosi": 11, "sclk": 12, "cs": 10, "dc": 9, "rst": 8, "bl": 7}


def _spec(kind, pins, **params):
    return ProjectSpec(
        target="esp32s3",
        framework="espidf",
        name=f"{kind}_demo",
        devices=[DeviceSpec(kind=kind, pins=pins, params=params)],
    )


def test_ili9341_codegen():
    result = generate_project_result(
        _spec("ili9341", SPI_PINS, width=240, height=320), CHIP
    )
    main = result.files["main/main.c"]
    assert '#include "esp_lcd_ili9341.h"' in main
    assert "esp_lcd_new_panel_ili9341" in main
    assert "ili9341_init();" in main
    assert "esp_lcd_new_panel_st7789" not in main
    assert "espressif/esp_lcd_ili9341" in result.files["main/idf_component.yml"]


def test_sh1106_codegen():
    result = generate_project_result(_spec("sh1106", {"sda": 8, "scl": 9}), CHIP)
    main = result.files["main/main.c"]
    assert "esp_lcd_new_panel_ssd1306" in main
    assert "esp_lcd_panel_set_gap(panel, 2, 0)" in main
    assert "sh1106_init();" in main


def test_bmp280_codegen():
    result = generate_project_result(_spec("bmp280", {"sda": 8, "scl": 9}), CHIP)
    main = result.files["main/main.c"]
    assert '#include "bmp280.h"' in main
    assert "bmp280_init_desc" in main
    assert "bmp280_read_float" in main
    assert "bmp280_sensor_init();" in main
    assert "bme280_create" not in main
    assert "esp-idf-lib/bmp280" in result.files["main/idf_component.yml"]
