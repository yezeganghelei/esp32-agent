# ADR-0007: ESPHome 作为第四框架（P1：总线/GPIO/WS2812）

- Status: Accepted (P1)
- Date: 2026-11-22
- Related: `src/esp32_agent/codegen/esphome.py`、`docs/esp32-agent-codegen-rules.md`、`docs/esp32-agent-capability-matrix.md`

## Context

需要同一份 spec 也生成 ESPHome 配置。ESPHome 是 **YAML 声明式框架**，不是 C 代码框架：

- 不能复用 IDF/Arduino 的 `main.c`/`setup()` 结构；
- 生成物是 `<name>.yaml`（+ 可选 `secrets.yaml.example`），由 ESPHome 自己生成 C++；
- 构建/烧录由 `esphome config/compile/run` 完成；
- 16 个 batch spec 中，P1 先覆盖 8 个总线/WS2812 工程；OLED/LCD/传感器/touch
  属于 P2，WiFi/BLE/相机属于 P3。

## Decision

1. **采用纯 YAML 生成（A 方案）**，不生成自定义 C++ 组件；复杂信息后续用
   `lambda`/`external_components` 作为例外。
2. 新增 `framework=esphome`，输出 `<name>.yaml` + README；生成目录为
   `examples/generated/esphome/<name>/`（gitignored），curated 示例为
   `examples/esphome/<name>/`。
3. P1 支持：GPIO、I2C、SPI、UART、PWM、ADC、1-Wire、WS2812。
   - WS2812：`light: platform: esp32_rmt_led_strip`；
   - 基础：`esp32.board=esp32-s3-devkitc-1`，`framework.type=esp-idf`，
     `logger.level=INFO`。
4. 器件生成器通过 `EsphomeFragment`（YAML 片段）接入；P1 仅 WS2812；
   其他器件在 `framework=esphome` 下抛 `UnsupportedCapabilityError`。
5. 状态词：`生成成功`、`YAML 有效`（`esphome config`）、`编译通过`
   （`esphome compile`）、`烧录成功`/`运行通过`（硬件证据）。
6. CLI 的 `build/flash/monitor` 接入 `esphome` 属于 P4；P1 使用
   `esphome config/compile` 手工验证。
7. 板级/PSRAM/相机等特殊配置不在 P1 承诺；P3 单独验证。
8. 版本必须 pin：ESPHome 的组件 schema 会变化，升级前跑 `esphome config`。

## Consequences

- 同一 spec 现在可生成 `esphome/<name>.yaml`，与 IDF/Arduino/MicroPython 并存。
- P1 只覆盖 8 个 batch spec；其余 8 个（7 个 device spec + touch）留给 P2。
- ESPHome 的隐藏 C++ 生成/PlatformIO 下载会增加首次编译时间；需要网络缓存。
- `secrets.yaml` 不入库；示例只提交 `.example`。
- 相机/Webcam 在 ESPHome 中可行，但需要 PSRAM、板级和 `esp32_camera` 配置，
  留到 P3。

## Alternatives

- 生成 C++ 自定义组件：维护成本高，失去 ESPHome 的组件生态。
- 只做 recipe/示例：无法复用 spec，无法批量覆盖。
- 立即覆盖所有 16 个 spec：P2 的显示/传感器需要额外组件映射，风险大。

## Evidence

- 新增：`codegen/esphome.py`、`EsphomeFragment`、`Ws2812Generator.esphome()`、
  `FRAMEWORKS` 增加 `esphome`、CLI `generate --framework esphome`。
- 测试：`tests/test_codegen_esphome.py` 覆盖 8 个 P1 spec、WS2812、unsupported 器件。
- ESPHome 2026.11.1（Docker `esphome/esphome`）：
  - 8/8 `esphome config`：`Configuration is valid!`
  - 8/8 `esphome compile`：`Successfully compiled program`（ESP-IDF 5.5.6）
  - 产物：`examples/generated/esphome/<name>/.esphome/build/.../firmware.bin`
  - 未烧录（P1 只做生成 + YAML/编译验证；板子仍运行 MicroPython）。
- P2 的 7 个 device spec + touch（共 8 个）尚未接入 ESPHome。
