from esp32_agent.orchestrator import plan_from_text


def test_plan_esp32s3_i2c():
    plan = plan_from_text("ESP32-S3 I2C SSD1306 with WiFi")
    spec = plan["spec"]
    assert spec["target"] == "esp32s3"
    assert spec["wifi"] is True
    assert {p["gpio"] for p in spec["pins"]} == {8, 9}
    assert any(p["device"] == "SSD1306" for p in spec["pins"])


def test_plan_esp32c6_spi():
    plan = plan_from_text("ESP32-C6 SPI ST7789")
    spec = plan["spec"]
    assert spec["target"] == "esp32c6"
    assert {p["gpio"] for p in spec["pins"]} == {7, 2, 6, 10}


def test_plan_defaults_to_classic():
    plan = plan_from_text("I2C BME280")
    assert plan["spec"]["target"] == "esp32"
    assert any(note.startswith("No explicit target") for note in plan["notes"])
