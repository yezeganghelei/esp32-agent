"""SH1106 OLED generator (ESP-IDF: SSD1306-compatible driver + column gap)."""

from __future__ import annotations

from typing import List

from .base import DeviceGenerator
from ._util import add_symbol, format_address, resolve_pin
from ..fragment import CodeFragment, GenerationContext

_SKILL = "skills/corpus/esp32-agent-skills/esp32-lvgl-and-displays/SKILL.md"


class Sh1106Generator(DeviceGenerator):
    kind = "sh1106"
    aliases = ()

    def _pins(self, ctx: GenerationContext):
        return {
            "sda": resolve_pin(ctx, ctx.device, "sda", "oled", ["sda"]),
            "scl": resolve_pin(ctx, ctx.device, "scl", "oled", ["scl", "sck"]),
        }

    def arduino(self, ctx: GenerationContext) -> CodeFragment:
        pins = self._pins(ctx)
        frag = CodeFragment()
        sda_sym = add_symbol(ctx, frag, "sda", pins["sda"], "SH1106")
        scl_sym = add_symbol(ctx, frag, "scl", pins["scl"], "SH1106")
        address = format_address(ctx.device, 0x3C)
        width = int((ctx.device.params or {}).get("width", 128))
        height = int((ctx.device.params or {}).get("height", 64))

        frag.includes.extend(
            [
                "#include <Wire.h>",
                "#include <Adafruit_GFX.h>",
                "#include <Adafruit_SH110X.h>",
            ]
        )
        frag.globals.append(f"Adafruit_SH1106G display({width}, {height}, &Wire, -1);")
        frag.setup.append(f"Wire.begin({sda_sym}, {scl_sym});")
        frag.setup.append(
            f"""if (!display.begin({address}, true)) {{
    Serial.println("SH1106 not found");
}} else {{
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SH110X_WHITE);
    display.setCursor(0, 0);
    display.println("ESP32-Agent");
    display.display();
}}"""
        )
        frag.platformio_libs.extend(
            ["adafruit/Adafruit SH110X", "adafruit/Adafruit GFX Library"]
        )
        frag.warnings.append("SH1106 Arduino path is not build-tested in this repo")
        frag.references.append(_SKILL)
        return frag

    def espidf(self, ctx: GenerationContext) -> CodeFragment:
        pins = self._pins(ctx)
        frag = CodeFragment()
        sda_sym = add_symbol(ctx, frag, "sda", pins["sda"], "SH1106")
        scl_sym = add_symbol(ctx, frag, "scl", pins["scl"], "SH1106")
        address = format_address(ctx.device, 0x3C)
        params = ctx.device.params or {}
        height = int(params.get("height", 64))
        gap = int(params.get("gap", 2))

        frag.includes.extend(
            [
                '#include "driver/i2c.h"',
                '#include "esp_lcd_panel_io.h"',
                '#include "esp_lcd_panel_ops.h"',
                '#include "esp_lcd_panel_dev.h"',
                '#include "esp_lcd_panel_ssd1306.h"',
            ]
        )
        frag.init_functions.append(
            f"""/* SH1106: SSD1306-compatible driver + {gap}-column gap */
static void sh1106_init(void) {{
    i2c_config_t conf = {{
        .mode = I2C_MODE_MASTER,
        .sda_io_num = {sda_sym},
        .scl_io_num = {scl_sym},
        .sda_pullup_en = GPIO_PULLUP_ENABLE,
        .scl_pullup_en = GPIO_PULLUP_ENABLE,
        .master.clk_speed = 400000,
    }};
    ESP_ERROR_CHECK(i2c_param_config(I2C_NUM_0, &conf));
    ESP_ERROR_CHECK(i2c_driver_install(I2C_NUM_0, conf.mode, 0, 0, 0));

    esp_lcd_panel_io_handle_t io = NULL;
    esp_lcd_panel_io_i2c_config_t io_config = {{
        .dev_addr = {address},
        .control_phase_bytes = 1,
        .dc_bit_offset = 6,
        .lcd_cmd_bits = 8,
        .lcd_param_bits = 8,
    }};
    ESP_ERROR_CHECK(esp_lcd_new_panel_io_i2c(I2C_NUM_0, &io_config, &io));

    esp_lcd_panel_handle_t panel = NULL;
    esp_lcd_panel_ssd1306_config_t ssd1306_config = {{ .height = {height} }};
    esp_lcd_panel_dev_config_t panel_config = {{
        .reset_gpio_num = -1,
        .bits_per_pixel = 1,
        .vendor_config = &ssd1306_config,
    }};
    ESP_ERROR_CHECK(esp_lcd_new_panel_ssd1306(io, &panel_config, &panel));
    ESP_ERROR_CHECK(esp_lcd_panel_reset(panel));
    esp_err_t err = esp_lcd_panel_init(panel);
    if (err != ESP_OK) {{
        printf("SH1106 init failed: %s\\n", esp_err_to_name(err));
        return;
    }}
    err = esp_lcd_panel_set_gap(panel, {gap}, 0);
    if (err != ESP_OK) {{
        printf("SH1106 set_gap failed: %s\\n", esp_err_to_name(err));
    }}
    err = esp_lcd_panel_disp_on_off(panel, true);
    if (err != ESP_OK) {{
        printf("SH1106 display on failed: %s\\n", esp_err_to_name(err));
    }}
}}"""
        )
        frag.setup.append("sh1106_init();")
        frag.references.append(_SKILL)
        return frag

    def references(self) -> List[str]:
        return [_SKILL]
