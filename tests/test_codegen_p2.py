from esp32_agent.codegen import generate_project_result
from esp32_agent.facts import load_chip
from esp32_agent.models import DeviceSpec, ProjectSpec

CHIP = load_chip("esp32s3")


def make_spec(framework, device):
    return ProjectSpec(
        target="esp32s3",
        framework=framework,
        devices=[device],
    )


def test_ssd1306_arduino():
    device = DeviceSpec(
        kind="ssd1306",
        protocol_bus="i2c",
        device="SSD1306",
        pins={"sda": 8, "scl": 9},
        params={"address": "0x3C"},
    )
    result = generate_project_result(make_spec("arduino", device), CHIP)
    main = result.files["src/main.cpp"]
    assert "Adafruit_SSD1306" in main
    assert "display.begin(SSD1306_SWITCHCAPVCC, 0x3C)" in main
    assert "Adafruit SSD1306" in result.files["platformio.ini"]


def test_ssd1306_espidf():
    device = DeviceSpec(
        kind="ssd1306",
        protocol_bus="i2c",
        device="SSD1306",
        pins={"sda": 8, "scl": 9},
    )
    result = generate_project_result(make_spec("espidf", device), CHIP)
    main = result.files["main/main.c"]
    assert "esp_lcd_new_panel_ssd1306" in main
    assert "i2c_param_config(I2C_NUM_0" in main
    assert "ssd1306_init();" in main
    assert "REQUIRES driver esp_lcd" in result.files["main/CMakeLists.txt"]
    assert not result.warnings


def test_st7789_arduino():
    device = DeviceSpec(
        kind="st7789",
        protocol_bus="spi",
        device="ST7789",
        pins={"mosi": 11, "sclk": 12, "cs": 10, "dc": 13, "rst": 14},
    )
    result = generate_project_result(make_spec("arduino", device), CHIP)
    main = result.files["src/main.cpp"]
    assert "Adafruit_ST7789" in main
    assert "tft.init(240, 320)" in main
    assert "ST77XX_ORANGE" in main


def test_st7789_espidf():
    device = DeviceSpec(
        kind="st7789",
        protocol_bus="spi",
        device="ST7789",
        pins={"mosi": 11, "sclk": 12, "cs": 10, "dc": 13, "rst": 14},
    )
    result = generate_project_result(make_spec("espidf", device), CHIP)
    main = result.files["main/main.c"]
    assert "esp_lcd_new_panel_st7789" in main
    assert "spi_bus_initialize(SPI2_HOST" in main
    assert "st7789_init();" in main


def test_bme280_arduino():
    device = DeviceSpec(
        kind="bme280",
        protocol_bus="i2c",
        device="BME280",
        pins={"sda": 8, "scl": 9},
        params={"address": "0x76"},
    )
    result = generate_project_result(make_spec("arduino", device), CHIP)
    main = result.files["src/main.cpp"]
    assert "Adafruit_BME280" in main
    assert "bme.begin(0x76)" in main
    assert "bme.readTemperature()" in main


def test_bme280_espidf():
    device = DeviceSpec(
        kind="bme280",
        protocol_bus="i2c",
        device="BME280",
        pins={"sda": 8, "scl": 9},
    )
    result = generate_project_result(make_spec("espidf", device), CHIP)
    main = result.files["main/main.c"]
    assert "bme280_create" in main
    assert "bme280_read_temperature" in main
    assert "espressif/bme280" in result.files["main/idf_component.yml"]


def test_mpu6050_arduino():
    device = DeviceSpec(
        kind="mpu6050",
        protocol_bus="i2c",
        device="MPU6050",
        pins={"sda": 8, "scl": 9},
    )
    result = generate_project_result(make_spec("arduino", device), CHIP)
    main = result.files["src/main.cpp"]
    assert "Adafruit_MPU6050" in main
    assert "mpu.begin(0x68)" in main
    assert "mpu.getEvent" in main


def test_mpu6050_espidf():
    device = DeviceSpec(
        kind="mpu6050",
        protocol_bus="i2c",
        device="MPU6050",
        pins={"sda": 8, "scl": 9},
    )
    result = generate_project_result(make_spec("espidf", device), CHIP)
    main = result.files["main/main.c"]
    assert "mpu6050_init" in main
    assert "i2c_master_read" in main
    assert "0x3B" in main


def test_unknown_device_kind_rejected():
    device = DeviceSpec(kind="foo9000", device="Foo", pins={"data": 4})
    try:
        generate_project_result(make_spec("arduino", device), CHIP)
    except ValueError as exc:
        assert "foo9000" in str(exc)
    else:
        raise AssertionError("expected unsupported device error")
