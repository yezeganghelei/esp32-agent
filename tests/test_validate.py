from esp32_agent.facts import load_chip
from esp32_agent.models import PinAssignment, ProjectSpec
from esp32_agent.validate import validate_pinmap


def pin(gpio, function, bus="", direction="", pull="none", device=""):
    return PinAssignment(
        gpio=gpio,
        function=function,
        protocol_bus=bus,
        direction=direction,
        pull=pull,
        device=device,
    )


def codes(issues):
    return [issue.code for issue in issues]


def test_valid_i2c_s3():
    spec = ProjectSpec(
        target="esp32s3",
        pins=[
            pin(8, "I2C_SDA", "i2c", "inout", "external_up", "SSD1306"),
            pin(9, "I2C_SCL", "i2c", "output", "external_up", "SSD1306"),
        ],
    )
    report = validate_pinmap(spec, load_chip("esp32s3"))
    assert report.valid
    assert report.warnings == []


def test_flash_pin_is_error():
    spec = ProjectSpec(target="esp32s3", pins=[pin(27, "GPIO_OUT", "gpio", "output")])
    report = validate_pinmap(spec, load_chip("esp32s3"))
    assert not report.valid
    assert "FLASH_PIN" in codes(report.errors)


def test_duplicate_is_error():
    spec = ProjectSpec(
        target="esp32s3",
        pins=[pin(8, "A", "gpio", "output"), pin(8, "B", "gpio", "output")],
    )
    report = validate_pinmap(spec, load_chip("esp32s3"))
    assert not report.valid
    assert "DIRECT_CONFLICT" in codes(report.errors)


def test_input_only_cannot_drive():
    spec = ProjectSpec(target="esp32", pins=[pin(34, "LED", "gpio", "output")])
    report = validate_pinmap(spec, load_chip("esp32"))
    assert not report.valid
    assert "INPUT_ONLY" in codes(report.errors)


def test_strapping_warns():
    spec = ProjectSpec(target="esp32s3", pins=[pin(45, "GPIO_OUT", "gpio", "output")])
    report = validate_pinmap(spec, load_chip("esp32s3"))
    assert report.valid
    assert "STRAPPING_PIN" in codes(report.warnings)


def test_adc2_wifi_forbidden_on_classic():
    spec = ProjectSpec(
        target="esp32", wifi=True, pins=[pin(12, "ADC_IN", "adc", "input")]
    )
    report = validate_pinmap(spec, load_chip("esp32"))
    assert not report.valid
    assert "ADC2_WIFI" in codes(report.errors)


def test_missing_i2c_pullup_warns():
    spec = ProjectSpec(
        target="esp32s3",
        pins=[
            pin(8, "I2C_SDA", "i2c", "inout"),
            pin(9, "I2C_SCL", "i2c", "output"),
        ],
    )
    report = validate_pinmap(spec, load_chip("esp32s3"))
    assert report.valid
    assert codes(report.warnings).count("MISSING_PULLUP") == 2


def test_board_reserved_warns():
    spec = ProjectSpec(
        target="esp32s3",
        board="esp32s3-devkitc-1",
        pins=[pin(19, "GPIO_OUT", "gpio", "output")],
    )
    report = validate_pinmap(spec, load_chip("esp32s3"))
    warning_codes = codes(report.warnings)
    assert "USB_JTAG" in warning_codes
    assert "BOARD_RESERVED" in warning_codes
