"""ILI9341 TFT generator (ESP-IDF via espressif/esp_lcd_ili9341, Arduino via Adafruit)."""

from __future__ import annotations

from typing import List

from .base import DeviceGenerator
from ._util import add_symbol, resolve_pin
from ..fragment import CodeFragment, GenerationContext
from ...models import DeviceSpec

_SKILL = "skills/corpus/esp32-agent-skills/esp32-lvgl-and-displays/SKILL.md"


def _flag(device: DeviceSpec, key: str, default: bool = False) -> int:
    return 1 if (device.params or {}).get(key, default) else 0


class Ili9341Generator(DeviceGenerator):
    kind = "ili9341"
    aliases = ()

    def _pins(self, ctx: GenerationContext):
        return {
            "mosi": resolve_pin(ctx, ctx.device, "mosi", "lcd", ["mosi", "sda", "din"]),
            "sclk": resolve_pin(ctx, ctx.device, "sclk", "lcd", ["sclk", "sck", "clk"]),
            "cs": resolve_pin(ctx, ctx.device, "cs", "lcd", ["cs"]),
            "dc": resolve_pin(ctx, ctx.device, "dc", "lcd", ["dc", "a0"]),
            "rst": resolve_pin(ctx, ctx.device, "rst", "lcd", ["rst", "reset"]),
            "bl": resolve_pin(
                ctx, ctx.device, "bl", "lcd", ["bl", "blk", "backlight"], required=False
            ),
        }

    def arduino(self, ctx: GenerationContext) -> CodeFragment:
        pins = self._pins(ctx)
        frag = CodeFragment()
        mosi_sym = add_symbol(ctx, frag, "mosi", pins["mosi"], "TFT")
        sclk_sym = add_symbol(ctx, frag, "sclk", pins["sclk"], "TFT")
        cs_sym = add_symbol(ctx, frag, "cs", pins["cs"], "TFT")
        dc_sym = add_symbol(ctx, frag, "dc", pins["dc"], "TFT")
        rst_sym = add_symbol(ctx, frag, "rst", pins["rst"], "TFT")
        bl_sym = (
            add_symbol(ctx, frag, "bl", pins["bl"], "TFT")
            if pins["bl"] is not None
            else None
        )

        frag.includes.extend(
            ["#include <SPI.h>", "#include <Adafruit_GFX.h>", "#include <Adafruit_ILI9341.h>"]
        )
        frag.globals.append(f"Adafruit_ILI9341 tft({cs_sym}, {dc_sym}, {rst_sym});")
        if bl_sym:
            frag.setup.append(f"pinMode({bl_sym}, OUTPUT);")
            frag.setup.append(f"digitalWrite({bl_sym}, HIGH);")
        frag.setup.append(f"SPI.begin({sclk_sym}, -1, {mosi_sym}, {cs_sym});")
        frag.setup.append("tft.begin();")
        frag.setup.append("tft.fillScreen(ILI9341_ORANGE);")
        frag.platformio_libs.extend(
            ["adafruit/Adafruit ILI9341", "adafruit/Adafruit GFX Library"]
        )
        frag.references.append(_SKILL)
        return frag

    def espidf(self, ctx: GenerationContext) -> CodeFragment:
        pins = self._pins(ctx)
        frag = CodeFragment()
        mosi_sym = add_symbol(ctx, frag, "mosi", pins["mosi"], "TFT")
        sclk_sym = add_symbol(ctx, frag, "sclk", pins["sclk"], "TFT")
        cs_sym = add_symbol(ctx, frag, "cs", pins["cs"], "TFT")
        dc_sym = add_symbol(ctx, frag, "dc", pins["dc"], "TFT")
        rst_sym = add_symbol(ctx, frag, "rst", pins["rst"], "TFT")
        bl_sym = (
            add_symbol(ctx, frag, "bl", pins["bl"], "TFT")
            if pins["bl"] is not None
            else None
        )

        params = ctx.device.params or {}
        width = int(params.get("width", 240))
        height = int(params.get("height", 320))
        pclk = int(params.get("pclk_hz", 40 * 1000 * 1000))
        max_transfer = width * height * 2
        invert = _flag(ctx.device, "invert_color", False)
        swap_xy = _flag(ctx.device, "swap_xy", False)
        mirror_x = _flag(ctx.device, "mirror_x", False)
        mirror_y = _flag(ctx.device, "mirror_y", False)

        frag.includes.extend(
            [
                '#include "driver/spi_master.h"',
                '#include "esp_lcd_panel_io.h"',
                '#include "esp_lcd_panel_ops.h"',
                '#include "esp_lcd_panel_dev.h"',
                '#include "esp_lcd_ili9341.h"',
            ]
        )
        bl_setup = ""
        if bl_sym:
            bl_setup = (
                f"    gpio_set_direction({bl_sym}, GPIO_MODE_OUTPUT);\n"
                f"    gpio_set_level({bl_sym}, 1);\n"
            )
        frag.init_functions.append(
            f"""static void ili9341_init(void) {{
{bl_setup}    spi_bus_config_t buscfg = {{
        .mosi_io_num = {mosi_sym},
        .miso_io_num = -1,
        .sclk_io_num = {sclk_sym},
        .quadwp_io_num = -1,
        .quadhd_io_num = -1,
        .max_transfer_sz = {max_transfer},
    }};
    ESP_ERROR_CHECK(spi_bus_initialize(SPI2_HOST, &buscfg, SPI_DMA_CH_AUTO));

    esp_lcd_panel_io_handle_t io = NULL;
    esp_lcd_panel_io_spi_config_t io_config = {{
        .cs_gpio_num = {cs_sym},
        .dc_gpio_num = {dc_sym},
        .spi_mode = 0,
        .pclk_hz = {pclk},
        .trans_queue_depth = 10,
        .lcd_cmd_bits = 8,
        .lcd_param_bits = 8,
    }};
    ESP_ERROR_CHECK(esp_lcd_new_panel_io_spi((esp_lcd_spi_bus_handle_t)SPI2_HOST, &io_config, &io));

    esp_lcd_panel_handle_t panel = NULL;
    esp_lcd_panel_dev_config_t panel_config = {{
        .reset_gpio_num = {rst_sym},
        .bits_per_pixel = 16,
    }};
    ESP_ERROR_CHECK(esp_lcd_new_panel_ili9341(io, &panel_config, &panel));
    ESP_ERROR_CHECK(esp_lcd_panel_reset(panel));
    ESP_ERROR_CHECK(esp_lcd_panel_init(panel));
    ESP_ERROR_CHECK(esp_lcd_panel_invert_color(panel, {invert}));
    ESP_ERROR_CHECK(esp_lcd_panel_swap_xy(panel, {swap_xy}));
    ESP_ERROR_CHECK(esp_lcd_panel_mirror(panel, {mirror_x}, {mirror_y}));
    ESP_ERROR_CHECK(esp_lcd_panel_disp_on_off(panel, true));
}}"""
        )
        frag.setup.append("ili9341_init();")
        frag.idf_components.append("espressif/esp_lcd_ili9341: ^2.1.0")
        frag.references.append(_SKILL)
        return frag

    def references(self) -> List[str]:
        return [_SKILL]
