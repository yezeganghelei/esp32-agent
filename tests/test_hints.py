from esp32_agent.hints import all_hints, get_hint, match_text, render_hints
from esp32_agent.skills import load_registry


def codes(hints):
    return [hint.code for hint in hints]


def test_flash_connect_hint():
    hints = match_text("Failed to connect to ESP32: No serial data received", stage="flash")
    assert "FLASH_FAILED_CONNECT" in codes(hints)


def test_no_idf_hint():
    hints = match_text("idf.py not found. Source the ESP-IDF export script first.", stage="build")
    assert "TOOL_NO_IDF" in codes(hints)


def test_invalid_header_hint():
    hints = match_text("invalid header: 0xffffffff", stage="boot")
    assert "FLASH_INVALID_HEADER" in codes(hints)


def test_download_mode_hint():
    hints = match_text("boot:0x0 (DOWNLOAD(USB/UART0)) waiting for download", stage="doctor")
    assert "BOOT_DOWNLOAD_MODE" in codes(hints)


def test_build_env_pio_hint():
    hints = match_text("espressif32 platform not installed", stage="doctor")
    assert "BUILD_ENV_PIO_PLATFORM" in codes(hints)


def test_build_env_hint():
    assert get_hint("BUILD_ENV_TARGET_MISMATCH") is not None
    hints = match_text("expected esp32c6, sdkconfig says esp32s3", stage="doctor")
    assert "BUILD_ENV_TARGET_MISMATCH" in codes(hints)


def test_no_docker_hint():
    hints = match_text("docker not found", stage="build")
    assert "TOOL_NO_DOCKER" in codes(hints)


def test_not_enumerated_hint():
    assert get_hint("PORT_NOT_ENUMERATED") is not None
    hints = match_text("no new USB device detected", stage="doctor")
    assert "PORT_NOT_ENUMERATED" in codes(hints)


def test_camera_probe_hint():
    hints = match_text(
        "E camera: Detected camera not supported. "
        "Camera probe failed with error 0x106(ESP_ERR_NOT_SUPPORTED)",
        stage="boot",
    )
    assert "CAMERA_PROBE_FAILED" in codes(hints)


def test_sensor_not_found_hint():
    hints = match_text("BME280 not found", stage="boot")
    assert "SENSOR_NOT_FOUND" in codes(hints)


def test_touch_hint():
    hints = match_text("touch_pad_read_raw_data failed", stage="boot")
    assert "TOUCH_NOT_WORKING" in codes(hints)


def test_lcd_init_hint():
    hints = match_text("E lcd: esp_lcd_panel_init failed", stage="boot")
    assert "LCD_INIT_FAILED" in codes(hints)


def test_hint_skills_are_registered():
    ids = {entry["id"] for entry in load_registry()["skills"]}
    missing = [hint.code for hint in all_hints() if hint.skill and hint.skill not in ids]
    assert not missing


def test_get_hint_and_render():
    hint = get_hint("FLASH_NO_PRESENT_PORT")
    assert hint is not None
    text = render_hints([hint])
    assert "FLASH_NO_PRESENT_PORT" in text
    assert "Reference:" in text
