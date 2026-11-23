"""Capacitive touch generator (ESP-IDF touch v2 API, ESP32-S3)."""

from __future__ import annotations

import re
from typing import List

from .base import DeviceGenerator
from ..fragment import CodeFragment, GenerationContext
from ...models import DeviceSpec

_TOUCH_RANGES = {
    "esp32": (0, 9),
    "esp32s2": (1, 14),
    "esp32s3": (1, 14),
}


def _channels(device: DeviceSpec) -> List[int]:
    values = (device.params or {}).get("channels")
    if isinstance(values, list):
        return [int(value) for value in values]
    channels = []
    for key in device.pins or {}:
        match = re.fullmatch(r"(?:ch|t)(\d+)", str(key).lower())
        if match:
            channels.append(int(match.group(1)))
    return channels


class TouchGenerator(DeviceGenerator):
    kind = "touch"
    aliases = ("touchpad", "touch_pad", "cap_touch")

    def _resolved(self, ctx: GenerationContext) -> List[int]:
        if ctx.chip.target != "esp32s3":
            raise ValueError(
                "touch codegen currently supports ESP32-S3 (touch v2 API); "
                f"target is {ctx.chip.target}"
            )
        channels = _channels(ctx.device)
        if not channels:
            raise ValueError(
                "touch requires params.channels (or device.pins ch<N>)"
            )
        low, high = _TOUCH_RANGES["esp32s3"]
        for channel in channels:
            if channel < low or channel > high:
                raise ValueError(
                    f"touch channel {channel} is out of range {low}..{high} on ESP32-S3"
                )
        return channels

    def espidf(self, ctx: GenerationContext) -> CodeFragment:
        channels = self._resolved(ctx)
        frag = CodeFragment()
        frag.includes.extend(
            [
                '#include "driver/touch_sensor.h"',
                '#include "freertos/FreeRTOS.h"',
                '#include "freertos/task.h"',
            ]
        )

        config_lines = "\n".join(
            f"    touch_pad_config((touch_pad_t){channel});" for channel in channels
        )
        read_lines = "\n".join(
            f"        uint32_t raw_{channel} = 0;\n"
            f"        touch_pad_read_raw_data((touch_pad_t){channel}, &raw_{channel});\n"
            f'        printf("touch CH{channel} raw=%lu\\n", (unsigned long)raw_{channel});'
            for channel in channels
        )
        frag.init_functions.append(
            f"""static void touch_init(void) {{
{config_lines}
    touch_pad_fsm_start();
}}

static void touch_read_test(void) {{
    for (int i = 0; i < 5; i++) {{
{read_lines}
        vTaskDelay(pdMS_TO_TICKS(500));
    }}
}}"""
        )
        frag.setup.extend(["touch_init();", "touch_read_test();"])
        frag.references.append(
            "skills/corpus/esp32-agent-skills/esp32-touch-and-input/SKILL.md"
        )
        return frag

    def arduino(self, ctx: GenerationContext) -> CodeFragment:
        channels = self._resolved(ctx)
        frag = CodeFragment()
        frag.loop.append(
            "// Capacitive touch channels: "
            + ", ".join(str(channel) for channel in channels)
        )
        for channel in channels:
            frag.loop.append(
                f'Serial.printf("touch CH{channel} raw=%d\\n", touchRead({channel}));'
            )
        frag.loop.append("delay(500);")
        frag.references.append(
            "skills/corpus/esp32-agent-skills/esp32-touch-and-input/SKILL.md"
        )
        return frag

    def references(self) -> List[str]:
        return ["skills/corpus/esp32-agent-skills/esp32-touch-and-input/SKILL.md"]
