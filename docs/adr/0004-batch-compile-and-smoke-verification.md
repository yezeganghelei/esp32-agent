# ADR-0004: 批量生成工程采用「编译 + 烧录/串口冒烟」作为最低验证

- Status: Accepted
- Date: 2026-11-22
- Related: `docs/device-acceptance-gate.md`、`docs/hardware-verification-checklist.md`、`examples/specs/`、提交 `231ff1c`

## Context

批量生成的 16 个示例工程（`examples/generated/<framework>/<name>`）需要可重复的验证结论，但：

1. **编译通过不等于能运行**：本轮实测发现 OLED 配置字段错误、传感器缺失时
   `ESP_ERROR_CHECK` abort、ADC 缺 `esp_adc` 依赖等问题，编译阶段都不报错。
2. **并非每个示例都有对应外设**：测试时只有一块摄像头板（ESP32-S3 16MB、
   CH343、COM5），没有 BME280/BMP280/MPU6050/OLED/LCD/WS2812 等实物。
3. **实测板与目标板不同**：batch spec 是 `esp32s3-devkitc-1`，实测板是摄像头板，
   引脚与外设重叠，不能据此宣称 DevKitC-1 的外设功能已验证。
4. 需要区分「代码能启动」「缺器件时失败可控」「器件功能已验证」三种不同结论。

## Decision

1. 批量生成工程的最低验证门为：
   - 静态校验：`esp32-agent validate` 全部 `VALID`、0 errors、0 warnings；
   - 编译：目标芯片/框架编译通过；
   - 烧录：实际烧录成功；
   - 串口冒烟：能启动并输出预期日志，不出现 boot loop。
2. 结果按以下状态词记录，禁止混用：
   - `编译通过`、`烧录成功`、`启动正常`：只证明构建/启动链路；
   - `失败模式已验证`：缺器件时打印明确错误、无 abort/boot loop；
   - `已验证`：仅在真实外设上取得功能证据（G3）后使用；
   - `未验证`：无外设/无功能证据。
3. 缺器件路径必须**优雅失败**：打印 `not found/init failed` 并返回，
   用 `s_*_ready` 标志跳过后续读取；不得用 `ESP_ERROR_CHECK` 包住
   “器件可能不存在”的初始化。
4. 批量验证必须记录：端口、实测板型号、日志关键行、失败原因；
   摄像头板上的冒烟结果不得替代目标板/外设的硬件验收。
5. 批量 spec 入库到 `examples/specs/`；生成的工程放在
   `examples/generated/<framework>/<name>/`（gitignored）；构建/串口抓取脚本为临时，不入库。

## Consequences

- 批量验证能在早期捕获依赖/配置/初始化崩溃，本轮即发现并修复：
  - ADC 工程缺 `esp_adc` REQUIRES；
  - SSD1306/SH1106 legacy `esp_lcd_new_panel_io_i2c` 不应设置 `.scl_speed_hz`；
  - BME280/BMP280/MPU6050 缺器件时不应 `ESP_ERROR_CHECK` abort。
- 缺器件工程现在能稳定打印失败原因，不再重启循环；便于现场排查。
- 仍需为每个器件准备真实外设并完成 G3；当前结论中多数器件功能仍为 `未验证`。
- 串口抓取会出现 `reboots=2`（烧录复位 + 抓取复位），需结合 `abort/fatal` 计数判断，
  不能简单把 2 次启动误判为 boot loop。

## Alternatives

- **仅编译**：最快，但漏掉本轮 3 类运行时问题。
- **每个示例都做完整外设验收**：证据最强，但依赖全部硬件，成本高。
- **QEMU 冒烟**：可覆盖部分启动路径，但无法替代真实 I2C/SPI/显示/传感器验证。

## Evidence

- 静态校验：16/16 `VALID (ESP32-S3)`，0 errors / 0 warnings。
- 编译：16/16 `编译通过`（Docker `espressif/idf:release-v5.3`）。
- 烧录：16/16 `烧录成功`；端口由 COM6 重枚举为 **COM5**。
- 冒烟结果：
  - 11 个工程启动正常（gpio/i2c/spi/uart/pwm/adc/onewire/ws2812/st7789/ili9341/touch）；
  - 5 个缺器件工程失败可控：BME280/BMP280/MPU6050/SSD1306/SH1106，
    均打印 `init failed/not found`，`fatal=0`；
  - touch 仅取得 raw 证据：`CH4=1842938`、`CH5=3407223`、`CH6=4194261`；
  - ws2812 仅串口启动证据，RGB 未目视确认。
- 实测板：摄像头板 ESP32-S3 16MB（CH343，COM5），非 `esp32s3-devkitc-1`。
- 修复提交：`231ff1c Add dedicated display/sensor generators and harden I2C failure paths`。
