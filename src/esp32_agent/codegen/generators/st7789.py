"""ST7789 / ILI9341 TFT generator (Arduino full, ESP-IDF skeleton)."""

from __future__ import annotations

from .base import DeviceGenerator
from ._util import add_symbol, resolve_pin
from ..fragment import CodeFragment, GenerationContext


class St7789Generator(DeviceGenerator):
    kind = "st7789"
    aliases = ("ili9341",)

    def arduino(self, ctx: GenerationContext) -> CodeFragment:
        frag = CodeFragment()
        mosi = resolve_pin(ctx, ctx.device, "mosi", "lcd", ["mosi", "sda", "din"])
        sclk = resolve_pin(ctx, ctx.device, "sclk", "lcd", ["sclk", "sck", "clk"])
        cs = resolve_pin(ctx, ctx.device, "cs", "lcd", ["cs"])
        dc = resolve_pin(ctx, ctx.device, "dc", "lcd", ["dc", "a0"])
        rst = resolve_pin(ctx, ctx.device, "rst", "lcd", ["rst", "reset"])
        bl = resolve_pin(ctx, ctx.device, "bl", "lcd", ["bl", "blk", "backlight"], required=False)

        mosi_sym = add_symbol(ctx, frag, "mosi", mosi, "TFT")
        sclk_sym = add_symbol(ctx, frag, "sclk", sclk, "TFT")
        cs_sym = add_symbol(ctx, frag, "cs", cs, "TFT")
        dc_sym = add_symbol(ctx, frag, "dc", dc, "TFT")
        rst_sym = add_symbol(ctx, frag, "rst", rst, "TFT")
        bl_sym = add_symbol(ctx, frag, "bl", int(bl), "TFT") if bl is not None else None

        width = int(ctx.device.params.get("width", 240))
        height = int(ctx.device.params.get("height", 320))

        frag.includes.extend(
            ["#include <SPI.h>", "#include <Adafruit_GFX.h>", "#include <Adafruit_ST7789.h>"]
        )
        frag.globals.append(
            f"Adafruit_ST7789 tft({cs_sym}, {dc_sym}, {rst_sym});"
        )
        if bl_sym:
            frag.setup.append(f"pinMode({bl_sym}, OUTPUT);")
            frag.setup.append(f"digitalWrite({bl_sym}, HIGH);")
        frag.setup.append(f"SPI.begin({sclk_sym}, -1, {mosi_sym}, {cs_sym});")
        frag.setup.append(f"tft.init({width}, {height});")
        frag.setup.append("tft.fillScreen(ST77XX_ORANGE);")
        frag.platformio_libs.extend(
            [
                "adafruit/Adafruit ST7735 and ST7789 Library",
                "adafruit/Adafruit GFX Library",
            ]
        )
        frag.references.append("skills/corpus/esp32-agent-skills/esp32-lvgl-and-displays/SKILL.md")
        return frag

    def espidf(self, ctx: GenerationContext) -> CodeFragment:
        frag = CodeFragment()
        mosi = resolve_pin(ctx, ctx.device, "mosi", "lcd", ["mosi", "sda", "din"])
        sclk = resolve_pin(ctx, ctx.device, "sclk", "lcd", ["sclk", "sck", "clk"])
        cs = resolve_pin(ctx, ctx.device, "cs", "lcd", ["cs"])
        dc = resolve_pin(ctx, ctx.device, "dc", "lcd", ["dc", "a0"])
        rst = resolve_pin(ctx, ctx.device, "rst", "lcd", ["rst", "reset"])
        mosi_sym = add_symbol(ctx, frag, "mosi", mosi, "TFT")
        sclk_sym = add_symbol(ctx, frag, "sclk", sclk, "TFT")
        cs_sym = add_symbol(ctx, frag, "cs", cs, "TFT")
        dc_sym = add_symbol(ctx, frag, "dc", dc, "TFT")
        rst_sym = add_symbol(ctx, frag, "rst", rst, "TFT")
        width = int(ctx.device.params.get("width", 240))
        height = int(ctx.device.params.get("height", 320))
        max_transfer = width * height * 2

        frag.includes.extend(
            [
                '#include "driver/spi_master.h"',
                '#include "esp_lcd_panel_io.h"',
                '#include "esp_lcd_panel_ops.h"',
                '#include "esp_lcd_panel_dev.h"',
                '#include "esp_lcd_panel_st7789.h"',
            ]
        )
        frag.init_functions.append(
            f"""static void st7789_init(void) {{
    spi_bus_config_t buscfg = {{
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
        .pclk_hz = 40 * 1000 * 1000,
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
    ESP_ERROR_CHECK(esp_lcd_new_panel_st7789(io, &panel_config, &panel));
    ESP_ERROR_CHECK(esp_lcd_panel_reset(panel));
    ESP_ERROR_CHECK(esp_lcd_panel_init(panel));
    ESP_ERROR_CHECK(esp_lcd_panel_invert_color(panel, true));
    ESP_ERROR_CHECK(esp_lcd_panel_disp_on_off(panel, true));
}}"""
        )
        frag.setup.append("st7789_init();")
        frag.references.append("skills/corpus/esp32-agent-skills/esp32-lvgl-and-displays/SKILL.md")
        return frag
