"""Arduino framework code generator."""

from __future__ import annotations

from typing import Dict, List

from ..models import Chip, ProjectSpec
from . import common
from .fragment import CodeFragment, GenerationContext
from .generators import generator_for


def _pull_mode(pull: str) -> str:
    if pull in ("internal_up", "up"):
        return "INPUT_PULLUP"
    if pull in ("internal_down", "down"):
        return "INPUT_PULLDOWN"
    return "INPUT"


def _device_fragments(spec: ProjectSpec, chip: Chip) -> CodeFragment:
    symbols = common.pin_symbols(spec.pins)
    fragments: List[CodeFragment] = []
    for device in spec.devices:
        generator = generator_for(device)
        if generator is not None:
            fragments.append(
                generator.arduino(GenerationContext(spec, chip, device, symbols))
            )
    return CodeFragment.merge(fragments)


def generate(spec: ProjectSpec, chip: Chip) -> Dict[str, str]:
    cats = common.categorize(spec)
    roles = common.roles(spec)
    symbols = common.pin_symbols(spec.pins)
    fragment = _device_fragments(spec, chip)

    lines: List[str] = common.header(spec, chip, "arduino")
    lines.append("#include <Arduino.h>")
    if cats["i2c"]:
        lines.append("#include <Wire.h>")
    if cats["spi"]:
        lines.append("#include <SPI.h>")
    if cats["onewire"]:
        lines.append("#include <OneWire.h>")
        lines.append("#include <DallasTemperature.h>")
    lines.extend(fragment.includes)
    lines.append("")
    lines.extend(common.defines(spec))
    lines.extend(fragment.defines)
    lines.append("")

    lines.extend(fragment.globals)
    if fragment.globals:
        lines.append("")

    for index, pin in enumerate(cats["onewire"]):
        suffix = "" if len(cats["onewire"]) == 1 else f"_{index}"
        lines.append(f"OneWire oneWire{suffix}({symbols[pin.gpio]});")
        lines.append(f"DallasTemperature sensors{suffix}(&oneWire{suffix});")
    if cats["onewire"]:
        lines.append("")

    lines.append("void setup() {")
    lines.append("    Serial.begin(115200);")
    lines.append("    delay(200);")
    lines.append("")

    if cats["i2c"]:
        if roles["sda"] and roles["scl"]:
            lines.append(
                "    Wire.begin({}, {});".format(
                    symbols[roles["sda"].gpio], symbols[roles["scl"].gpio]
                )
            )
        else:
            lines.append("    // TODO: I2C needs SDA and SCL pins")

    if cats["spi"]:
        if roles["mosi"] and roles["miso"] and roles["sclk"]:
            cs = symbols[roles["cs"].gpio] if roles["cs"] else "SS"
            lines.append(
                "    SPI.begin({}, {}, {}, {});".format(
                    symbols[roles["sclk"].gpio],
                    symbols[roles["miso"].gpio],
                    symbols[roles["mosi"].gpio],
                    cs,
                )
            )
            if roles["cs"]:
                lines.append(f"    pinMode({cs}, OUTPUT);")
                lines.append(f"    digitalWrite({cs}, HIGH);")
        else:
            lines.append("    // TODO: SPI needs SCLK, MISO and MOSI pins")

    if cats["uart"]:
        if roles["tx"] and roles["rx"]:
            lines.append(
                "    Serial1.begin(115200, SERIAL_8N1, {}, {});".format(
                    symbols[roles["rx"].gpio], symbols[roles["tx"].gpio]
                )
            )
        else:
            lines.append("    // TODO: UART needs TX and RX pins")

    for pin in cats["gpio_output"]:
        symbol = symbols[pin.gpio]
        lines.append(f"    pinMode({symbol}, OUTPUT);")
        lines.append(f"    digitalWrite({symbol}, LOW);")

    for pin in cats["gpio_input"]:
        symbol = symbols[pin.gpio]
        mode = _pull_mode(pin.pull)
        lines.append(f"    pinMode({symbol}, {mode});")
        if pin.gpio in set(chip.input_only) and mode != "INPUT":
            lines.append(f"    // {symbol} is input-only; use an external pull resistor")

    for index, pin in enumerate(cats["pwm"]):
        symbol = symbols[pin.gpio]
        lines.append("#if defined(ESP_ARDUINO_VERSION_MAJOR) && ESP_ARDUINO_VERSION_MAJOR >= 3")
        lines.append(f"    ledcAttach({symbol}, 5000, 8);")
        lines.append("#else")
        lines.append(f"    ledcSetup({index}, 5000, 8);")
        lines.append(f"    ledcAttachPin({symbol}, {index});")
        lines.append("#endif")

    if cats["adc"]:
        lines.append("    analogReadResolution(12);  // 12-bit, 0-4095")
        lines.append("    // analogSetAttenuation(ADC_11db);  // full 0-3.3V range")

    for index, _pin in enumerate(cats["onewire"]):
        suffix = "" if len(cats["onewire"]) == 1 else f"_{index}"
        lines.append(f"    sensors{suffix}.begin();")

    for setup_line in fragment.setup:
        lines.append("    " + setup_line)

    lines.append('    Serial.println("Initialized");')
    lines.append("}")
    lines.append("")
    lines.append("void loop() {")
    if fragment.loop:
        for loop_line in fragment.loop:
            lines.append("    " + loop_line)
    else:
        lines.append("    // Application logic goes here.")
        lines.append("    delay(1000);")
    lines.append("}")

    main_cpp = "\n".join(lines) + "\n"

    pio_lines = [
        f"[env:{spec.target}]",
        "platform = espressif32",
        f"board = {common.pio_board(spec.target, spec.board)}",
        "framework = arduino",
        "monitor_speed = 115200",
        "",
    ]
    if fragment.platformio_libs:
        pio_lines.append("lib_deps =")
        for lib in fragment.platformio_libs:
            pio_lines.append(f"    {lib}")
        pio_lines.append("")
    pio_lines.extend(["build_flags =", "    -DCORE_DEBUG_LEVEL=0", ""])

    return {"platformio.ini": "\n".join(pio_lines), "src/main.cpp": main_cpp}
