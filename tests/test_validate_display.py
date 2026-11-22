from esp32_agent.facts import load_chip
from esp32_agent.models import DeviceSpec, ProjectSpec
from esp32_agent.validate import validate_pinmap

CHIP = load_chip("esp32s3")


def _spec(kind, pins, board="esp32s3-devkitc-1", **params):
    return ProjectSpec(
        target="esp32s3",
        board=board,
        devices=[DeviceSpec(kind=kind, pins=pins, params=params)],
    )


SPI_PINS = {"mosi": 11, "sclk": 12, "cs": 10, "dc": 9, "rst": 8, "bl": 7}


def test_spi_lcd_valid():
    report = validate_pinmap(_spec("st7789", SPI_PINS), CHIP)
    assert report.valid
    assert not any(issue.code.startswith("LCD_") for issue in report.errors)


def test_spi_lcd_missing_pins():
    report = validate_pinmap(_spec("st7789", {"mosi": 11}), CHIP)
    assert any(issue.code == "LCD_PINS_MISSING" for issue in report.errors)


def test_spi_lcd_flash_pin():
    pins = dict(SPI_PINS)
    pins["mosi"] = 27
    report = validate_pinmap(_spec("st7789", pins), CHIP)
    assert any(issue.code == "FLASH_PIN" for issue in report.errors)


def test_spi_lcd_clock_warning():
    report = validate_pinmap(_spec("st7789", SPI_PINS, pclk_hz=100000000), CHIP)
    assert any(issue.code == "DISPLAY_SPI_CLOCK" for issue in report.warnings)


def test_i2c_oled_valid():
    report = validate_pinmap(_spec("ssd1306", {"sda": 8, "scl": 9}), CHIP)
    assert report.valid


def test_i2c_oled_missing_pins():
    report = validate_pinmap(_spec("ssd1306", {"sda": 8}), CHIP)
    assert any(issue.code == "OLED_PINS_MISSING" for issue in report.errors)
