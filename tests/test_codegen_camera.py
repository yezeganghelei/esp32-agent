import pytest

from esp32_agent.codegen import generate_project_result
from esp32_agent.facts import load_chip
from esp32_agent.models import DeviceSpec, ProjectSpec

CHIP = load_chip("esp32s3")
BOARD = "esp32s3-camera-coreboard-v1.0"


def make_spec(**params):
    return ProjectSpec(
        target="esp32s3",
        framework="espidf",
        board=BOARD,
        name="camera_demo",
        devices=[DeviceSpec(kind="camera", params=params)],
    )


def test_camera_codegen_uses_board_pins():
    result = generate_project_result(make_spec(), CHIP)
    main = result.files["main/main.c"]
    assert "esp_camera_init(&config)" in main
    assert ".pin_xclk = 15" in main
    assert ".pin_sccb_sda = 4" in main
    assert ".pin_sccb_scl = 5" in main
    assert ".pin_d0 = 11" in main
    assert ".pin_pclk = 13" in main
    assert "camera_capture_test();" in main
    assert "espressif/esp32-camera" in result.files["main/idf_component.yml"]
    assert "ESP32-S3-Camera N16R8" in result.files["README.md"]


def test_camera_codegen_frame_params():
    result = generate_project_result(
        make_spec(frame_size="VGA", pixel_format="RGB565"), CHIP
    )
    main = result.files["main/main.c"]
    assert "FRAMESIZE_VGA" in main
    assert "PIXFORMAT_RGB565" in main


def test_camera_codegen_orientation():
    result = generate_project_result(make_spec(vflip=True, hmirror=True), CHIP)
    main = result.files["main/main.c"]
    assert "sensor->set_vflip(sensor, 1);" in main
    assert "sensor->set_hmirror(sensor, 1);" in main


def test_camera_codegen_requires_pins_without_board_profile():
    spec = ProjectSpec(
        target="esp32s3",
        framework="espidf",
        board="esp32s3-devkitc-1",
        devices=[DeviceSpec(kind="camera")],
    )
    with pytest.raises(ValueError):
        generate_project_result(spec, CHIP)


def test_camera_arduino_rejected():
    spec = ProjectSpec(
        target="esp32s3",
        framework="arduino",
        board=BOARD,
        devices=[DeviceSpec(kind="camera")],
    )
    with pytest.raises(ValueError):
        generate_project_result(spec, CHIP)
