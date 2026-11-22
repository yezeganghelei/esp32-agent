"""BMP280 generator (ESP-IDF via esp-idf-lib/bmp280, Arduino via Adafruit)."""

from __future__ import annotations

from typing import List

from .base import DeviceGenerator
from ._util import add_symbol, format_address, resolve_pin
from ..fragment import CodeFragment, GenerationContext

_SKILL = "skills/corpus/esp32-agent-skills/esp32-i2c-sensors/SKILL.md"


class Bmp280Generator(DeviceGenerator):
    kind = "bmp280"
    aliases = ()

    def _pins(self, ctx: GenerationContext):
        return {
            "sda": resolve_pin(ctx, ctx.device, "sda", "i2c", ["sda"]),
            "scl": resolve_pin(ctx, ctx.device, "scl", "i2c", ["scl", "sck"]),
        }

    def arduino(self, ctx: GenerationContext) -> CodeFragment:
        pins = self._pins(ctx)
        frag = CodeFragment()
        sda_sym = add_symbol(ctx, frag, "sda", pins["sda"], "BMP280")
        scl_sym = add_symbol(ctx, frag, "scl", pins["scl"], "BMP280")
        address = format_address(ctx.device, 0x76)

        frag.includes.extend(["#include <Wire.h>", "#include <Adafruit_BMP280.h>"])
        frag.globals.append("Adafruit_BMP280 bmp;")
        frag.setup.append(f"Wire.begin({sda_sym}, {scl_sym});")
        frag.setup.append(
            f"""if (!bmp.begin({address})) {{
    Serial.println("BMP280 not found");
}}"""
        )
        frag.loop.append(
            'Serial.printf("BMP280 T=%.2f C P=%.2f hPa\\n", '
            "bmp.readTemperature(), bmp.readPressure() / 100.0F);"
        )
        frag.loop.append("delay(2000);")
        frag.platformio_libs.extend(
            ["adafruit/Adafruit BMP280 Library", "adafruit/Adafruit Unified Sensor"]
        )
        frag.references.append(_SKILL)
        return frag

    def espidf(self, ctx: GenerationContext) -> CodeFragment:
        pins = self._pins(ctx)
        frag = CodeFragment()
        sda_sym = add_symbol(ctx, frag, "sda", pins["sda"], "BMP280")
        scl_sym = add_symbol(ctx, frag, "scl", pins["scl"], "BMP280")
        address = format_address(ctx.device, 0x76)

        frag.includes.extend(
            ['#include <string.h>', '#include "bmp280.h"', '#include "i2cdev.h"']
        )
        frag.globals.append("static bmp280_t s_bmp280;")
        frag.globals.append("static int s_bmp280_ready = 0;")
        frag.init_functions.append(
            f"""static void bmp280_sensor_init(void) {{
    ESP_ERROR_CHECK(i2cdev_init());
    bmp280_params_t params;
    bmp280_init_default_params(&params);
    memset(&s_bmp280, 0, sizeof(s_bmp280));
    esp_err_t err = bmp280_init_desc(&s_bmp280, {address}, I2C_NUM_0, {sda_sym}, {scl_sym});
    if (err != ESP_OK) {{
        printf("BMP280 bus init failed: %s\\n", esp_err_to_name(err));
        return;
    }}
    err = bmp280_init(&s_bmp280, &params);
    if (err != ESP_OK) {{
        printf("BMP280 init failed (sensor not found?): %s\\n", esp_err_to_name(err));
        return;
    }}
    s_bmp280_ready = 1;
}}"""
        )
        frag.setup.append("bmp280_sensor_init();")
        frag.loop.extend(
            [
                "if (s_bmp280_ready) {",
                "    float bmp_t = 0, bmp_p = 0;",
                "    if (bmp280_read_float(&s_bmp280, &bmp_t, &bmp_p, NULL) == ESP_OK) {",
                '        printf("BMP280 T=%.2f C P=%.2f Pa\\n", bmp_t, bmp_p);',
                "    }",
                "}",
                "vTaskDelay(pdMS_TO_TICKS(2000));",
            ]
        )
        frag.idf_components.append("esp-idf-lib/bmp280: ^1.0.9")
        frag.references.append(_SKILL)
        return frag

    def references(self) -> List[str]:
        return [_SKILL]
