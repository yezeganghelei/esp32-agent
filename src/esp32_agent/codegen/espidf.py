"""ESP-IDF framework code generator (targets ESP-IDF 5.x)."""

from __future__ import annotations

from typing import Dict, List, Optional

from ..facts.loader import load_board
from ..models import Chip, PinAssignment, ProjectSpec
from . import common
from .fragment import CodeFragment, GenerationContext
from .generators import generator_for


def _adc_info(chip: Chip, gpio: int) -> Optional[tuple]:
    if gpio in chip.adc1:
        return ("ADC_UNIT_1", chip.adc1[gpio])
    if gpio in chip.adc2:
        return ("ADC_UNIT_2", chip.adc2[gpio])
    return None


_CHOICE_PREFIXES = (
    "CONFIG_ESPTOOLPY_FLASHSIZE_",
    "CONFIG_ESPTOOLPY_FLASHMODE_",
    "CONFIG_ESPTOOLPY_FLASHFREQ_",
    "CONFIG_SPIRAM_MODE_",
    "CONFIG_SPIRAM_SPEED_",
)


def _board_sdkconfig(board: Optional[Dict]) -> List[str]:
    """Map structured board fields to ESP-IDF Kconfig lines."""
    if not board:
        return []
    lines: List[str] = []
    size = board.get("flash_size_mb")
    if size:
        lines.append(f"CONFIG_ESPTOOLPY_FLASHSIZE_{int(size)}MB=y")
    mode = board.get("flash_mode")
    if mode:
        lines.append(f"CONFIG_ESPTOOLPY_FLASHMODE_{str(mode).strip().upper()}=y")
    freq = board.get("flash_freq")
    if freq:
        lines.append(f"CONFIG_ESPTOOLPY_FLASHFREQ_{str(freq).strip().upper()}=y")
    psram_mb = board.get("psram_mb")
    if psram_mb and int(psram_mb) > 0:
        lines.append("CONFIG_SPIRAM=y")
        psram_mode = board.get("psram_mode")
        if psram_mode:
            lines.append(
                f"CONFIG_SPIRAM_MODE_{str(psram_mode).strip().upper()}=y"
            )
        psram_speed = board.get("psram_speed")
        if psram_speed:
            lines.append(
                f"CONFIG_SPIRAM_SPEED_{str(psram_speed).strip().upper()}=y"
            )
    lines.extend(str(line) for line in (board.get("sdkconfig_defaults") or []))
    return lines


def _choice_group(line: str) -> Optional[str]:
    symbol = line.split("=", 1)[0].strip()
    for prefix in _CHOICE_PREFIXES:
        if symbol.startswith(prefix):
            return prefix
    return None


def _merge_sdkconfig(lines: List[str]) -> List[str]:
    """Merge sdkconfig lines so later entries override earlier ones.

    Kconfig choice symbols such as ``CONFIG_ESPTOOLPY_FLASHSIZE_*`` share a
    group even though the symbol name differs, so a later choice replaces the
    earlier one instead of emitting two conflicting assignments.
    """
    merged: List[str] = []
    positions: Dict[str, int] = {}
    choices: Dict[str, int] = {}
    for raw in lines:
        line = str(raw).strip()
        if not line or line.startswith("#"):
            continue
        symbol = line.split("=", 1)[0].strip()
        group = _choice_group(line)
        if group is not None and group in choices:
            merged[choices[group]] = line
            continue
        if symbol in positions:
            merged[positions[symbol]] = line
            continue
        if group is not None:
            choices[group] = len(merged)
        positions[symbol] = len(merged)
        merged.append(line)
    return merged


def _pull_macro(pull: str) -> str:
    if pull in ("internal_up", "up"):
        return "GPIO_PULLUP_ONLY"
    if pull in ("internal_down", "down"):
        return "GPIO_PULLDOWN_ONLY"
    return "GPIO_FLOATING"


