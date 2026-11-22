"""BME280 / BMP280 generator (Arduino full, ESP-IDF skeleton)."""

from __future__ import annotations

from .base import DeviceGenerator
from ._util import add_symbol, format_address, resolve_pin
from ..fragment import CodeFragment, GenerationContext


class Bme280Generator(DeviceGenerator):
    kind = "bme280"
    aliases = ()

    def arduino(self, ctx: GenerationContext) -> CodeFragment:
        frag = CodeFragment()
        sda = resolve_pin(ctx, ctx.device, "sda", "i2c", ["sda"])
        scl = resolve_pin(ctx, ctx.device, "scl", "i2c", ["scl", "sck"])
        sda_sym = add_symbol(ctx, frag, "sda", sda, "BME280")
        scl_sym = add_symbol(ctx, frag, "scl", scl, "BME280")
        address = format_address(ctx.device, 0x76)

        frag.includes.extend(["#include <Wire.h>", "#include <Adafruit_BME280.h>"])
        frag.globals.append("Adafruit_BME280 bme;")
        frag.setup.append(f"Wire.begin({sda_sym}, {scl_sym});")
        frag.setup.append(
            f"""if (!bme.begin({address})) {{
    Serial.println("BME280 not found");
}}"""
        )
        frag.loop.append(
            'Serial.printf("BME280 T=%.2f C H=%.2f %% P=%.2f hPa\\n", '
            "bme.readTemperature(), bme.readHumidity(), bme.readPressure() / 100.0F);"
        )
        frag.loop.append("delay(2000);")
        frag.platformio_libs.extend(
            ["adafruit/Adafruit BME280 Library", "adafruit/Adafruit Unified Sensor"]
        )
        frag.references.append("skills/corpus/esp32-agent-skills/esp32-i2c-sensors/SKILL.md")
        return frag

    def espidf(self, ctx: GenerationContext) -> CodeFragment:
        frag = CodeFragment()
        sda = resolve_pin(ctx, ctx.device, "sda", "i2c", ["sda"])
        scl = resolve_pin(ctx, ctx.device, "scl", "i2c", ["scl", "sck"])
        sda_sym = add_symbol(ctx, frag, "sda", sda, "BME280")
        scl_sym = add_symbol(ctx, frag, "scl", scl, "BME280")
        address = format_address(ctx.device, 0x76)

        # i2c_bus.h defines its own i2c_config_t on IDF >= 5.3; including
        # driver/i2c.h as well would conflict.
        frag.includes.extend(['#include "i2c_bus.h"', '#include "bme280.h"'])
        frag.globals.append("static bme280_handle_t s_bme280 = NULL;")
        frag.globals.append("static int s_bme280_ready = 0;")
        frag.init_functions.append(
            f"""static void bme280_init(void) {{
    i2c_config_t conf = {{
        .mode = I2C_MODE_MASTER,
        .sda_io_num = {sda_sym},
        .scl_io_num = {scl_sym},
        .sda_pullup_en = GPIO_PULLUP_ENABLE,
        .scl_pullup_en = GPIO_PULLUP_ENABLE,
        .master.clk_speed = 400000,
    }};
    i2c_bus_handle_t bus = i2c_bus_create(I2C_NUM_0, &conf);
    if (!bus) {{
        printf("BME280 i2c bus init failed\\n");
        return;
    }}
    s_bme280 = bme280_create(bus, {address});
    if (!s_bme280) {{
        printf("BME280 not found\\n");
        return;
    }}
    esp_err_t err = bme280_default_init(s_bme280);
    if (err != ESP_OK) {{
        printf("BME280 init failed: %s\\n", esp_err_to_name(err));
        return;
    }}
    s_bme280_ready = 1;
}}"""
        )
        frag.setup.append("bme280_init();")
        frag.loop.extend(
            [
                "if (s_bme280_ready) {",
                "    float t, p, h;",
                "    bme280_read_temperature(s_bme280, &t);",
                "    bme280_read_pressure(s_bme280, &p);",
                "    bme280_read_humidity(s_bme280, &h);",
                '    printf("BME280 T=%.2f C H=%.2f %% P=%.2f hPa\\n", t, h, p / 100.0f);',
                "}",
                "vTaskDelay(pdMS_TO_TICKS(2000));",
            ]
        )
        frag.idf_components.append("espressif/bme280: ^0.1.1")
        return frag
