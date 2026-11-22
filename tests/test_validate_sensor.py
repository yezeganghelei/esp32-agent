from esp32_agent.facts import load_chip
from esp32_agent.models import DeviceSpec, ProjectSpec
from esp32_agent.validate import validate_pinmap

CHIP = load_chip("esp32s3")


def _spec(*devices):
    return ProjectSpec(
        target="esp32s3", board="esp32s3-devkitc-1", devices=list(devices)
    )


def device(kind, pins, **params):
    return DeviceSpec(kind=kind, pins=pins, params=params)


def test_i2c_sensor_valid():
    report = validate_pinmap(
        _spec(device("bme280", {"sda": 8, "scl": 9})), CHIP
    )
    assert report.valid


def test_sensor_missing_pins():
    report = validate_pinmap(_spec(device("bme280", {"sda": 8})), CHIP)
    assert any(issue.code == "SENSOR_PINS_MISSING" for issue in report.errors)


def test_sensor_address_conflict():
    report = validate_pinmap(
        _spec(
            device("bme280", {"sda": 8, "scl": 9}),
            device("mpu6050", {"sda": 8, "scl": 9}, address=0x76),
        ),
        CHIP,
    )
    assert any(issue.code == "I2C_ADDRESS_CONFLICT" for issue in report.errors)


def test_sensor_invalid_address():
    report = validate_pinmap(
        _spec(device("bme280", {"sda": 8, "scl": 9}, address=0x80)), CHIP
    )
    assert any(issue.code == "I2C_ADDRESS_INVALID" for issue in report.errors)


def test_sensor_bus_mismatch():
    report = validate_pinmap(
        _spec(
            device("bme280", {"sda": 8, "scl": 9}),
            device("mpu6050", {"sda": 10, "scl": 11}),
        ),
        CHIP,
    )
    assert any(issue.code == "I2C_BUS_MISMATCH" for issue in report.warnings)
