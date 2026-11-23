# ADR-0006: MicroPython 作为第三框架（P1：总线/GPIO/WS2812）

- Status: Accepted (P1)
- Date: 2026-11-22
- Related: `src/esp32_agent/codegen/micropython.py`、`docs/esp32-agent-codegen-rules.md`、`docs/esp32-agent-capability-matrix.md`

## Context

需要让同一份 spec 也能生成 MicroPython 工程。MicroPython 不是编译型框架，
不能复用 C 的 `setup/loop` 语义，也不能依赖 IDF/Arduino 的构建链。

可行性上：

- GPIO / I2C / SPI / UART / PWM / ADC / 1-Wire / WS2812：可用 `machine`/`neopixel`
  等内置模块，适合纯 Python 工程；
- OLED/LCD/传感器：需要纯 Python 驱动，属于 Phase 2；
- WiFi/BLE：`network`/`bluetooth` 可用，属于 Phase 3；
- 摄像头/Webcam：标准 MicroPython 无 `esp32-camera` 绑定，属于 Phase 4
  自定义固件或明确不支持；
- 固件变体：ESP32-S3 16 MB flash + 8 MB OPI PSRAM 使用
  `ESP32_GENERIC_S3-SPIRAM_OCT`；
- 运行/烧录：`esptool` 写固件 + `mpremote` 拷文件/REPL，不是 `idf.py`/Arduino CLI。

## Decision

1. **采用纯 Python 工程方案（A）**：生成 `main.py` + `README.md`，
   用官方 MicroPython 固件运行；不生成冻结模块/自定义固件作为 P1 路径。
2. P1 支持范围：GPIO、I2C、SPI、UART、PWM、ADC、1-Wire、WS2812。
   其他器件在 `framework=micropython` 下返回 `UnsupportedCapabilityError`，
   不使用 `--allow-unsupported` 静默降级。
3. 同一 spec 通过 `esp32-agent generate --framework micropython` 生成；
   输出到 `examples/generated/micropython/<name>`（gitignored），
   人工示例放 `examples/micropython/<name>`（后续）。
4. 状态词：
   - `生成成功` / `语法通过`（`py_compile`/`mpy-cross`）；
   - `固件烧录成功` / `文件复制成功` / `运行通过`（串口/REPL 证据）；
   - 不用 `编译通过` 描述 MicroPython；无真机证据不写 `已验证`。
5. P1 先只支持 `esp32-agent generate`；`build/flash/monitor` 的 MicroPython
   集成放到后续阶段，当前用 `esptool`/`mpremote` 手工验证。
6. 摄像头/Webcam 暂不承诺纯 Python 版本；保留 ESP-IDF/Arduino 实现，
   后续再决定是否投入自定义固件（Phase 4）。

## Consequences

- 同一 spec 现在可生成三种框架；MicroPython 输出是 `.py` 工程，不是 C 工程。
- P1 的 8 个简单 spec 已生成并 `py_compile` 通过：
  `gpio/i2c/spi/uart/pwm/adc/onewire/ws2812`。
- 器件驱动、MicroPython 的 WiFi/BLE 示例、CLI flash/monitor 仍需后续阶段。
- 相机/Webcam 在 MicroPython 下仍为 `未验证/不支持`，不会因“生成成功”被误报。
- 固件烧录会覆盖 Arduino/IDF 固件；文档需明确这是破坏性操作。

## Alternatives

- **B. 冻结模块/自定义固件**：适合相机/性能敏感场景，但构建链重；P1 不做。
- **C. 仅配方示例**：不实现发射器；无法批量复用 spec；只作为相机兜底。
- 直接把 C 代码逐行翻译：不可行，MicroPython 运行时/驱动模型不同。

## Evidence

- 新增：`codegen/micropython.py`、`Ws2812Generator.micropython()`、
  `FRAMEWORKS` 增加 `micropython`、CLI `generate --framework micropython`。
- 测试：`tests/test_codegen_micropython.py` 覆盖 GPIO/I2C/SPI/UART/PWM/ADC/
  1-Wire/WS2812 与 unsupported 器件；`pytest` 全部通过。
- 生成：`examples/generated/micropython/{gpio,i2c,spi,uart,pwm,adc,onewire,ws2812}_demo/main.py`
  均通过 `python -m py_compile`。
- 固件：`ESP32_GENERIC_S3-SPIRAM_OCT-20260824-v1.29.0.bin`（1,786,704 bytes）；
  `esptool` 5.4.0、`mpremote` 1.29.0。
- **硬件验证（2026-11-22，COM5）**：
  - 固件写入 0x0，115200 波特率，`Hash of data verified`；
  - 板端：`MicroPython v1.29.0` / `Generic ESP32S3 module with Octal-SPIRAM`；
  - 8/8 工程复制到 `:main.py` 并运行通过：
    - gpio: `Starting` + `GPIO outputs/inputs configured`
    - i2c: `I2C SDA=8 SCL=9 scan=[]`
    - spi: `SPI MOSI=11 MISO=13 SCLK=12 CS=10`
    - uart: `UART TX=17 RX=18 baud=115200`
    - pwm: `PWM GPIO6 freq=1000 duty=50%`
    - adc: `ADC GPIO1 value=13235`
    - onewire: `1-Wire bus on GPIO7`（仅总线 scaffold）
    - ws2812: `WS2812 RGB(0,255,0)` + `LED=on`（串口；LED 目视待确认）
  - 首次 460800 写入未完成导致 `invalid header`，改用 115200 后成功；
    板子最后运行的是 `ws2812_demo/main.py`。
