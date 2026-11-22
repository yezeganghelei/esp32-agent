from esp32_agent.codegen import generate_project_result
from esp32_agent.facts import load_chip
from esp32_agent.models import PinAssignment, ProjectSpec


def test_adc_generator_requires_esp_adc():
    spec = ProjectSpec(
        target="esp32s3",
        framework="espidf",
        pins=[PinAssignment(1, "ADC", "adc", "ADC", "input")],
    )
    files = generate_project_result(spec, load_chip("esp32s3")).files
    assert "esp_adc" in files["main/CMakeLists.txt"]
