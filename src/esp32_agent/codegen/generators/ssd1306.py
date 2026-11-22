"""SSD1306 / SH1106 OLED generator (Arduino full, ESP-IDF skeleton)."""

from __future__ import annotations

from .base import DeviceGenerator
from ._util import add_symbol, format_address, resolve_pin
from ..fragment import CodeFragment, GenerationContext


class Ssd1306Generator(DeviceGenerator):
    kind = "ssd1306"
    aliases = ()

    def arduino(self, ctx: GenerationContext) -> CodeFragment:
        frag = CodeFragment()
        sda = resolve_pin(ctx, ctx.device, "sda", "oled", ["sda"])
        scl = resolve_pin(ctx, ctx.device, "scl", "oled", ["scl", "sck"])
        sda_sym = add_symbol(ctx, frag, "sda", sda, "SSD1306")
        scl_sym = add_symbol(ctx, frag, "scl", scl, "SSD1306")
        address = format_address(ctx.device, 0x3C)
        width = int(ctx.device.params.get("width", 128))
        height = int(ctx.device.params.get("height", 64))

        frag.includes.extend(
            ["#include <Wire.h>", "#include <Adafruit_GFX.h>", "#include <Adafruit_SSD1306.h>"]
        )
        frag.globals.append(f"Adafruit_SSD1306 display({width}, {height}, &Wire, -1);")
        frag.setup.append(f"Wire.begin({sda_sym}, {scl_sym});")
        frag.setup.append(
            f"""if (!display.begin(SSD1306_SWITCHCAPVCC, {address})) {{
    Serial.println("SSD1306 init failed");
}} else {{
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(0, 0);
    display.println("ESP32-Agent");
    display.display();
}}"""
        )
        frag.platformio_libs.extend(
            ["adafruit/Adafruit SSD1306", "adafruit/Adafruit GFX Library"]
        )
        frag.references.append("skills/corpus/esp32-agent-skills/esp32-lvgl-and-displays/SKILL.md")
        return frag

    def espidf(self, ctx: GenerationContext) -> CodeFragment:
        frag = CodeFragment()
        sda = resolve_pin(ctx, ctx.device, "sda", "oled", ["sda"])
        scl = resolve_pin(ctx, ctx.device, "scl", "oled", ["scl", "sck"])
        sda_sym = add_symbol(ctx, frag, "sda", sda, "SSD1306")
        scl_sym = add_symbol(ctx, frag, "scl", scl, "SSD1306")
        address = format_address(ctx.device, 0x3C)
        height = int(ctx.device.params.get("height", 64))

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
            f"""static void ssd1306_init(void) {{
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
        printf("SSD1306 init failed: %s\\n", esp_err_to_name(err));
        return;
    }}
    err = esp_lcd_panel_disp_on_off(panel, true);
    if (err != ESP_OK) {{
        printf("SSD1306 display on failed: %s\\n", esp_err_to_name(err));
    }}
}}"""
        )
        frag.setup.append("ssd1306_init();")
        frag.references.append("skills/corpus/esp32-agent-skills/esp32-lvgl-and-displays/SKILL.md")
        return frag
