from esp32_agent.facts import load_chip
from esp32_agent.models import DeviceSpec, ProjectSpec
from esp32_agent.validate import validate_pinmap

S3 = load_chip("esp32s3")


def _spec(device, target="esp32s3", board="esp32s3-devkitc-1"):
    return ProjectSpec(target=target, board=board, devices=[device])


def test_touch_valid():
    report = validate_pinmap(
        _spec(DeviceSpec(kind="touch", params={"channels": [1, 2, 3]})), S3
    )
    assert report.valid


def test_touch_invalid_channel():
    report = validate_pinmap(
        _spec(DeviceSpec(kind="touch", params={"channels": [99]})), S3
    )
    assert any(issue.code == "TOUCH_INVALID_CHANNEL" for issue in report.errors)


def test_touch_missing_channels():
    report = validate_pinmap(
        _spec(DeviceSpec(kind="touch", pins={}, params={})), S3
    )
    assert any(issue.code == "TOUCH_CHANNELS_MISSING" for issue in report.errors)


def test_touch_unsupported_target():
    c3 = load_chip("esp32c3")
    report = validate_pinmap(
        _spec(DeviceSpec(kind="touch", params={"channels": [1]}), target="esp32c3"),
        c3,
    )
    assert any(issue.code == "TOUCH_UNSUPPORTED_TARGET" for issue in report.errors)


def test_touch_channel_gpio_mismatch():
    report = validate_pinmap(
        _spec(
            DeviceSpec(kind="touch", pins={"ch1": 2}, params={"channels": [1]})
        ),
        S3,
    )
    assert any(
        issue.code == "TOUCH_CHANNEL_GPIO_MISMATCH" for issue in report.warnings
    )
