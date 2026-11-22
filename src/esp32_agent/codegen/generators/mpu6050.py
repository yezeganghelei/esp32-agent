"""MPU6050 generator (Arduino full, ESP-IDF skeleton)."""

from __future__ import annotations

from .base import DeviceGenerator
from ._util import add_symbol, format_address, resolve_pin
from ..fragment import CodeFragment, GenerationContext


class Mpu6050Generator(DeviceGenerator):
    kind = "mpu6050"
    aliases = ()

    def arduino(self, ctx: GenerationContext) -> CodeFragment:
        frag = CodeFragment()
        sda = resolve_pin(ctx, ctx.device, "sda", "i2c", ["sda"])
        scl = resolve_pin(ctx, ctx.device, "scl", "i2c", ["scl", "sck"])
        sda_sym = add_symbol(ctx, frag, "sda", sda, "MPU6050")
        scl_sym = add_symbol(ctx, frag, "scl", scl, "MPU6050")
        address = format_address(ctx.device, 0x68)

        frag.includes.extend(
            [
                "#include <Wire.h>",
                "#include <Adafruit_MPU6050.h>",
                "#include <Adafruit_Sensor.h>",
            ]
        )
        frag.globals.append("Adafruit_MPU6050 mpu;")
        frag.setup.append(f"Wire.begin({sda_sym}, {scl_sym});")
        frag.setup.append(
            f"""if (!mpu.begin({address})) {{
    Serial.println("MPU6050 not found");
}}"""
        )
        frag.loop.append("sensors_event_t a, g, temp;")
        frag.loop.append("mpu.getEvent(&a, &g, &temp);")
        frag.loop.append(
            'Serial.printf("MPU6050 ax=%.2f ay=%.2f az=%.2f\\n", '
            "a.acceleration.x, a.acceleration.y, a.acceleration.z);"
        )
        frag.loop.append("delay(500);")
        frag.platformio_libs.extend(
            ["adafruit/Adafruit MPU6050", "adafruit/Adafruit Unified Sensor"]
        )
        frag.references.append("skills/corpus/esp32-agent-skills/esp32-imu-sensors/SKILL.md")
        return frag

    def espidf(self, ctx: GenerationContext) -> CodeFragment:
        frag = CodeFragment()
        sda = resolve_pin(ctx, ctx.device, "sda", "i2c", ["sda"])
        scl = resolve_pin(ctx, ctx.device, "scl", "i2c", ["scl", "sck"])
        sda_sym = add_symbol(ctx, frag, "sda", sda, "MPU6050")
        scl_sym = add_symbol(ctx, frag, "scl", scl, "MPU6050")
        address = format_address(ctx.device, 0x68)

        frag.includes.append('#include "driver/i2c.h"')
        frag.globals.append("static int s_mpu6050_ready = 0;")
        frag.init_functions.append(
            f"""static esp_err_t mpu6050_write_reg(uint8_t reg, uint8_t value) {{
    i2c_cmd_handle_t cmd = i2c_cmd_link_create();
    i2c_master_start(cmd);
    i2c_master_write_byte(cmd, ({address} << 1) | I2C_MASTER_WRITE, true);
    i2c_master_write_byte(cmd, reg, true);
    i2c_master_write_byte(cmd, value, true);
    i2c_master_stop(cmd);
    esp_err_t err = i2c_master_cmd_begin(I2C_NUM_0, cmd, pdMS_TO_TICKS(100));
    i2c_cmd_link_delete(cmd);
    return err;
}}

static void mpu6050_init(void) {{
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
    esp_err_t err = mpu6050_write_reg(0x6B, 0x00);  // wake up
    if (err != ESP_OK) {{
        printf("MPU6050 not found: %s\\n", esp_err_to_name(err));
        return;
    }}
    err = mpu6050_write_reg(0x1C, 0x00);  // accelerometer +/-2g
    if (err != ESP_OK) {{
        printf("MPU6050 init failed: %s\\n", esp_err_to_name(err));
        return;
    }}
    err = mpu6050_write_reg(0x1B, 0x00);  // gyroscope +/-250 dps
    if (err != ESP_OK) {{
        printf("MPU6050 init failed: %s\\n", esp_err_to_name(err));
        return;
    }}
    s_mpu6050_ready = 1;
}}"""
        )
        frag.setup.append("mpu6050_init();")
        frag.loop.extend(
            [
                "if (s_mpu6050_ready) {",
                "    uint8_t data[14];",
                "    i2c_cmd_handle_t cmd = i2c_cmd_link_create();",
                "    i2c_master_start(cmd);",
                f"    i2c_master_write_byte(cmd, ({address} << 1) | I2C_MASTER_WRITE, true);",
                "    i2c_master_write_byte(cmd, 0x3B, true);",
                "    i2c_master_start(cmd);",
                f"    i2c_master_write_byte(cmd, ({address} << 1) | I2C_MASTER_READ, true);",
                "    i2c_master_read(cmd, data, sizeof(data), I2C_MASTER_LAST_NACK);",
                "    i2c_master_stop(cmd);",
                "    esp_err_t err = i2c_master_cmd_begin(I2C_NUM_0, cmd, pdMS_TO_TICKS(100));",
                "    i2c_cmd_link_delete(cmd);",
                "    if (err == ESP_OK) {",
                "        int16_t ax = (int16_t)((data[0] << 8) | data[1]);",
                "        int16_t ay = (int16_t)((data[2] << 8) | data[3]);",
                "        int16_t az = (int16_t)((data[4] << 8) | data[5]);",
                '        printf("MPU6050 ax=%.2f ay=%.2f az=%.2f\\n",',
                "               ax / 16384.0f, ay / 16384.0f, az / 16384.0f);",
                "    }",
                "}",
                "vTaskDelay(pdMS_TO_TICKS(500));",
            ]
        )
        return frag
