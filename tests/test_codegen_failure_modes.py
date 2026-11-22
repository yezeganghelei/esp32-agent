from esp32_agent.codegen import generate_project_result
from esp32_agent.facts import load_chip
from esp32_agent.models import DeviceSpec, ProjectSpec

CHIP = load_chip("esp32s3")


def _main(kind, pins=None, **params):
    spec = ProjectSpec(
        target="esp32s3",
        framework="espidf",
        name=f"{kind}_demo",
        devices=[
            DeviceSpec(kind=kind, pins=pins or {"sda": 8, "scl": 9}, params=params)
        ],
    )
    return generate_project_result(spec, CHIP).files["main/main.c"]


def test_ssd1306_omits_legacy_scl_speed_hz():
    main = _main("ssd1306")
    assert ".scl_speed_hz" not in main
    assert "SSD1306 init failed" in main


def test_sh1106_omits_legacy_scl_speed_hz():
    main = _main("sh1106")
    assert ".scl_speed_hz" not in main
    assert "SH1106 init failed" in main
    assert "esp_lcd_panel_set_gap(panel, 2, 0)" in main


def test_bme280_reports_missing_sensor_without_abort():
    main = _main("bme280")
    assert "s_bme280_ready" in main
    assert "BME280 init failed" in main
    assert "ESP_ERROR_CHECK(bme280_default_init" not in main


def test_bmp280_reports_missing_sensor_without_abort():
    main = _main("bmp280")
    assert "s_bmp280_ready" in main
    assert "BMP280 init failed" in main
    assert "ESP_ERROR_CHECK(bmp280_init" not in main


def test_mpu6050_reports_missing_sensor_without_abort():
    main = _main("mpu6050")
    assert "s_mpu6050_ready" in main
    assert "MPU6050 not found" in main
    assert "return err;" in main