def _device_fragments(spec: ProjectSpec, chip: Chip) -> CodeFragment:
    symbols = common.pin_symbols(spec.pins)
    fragments: List[CodeFragment] = []
    for device in spec.devices:
        generator = generator_for(device)
        if generator is not None:
            fragments.append(
                generator.espidf(GenerationContext(spec, chip, device, symbols))
            )
    return CodeFragment.merge(fragments)


def generate(spec: ProjectSpec, chip: Chip) -> Dict[str, str]:
    cats = common.categorize(spec)
    roles = common.roles(spec)
    symbols = common.pin_symbols(spec.pins)
    fragment = _device_fragments(spec, chip)

    lines: List[str] = common.header(spec, chip, "espidf")
    lines.append("#include <stdio.h>")
    lines.append('#include "esp_err.h"')
    lines.append('#include "driver/gpio.h"')
    if cats["i2c"]:
        lines.append('#include "driver/i2c.h"')
    if cats["spi"]:
        lines.append('#include "driver/spi_master.h"')
    if cats["uart"]:
        lines.append('#include "driver/uart.h"')
    if cats["pwm"]:
        lines.append('#include "driver/ledc.h"')
    if cats["adc"]:
        lines.append('#include "esp_adc/adc_oneshot.h"')
    lines.extend(fragment.includes)
    if fragment.loop:
        lines.append('#include "freertos/FreeRTOS.h"')
        lines.append('#include "freertos/task.h"')
    lines.append("")
    lines.extend(common.defines(spec))
    lines.extend(fragment.defines)
    lines.append("")
    lines.extend(fragment.globals)
    if fragment.globals:
        lines.append("")

    if cats["i2c"] and roles["sda"] and roles["scl"]:
        lines.extend(
            [
                "static esp_err_t i2c_init(void) {",
                "    i2c_config_t conf = {",
                "        .mode = I2C_MODE_MASTER,",
                f"        .sda_io_num = {symbols[roles['sda'].gpio]},",
                f"        .scl_io_num = {symbols[roles['scl'].gpio]},",
                "        .sda_pullup_en = GPIO_PULLUP_ENABLE,",
                "        .scl_pullup_en = GPIO_PULLUP_ENABLE,",
                "        .master.clk_speed = 400000,",
                "    };",
                "    ESP_ERROR_CHECK(i2c_param_config(I2C_NUM_0, &conf));",
                "    return i2c_driver_install(I2C_NUM_0, conf.mode, 0, 0, 0);",
                "}",
                "",
            ]
        )

    if cats["spi"] and roles["mosi"] and roles["miso"] and roles["sclk"]:
        lines.extend(
            [
                "static esp_err_t spi_init(void) {",
                "    spi_bus_config_t bus = {",
                f"        .mosi_io_num = {symbols[roles['mosi'].gpio]},",
                f"        .miso_io_num = {symbols[roles['miso'].gpio]},",
                f"        .sclk_io_num = {symbols[roles['sclk'].gpio]},",
                "        .quadwp_io_num = -1,",
                "        .quadhd_io_num = -1,",
                "        .max_transfer_sz = 4096,",
                "    };",
                "    return spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_CH_AUTO);",
                "}",
                "",
            ]
        )
        if roles["cs"]:
            lines.append(f"// Chip select: {symbols[roles['cs'].gpio]} (drive it manually or via a device driver)")
            lines.append("")

    if cats["uart"] and roles["tx"] and roles["rx"]:
        lines.extend(
            [
                "static esp_err_t uart_init(void) {",
                "    uart_config_t cfg = {",
                "        .baud_rate = 115200,",
                "        .data_bits = UART_DATA_8_BITS,",
                "        .parity = UART_PARITY_DISABLE,",
                "        .stop_bits = UART_STOP_BITS_1,",
                "        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,",
                "        .source_clk = UART_SCLK_DEFAULT,",
                "    };",
                "    ESP_ERROR_CHECK(uart_driver_install(UART_NUM_1, 2048, 0, 0, NULL, 0));",
                "    ESP_ERROR_CHECK(uart_param_config(UART_NUM_1, &cfg));",
                f"    return uart_set_pin(UART_NUM_1, {symbols[roles['tx'].gpio]}, {symbols[roles['rx'].gpio]}, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE);",
                "}",
                "",
            ]
        )

    if cats["gpio_output"]:
        lines.append("static void gpio_outputs_init(void) {")
        for pin in cats["gpio_output"]:
            symbol = symbols[pin.gpio]
            lines.extend(
                [
                    "    gpio_config_t cfg = {",
                    f"        .pin_bit_mask = (1ULL << {symbol}),",
                    "        .mode = GPIO_MODE_OUTPUT,",
                    "        .pull_up_en = GPIO_PULLUP_DISABLE,",
                    "        .pull_down_en = GPIO_PULLDOWN_DISABLE,",
                    "        .intr_type = GPIO_INTR_DISABLE,",
                    "    };",
                    "    gpio_config(&cfg);",
                    f"    gpio_set_level({symbol}, 0);",
                ]
            )
        lines.extend(["}", ""])

    if cats["gpio_input"]:
        lines.append("static void gpio_inputs_init(void) {")
        for pin in cats["gpio_input"]:
            symbol = symbols[pin.gpio]
            lines.extend(
                [
                    "    gpio_config_t cfg = {",
                    f"        .pin_bit_mask = (1ULL << {symbol}),",
                    "        .mode = GPIO_MODE_INPUT,",
                    f"        .pull_up_en = {'GPIO_PULLUP_ENABLE' if pin.pull in ('internal_up', 'up') else 'GPIO_PULLUP_DISABLE'},",
                    f"        .pull_down_en = {'GPIO_PULLDOWN_ENABLE' if pin.pull in ('internal_down', 'down') else 'GPIO_PULLDOWN_DISABLE'},",
                    "        .intr_type = GPIO_INTR_DISABLE,",
                    "    };",
                    "    gpio_config(&cfg);",
                ]
            )
        lines.extend(["}", ""])

    if cats["pwm"]:
        lines.extend(
            [
                "static void pwm_init(void) {",
                "    ledc_timer_config_t timer = {",
                "        .speed_mode = LEDC_LOW_SPEED_MODE,",
                "        .duty_resolution = LEDC_TIMER_8_BIT,",
                "        .timer_num = LEDC_TIMER_0,",
                "        .freq_hz = 5000,",
                "        .clk_cfg = LEDC_AUTO_CLK,",
                "    };",
                "    ledc_timer_config(&timer);",
            ]
        )
        for index, pin in enumerate(cats["pwm"]):
            symbol = symbols[pin.gpio]
            lines.extend(
                [
                    "    ledc_channel_config_t ch = {",
                    f"        .gpio_num = {symbol},",
                    "        .speed_mode = LEDC_LOW_SPEED_MODE,",
                    f"        .channel = LEDC_CHANNEL_{index},",
                    "        .timer_sel = LEDC_TIMER_0,",
                    "        .duty = 0,",
                    "        .hpoint = 0,",
                    "    };",
                    "    ledc_channel_config(&ch);",
                ]
            )
        lines.extend(["}", ""])

    if cats["adc"]:
        resolved = []
        for pin in cats["adc"]:
            info = _adc_info(chip, pin.gpio)
            if info:
                resolved.append((pin, info))
        units = sorted({info[0] for _, info in resolved})
        lines.append("static void adc_init(void) {")
        lines.append("    adc_oneshot_chan_cfg_t chan_cfg = {")
        lines.append("        .atten = ADC_ATTEN_DB_12,")
        lines.append("        .bitwidth = ADC_BITWIDTH_12,")
        lines.append("    };")
        for unit in units:
            var = "unit1" if unit == "ADC_UNIT_1" else "unit2"
            lines.append(f"    adc_oneshot_unit_handle_t {var} = NULL;")
            lines.append(f"    adc_oneshot_unit_init_cfg_t {var}_cfg = {{ .unit_id = {unit} }};")
            lines.append(f"    adc_oneshot_new_unit(&{var}_cfg, &{var});")
        for pin, (unit, channel) in resolved:
            var = "unit1" if unit == "ADC_UNIT_1" else "unit2"
            lines.append(f"    // GPIO{pin.gpio}: {unit} channel {channel}")
            lines.append(f"    adc_oneshot_config_channel({var}, ADC_CHANNEL_{channel}, &chan_cfg);")
        for pin in cats["adc"]:
            if _adc_info(chip, pin.gpio) is None:
                lines.append(f"    // TODO: GPIO{pin.gpio} has no ADC channel")
        lines.extend(["}", ""])

    if cats["onewire"]:
        lines.append("static void onewire_init(void) {")
        for pin in cats["onewire"]:
            symbol = symbols[pin.gpio]
            lines.extend(
                [
                    "    gpio_config_t cfg = {",
                    f"        .pin_bit_mask = (1ULL << {symbol}),",
                    "        .mode = GPIO_MODE_INPUT_OUTPUT_OD,",
                    "        .pull_up_en = GPIO_PULLUP_ENABLE,",
                    "        .pull_down_en = GPIO_PULLDOWN_DISABLE,",
                    "        .intr_type = GPIO_INTR_DISABLE,",
                    "    };",
                    "    gpio_config(&cfg);",
                ]
            )
        lines.append("    // Use a 1-Wire component for the bus protocol.")
        lines.extend(["}", ""])

    for init_function in fragment.init_functions:
        lines.append(init_function)
        lines.append("")

    lines.append("void app_main(void) {")
    lines.append('    printf("Starting %s\\n", "' + spec.name + '");')
    if cats["i2c"] and roles["sda"] and roles["scl"]:
        lines.append("    ESP_ERROR_CHECK(i2c_init());")
    if cats["spi"] and roles["mosi"] and roles["miso"] and roles["sclk"]:
        lines.append("    ESP_ERROR_CHECK(spi_init());")
    if cats["uart"] and roles["tx"] and roles["rx"]:
        lines.append("    ESP_ERROR_CHECK(uart_init());")
    if cats["gpio_output"]:
        lines.append("    gpio_outputs_init();")
    if cats["gpio_input"]:
        lines.append("    gpio_inputs_init();")
    if cats["pwm"]:
        lines.append("    pwm_init();")
    if cats["adc"]:
        lines.append("    adc_init();")
    if cats["onewire"]:
        lines.append("    onewire_init();")
    for setup_line in fragment.setup:
        lines.append("    " + setup_line)
    for loop_line in fragment.loop:
        lines.append("    " + loop_line)
    lines.append("}")
    lines.append("")

    main_c = "\n".join(lines)

    root_cmake = "\n".join(
        [
            "cmake_minimum_required(VERSION 3.16)",
            "include($ENV{IDF_PATH}/tools/cmake/project.cmake)",
            f"project({spec.name})",
            "",
        ]
    )
    base_requires = ["driver", "esp_lcd"]
    if cats["adc"]:
        base_requires.append("esp_adc")
    requires = list(dict.fromkeys(base_requires + fragment.idf_requires))
    main_cmake = "\n".join(
        [
            'idf_component_register(SRCS "main.c"',
            '                       INCLUDE_DIRS "."',
            f'                       REQUIRES {" ".join(requires)})',
            "",
        ]
    )
    board = load_board(spec.board) if spec.board else None
    merged = _merge_sdkconfig(
        _board_sdkconfig(board) + list(fragment.sdkconfig) + list(spec.sdkconfig)
    )
    sdkconfig_lines = [f'CONFIG_IDF_TARGET="{spec.target}"']
    if board:
        sdkconfig_lines.append(
            f"# Board: {board.get('name', spec.board)} ({spec.board})"
        )
    sdkconfig_lines.extend(merged)
    sdkconfig = "\n".join(sdkconfig_lines) + "\n"

    files = {
        "CMakeLists.txt": root_cmake,
        "main/CMakeLists.txt": main_cmake,
        "main/main.c": main_c,
        "sdkconfig.defaults": sdkconfig,
    }
    if fragment.idf_components:
        component_lines = ["dependencies:"]
        for dependency in fragment.idf_components:
            component_lines.append(f"  {dependency}")
        files["main/idf_component.yml"] = "\n".join(component_lines) + "\n"
    return files
