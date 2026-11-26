"""WS2812 / NeoPixel generator."""

from __future__ import annotations

from typing import List, Sequence

from .base import DeviceGenerator
from ..fragment import CodeFragment, GenerationContext
from ...models import DeviceSpec


def _color(device: DeviceSpec) -> Sequence[int]:
    color = device.params.get("color", [255, 165, 0])
    if not isinstance(color, (list, tuple)) or len(color) != 3:
        raise ValueError("ws2812 params.color must be [r, g, b]")
    values = [int(item) for item in color]
    if any(item < 0 or item > 255 for item in values):
        raise ValueError("ws2812 color components must be 0..255")
    return values


def _data_pin(device: DeviceSpec) -> int:
    gpio = (
        device.pins.get("data")
        or device.pins.get("din")
        or next(iter(device.pins.values()), None)
    )
    if gpio is None:
        raise ValueError("ws2812 requires pins.data")
    return int(gpio)


class Ws2812Generator(DeviceGenerator):
    kind = "ws2812"
    aliases = ("neopixel",)

    def arduino(self, ctx: GenerationContext) -> CodeFragment:
        frag = CodeFragment()
        gpio = _data_pin(ctx.device)
        symbol, define = ctx.symbol("data", gpio, "WS2812")
        if define:
            frag.defines.append(define)
        r, g, b = _color(ctx.device)
        frag.setup.append(f"neopixelWrite({symbol}, {r}, {g}, {b});")
        frag.setup.append(f'Serial.println("WS2812 orange RGB({r},{g},{b})");')
        frag.references.append(
            "skills/corpus/esp32-agent-skills/esp32-addressable-leds/SKILL.md"
        )
        return frag

    def espidf(self, ctx: GenerationContext) -> CodeFragment:
        frag = CodeFragment()
        gpio = _data_pin(ctx.device)
        symbol, define = ctx.symbol("data", gpio, "WS2812")
        if define:
            frag.defines.append(define)
        r, g, b = _color(ctx.device)
        frag.includes.extend(['#include "led_strip.h"', '#include "driver/rmt_types.h"'])
        frag.init_functions.append(
            f"""static void ws2812_init(void) {{
    led_strip_config_t strip_config = {{
        .strip_gpio_num = {symbol},
        .max_leds = 1,
        .led_pixel_format = LED_PIXEL_FORMAT_GRB,
        .led_model = LED_MODEL_WS2812,
        .flags.invert_out = false,
    }};
    led_strip_rmt_config_t rmt_config = {{
        .clk_src = RMT_CLK_SRC_DEFAULT,
        .resolution_hz = 10 * 1000 * 1000,
        .mem_block_symbols = 64,
        .flags.with_dma = false,
    }};
    led_strip_handle_t strip = NULL;
    ESP_ERROR_CHECK(led_strip_new_rmt_device(&strip_config, &rmt_config, &strip));
    ESP_ERROR_CHECK(led_strip_clear(strip));
    ESP_ERROR_CHECK(led_strip_set_pixel(strip, 0, {r}, {g}, {b}));
    ESP_ERROR_CHECK(led_strip_refresh(strip));
}}"""
        )
        frag.setup.append("ws2812_init();")
        frag.idf_components.append("espressif/led_strip: ^2.5.0")
        frag.references.append(
            "skills/corpus/esp32-agent-skills/esp32-addressable-leds/SKILL.md"
        )
        return frag

    def esphome(self, ctx: GenerationContext):
        from ..esphome_fragment import EsphomeFragment

        frag = EsphomeFragment()
        gpio = _data_pin(ctx.device)
        r, g, b = _color(ctx.device)
        red = round(r * 100 / 255)
        green = round(g * 100 / 255)
        blue = round(b * 100 / 255)
        frag.config.setdefault("light", []).append(
            {
                "platform": "esp32_rmt_led_strip",
                "id": "ws2812",
                "name": "WS2812",
                "pin": f"GPIO{gpio}",
                "num_leds": 1,
                "chipset": "WS2812",
                "rgb_order": "GRB",
            }
        )
        frag.on_boot.append(
            {
                "light.turn_on": {
                    "id": "ws2812",
                    "red": f"{red}%",
                    "green": f"{green}%",
                    "blue": f"{blue}%",
                }
            }
        )
        frag.references.append(
            "skills/corpus/esp32-agent-skills/esp32-addressable-leds/SKILL.md"
        )
        return frag

    def micropython(self, ctx: GenerationContext) -> CodeFragment:
        frag = CodeFragment()
        gpio = _data_pin(ctx.device)
        r, g, b = _color(ctx.device)
        frag.includes.append("import neopixel")
        frag.globals.append(f"ws2812 = neopixel.NeoPixel(machine.Pin({gpio}), 1)")
        frag.setup.append(f"ws2812[0] = ({r}, {g}, {b})")
        frag.setup.append("ws2812.write()")
        frag.setup.append(f'print("WS2812 RGB({r},{g},{b})")')
        frag.loop.extend(["time.sleep(2)", 'print("LED=on")'])
        frag.references.append(
            "skills/corpus/esp32-agent-skills/esp32-addressable-leds/SKILL.md"
        )
        return frag

    def references(self) -> List[str]:
        return ["skills/corpus/esp32-agent-skills/esp32-addressable-leds/SKILL.md"]
