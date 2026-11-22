from esp32_agent.codegen import generate_project
from esp32_agent.facts import load_chip
from esp32_agent.models import PinAssignment, ProjectSpec


def make_spec(framework):
    return ProjectSpec(
        target="esp32s3",
        framework=framework,
        name="demo",
        pins=[
            PinAssignment(8, "I2C_SDA", "i2c", "SSD1306", "inout", "external_up"),
            PinAssignment(9, "I2C_SCL", "i2c", "SSD1306", "output", "external_up"),
            PinAssignment(4, "LED", "gpio", "LED", "output"),
            PinAssignment(5, "PWM_LED", "pwm", "LED", "output"),
            PinAssignment(1, "ADC_IN", "adc", "SENSOR", "input"),
        ],
    )


def test_arduino_files():
    files = generate_project(make_spec("arduino"), load_chip("esp32s3"))
    assert "platformio.ini" in files
    assert "src/main.cpp" in files
    main = files["src/main.cpp"]
    assert "#define PIN_I2C_SDA 8" in main
    assert "Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL)" in main
    assert "ledcAttach" in main
    assert "analogReadResolution" in main
    assert "board = esp32-s3-devkitc-1" in files["platformio.ini"]


def test_espidf_files():
    files = generate_project(make_spec("espidf"), load_chip("esp32s3"))
    assert "main/main.c" in files
    main = files["main/main.c"]
    assert "app_main" in main
    assert "i2c_init" in main
    assert "esp_adc/adc_oneshot.h" in main
    assert "ledc_channel_config" in main
    assert "gpio_outputs_init" in main
