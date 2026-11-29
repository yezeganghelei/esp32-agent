# ESP32-Agent 能力矩阵

> 版本：v1.0  
> 最后更新：2026-11-22  
> 维护规则：**以后新增模块、平台、功能或验证结果，直接更新本文件的对应表格，并更新“最后更新”日期。**
>
> 验证标记：
>
> - `U`：单元测试覆盖
> - `CA`：Arduino 编译通过
> - `CI`：ESP-IDF 编译通过
> - `H`：真机运行通过
> - `V`：目视/人工确认
> - `-`：未验证

---

## 一、模块与平台支持矩阵

### 1.1 原始协议（codegen）

| 协议 | Arduino | ESP-IDF | 验证 | 备注 |
|------|:-------:|:-------:|:----:|------|
| GPIO 输出 | 支持 | 支持 | U | `pinMode/digitalWrite` / `gpio_config` |
| GPIO 输入 | 支持 | 支持 | U | 支持上拉/下拉配置 |
| I2C | 支持 | 支持 | U | Arduino `Wire`；IDF legacy `i2c` |
| SPI | 支持 | 支持 | U | Arduino `SPI`；IDF `spi_master` |
| UART | 支持 | 支持 | U | Arduino `Serial1`；IDF `uart` |
| PWM | 支持 | 支持 | U | Arduino `ledcAttach`；IDF `ledc` |
| ADC | 支持 | 支持 | U | Arduino `analogRead`；IDF `adc_oneshot` |
| 1-Wire | 支持 | 支持（GPIO 开漏） | U | Arduino `OneWire`；IDF 需协议组件 |

> 原始协议目前以单元测试/生成测试为主，未对每种组合逐一做真机验证。

### 1.2 设备模块（codegen）

| 设备 | kind / 别名 | Arduino | ESP-IDF | 依赖 | 验证 | 备注 |
|------|-------------|:-------:|:-------:|------|:----:|------|
| WS2812 / NeoPixel | `ws2812` / `neopixel` | 完整 | 完整 | Arduino 自带 `neopixelWrite`；IDF `espressif/led_strip` | **CA + CI + H + V** | GPIO48 橙色已在真机验证 |
| SSD1306 / SH1106 | `ssd1306` / `sh1106` | 完整初始化 | 完整初始化 | Arduino Adafruit_SSD1306；IDF `esp_lcd_panel_ssd1306` | **CA + CI** | 未接真实 OLED |
| ST7789 / ILI9341 | `st7789` / `ili9341` | 完整初始化 | 完整初始化 | Arduino Adafruit_ST7789；IDF `esp_lcd_panel_st7789` | **CA + CI** | 未接真实 TFT |
| BME280 / BMP280 | `bme280` / `bmp280` | 初始化 + 读数 | 初始化 + 读数 | Arduino Adafruit_BME280；IDF `espressif/bme280` + `i2c_bus` | **CA + CI** | 未接真实传感器 |
| MPU6050 | `mpu6050` | 初始化 + 读数 | 初始化 + 读数 | Arduino Adafruit_MPU6050；IDF 原生 I2C | **CA + CI** | 未接真实 IMU |
| BLE GATT Server | `ble_gatt` / `ble` / `ble_server` | 完整 | 完整 | Arduino `BLEDevice`；IDF NimBLE（`bt` + `nvs_flash`） | **CA + CI + H + V** | 设备名、16-bit Service/Characteristic 可配；S3 已广播验证 |

### 1.3 平台与工具链

| 平台/工具 | 版本 | 用途 | 状态 | 备注 |
|-----------|------|------|:----:|------|
| ESP32-S3（硬件） | QFN56 v0.1，16MB Flash，8MB Octal PSRAM | 真机验证 | **已使用** | 唯一做过真机验证的芯片/板卡 |
| ESP32 系列 facts | 9 颗：esp32 / s2 / s3 / c2 / c3 / c5 / c6 / h2 / p4 | 引脚/容量/外设事实 | 支持 | 仅 S3 做硬件验证 |
| `esp32s3-devkitc-1` board profile | 1 个 | board 保留引脚提示 | 支持 | 其他板卡未建 profile |
| Arduino-ESP32 core | 3.3.10 | Arduino 编译/上传 | **CA 已验证** | 已安装 |
| Arduino CLI | 1.5.1 | 编译、上传、库管理 | **已验证** | `C:\Program Files\Arduino CLI\arduino-cli.EXE` |
| ESP-IDF | v5.3.6（Docker `espressif/idf:release-v5.3`） | IDF 编译 | **CI 已验证** | 本机无独立 IDF |
| Docker | 29.9.2 | IDF 编译环境 | **已验证** | 镜像约 12.7GB |
| PlatformIO | 未安装 | 生成 `platformio.ini`；`build` 封装 | 代码支持，未验证 | 未安装 `pio/platformio` |
| esptool | 5.4.0 | 探测、烧录、flash_id | **已验证** | 原生 USB-Serial/JTAG |
| pyserial | 已安装 | 串口监视/健康检查 | **已验证** | `device info`/monitor |
| Python | 3.14.5 | 工具运行 | **已验证** | 项目要求 3.9+ |
| 本地知识库 | 17 篇 | 案例/协议/器件/证据/模板 | **已验证** | `knowledge search --source local` |
| esp-rag | 外部服务 | 知识检索适配器 | **已验证** | 在线 `--source rag` / `auto` |

### 1.4 芯片覆盖

| 芯片 | 引脚 facts | 校验 | Codegen | 编译验证 | 硬件验证 |
|------|:----------:|:----:|:-------:|:--------:|:--------:|
| ESP32 | 支持 | 支持 | 支持 | 未逐一验证 | 无 |
| ESP32-S2 | 支持 | 支持 | 支持 | 未逐一验证 | 无 |
| ESP32-S3 | 支持 | 支持 | 支持 | **CA + CI** | **有（DevKitC-1）** |
| ESP32-C2 | 支持 | 支持 | 支持 | 未逐一验证 | 无 |
| ESP32-C3 | 支持 | 支持 | 支持 | 未逐一验证 | 无 |
| ESP32-C5 | 支持 | 支持 | 支持 | 未逐一验证 | 无 |
| ESP32-C6 | 支持 | 支持 | 支持 | 未逐一验证 | 无 |
| ESP32-H2 | 支持 | 支持 | 支持 | 未逐一验证 | 无 |
| ESP32-P4 | 支持 | 支持 | 支持 | 未逐一验证 | 无 |

### 1.5 示例工程

| 示例 | 框架 | 验证 |
|------|------|------|
| `examples/esp-idf/meminfo` | ESP-IDF | 编译 + 真机运行 |
| `examples/esp-idf/ws2812-orange` | ESP-IDF | 编译 + 真机运行 |
| `examples/esp-idf/ble-gatt` | ESP-IDF NimBLE | 编译 + 真机广播 |
| `examples/arduino/ws2812-orange` | Arduino | 编译 + 烧录 + 串口 + LED 目视通过 |
| `examples/arduino/ble-gatt` | Arduino Bluedroid | 编译 + 烧录 + 扫描/连接/读写 |
| `examples/arduino/chipinfo` | Arduino | 编译 + 烧录 + 串口通过 |
| `examples/arduino/meminfo` | Arduino | 编译 + 烧录 + 串口通过 |
| `examples/arduino/partition-table` | Arduino | 编译 + 烧录 + 串口通过 |
| `examples/arduino/wifi-softap` | Arduino | 编译 + 烧录 + AP/HTTP 启动 |
| `examples/arduino/camera-bringup` | Arduino | 编译/烧录；摄像头硬件未响应 |
| `examples/arduino/webcamera` | Arduino | 编译/烧录；AP/HTTP 通过；摄像头未响应 |
| `examples/specs/ble-gatt-s3.json` | Codegen spec | 生成 Arduino/IDF BLE 工程 |

> BLE 已接入 `codegen`（`ble_gatt`）；`examples/esp-idf/ble-gatt` 保留为手写参考示例。
>
> 摄像头相关：2026-11-22 当前板上 SCCB 无响应，Arduino 与 ESP-IDF 原版均返回
> `ESP_ERR_NOT_SUPPORTED`；需检查摄像头 FPC/供电后再验收。
>
> 待人工确认项见 `docs/adr/0005-arduino-counterparts-and-manual-confirmation.md`。

### 1.6 MicroPython（P1）

| 能力 | 状态 |
|---|---|
| GPIO / I2C / SPI / UART / PWM / ADC / 1-Wire / WS2812 | 生成器已实现；8/8 已部署并串口运行通过（COM5，MicroPython v1.29.0） |
| SSD1306 / SH1106 / ST7789 / ILI9341 | 生成器 + 纯 Python 驱动；无屏，OLED 优雅失败、SPI 显示 `init OK`；功能 `未验证` |
| BME280 / BMP280 / MPU6050 | 生成器 + 驱动；无传感器，`init failed`（优雅失败）；功能 `未验证` |
| Touch | `machine.TouchPad`；CH4/5/6 raw 已真机读取；触摸动作 `未验证` |
| WiFi SoftAP | curated 示例；AP + HTTP `200` 已真机验证 |
| BLE GATT | curated 示例；扫描/连接/读/写已真机验证 |
| Camera / Webcam | 标准 MicroPython 不支持；保留 IDF/Arduino |
| CLI build/flash/monitor | Phase 5；当前用 `esptool` + `mpremote` |

详见 `docs/adr/0006-micropython-generation.md`。

### 1.7 ESPHome（P1）

| 能力 | 状态 |
|---|---|
| GPIO / I2C / SPI / UART / PWM / ADC / 1-Wire / WS2812 | YAML 生成器；8/8 `esphome config` 有效，8/8 `esphome compile` 通过（ESPHome 2026.11.1） |
| OLED / LCD / BME280 / BMP280 / MPU6050 / Touch | P2 待接入 |
| WiFi SoftAP / BLE GATT / Camera / Webcam | P3 待接入 |
| CLI build/flash/monitor | P4；当前用 `esphome config/compile/run` |

详见 `docs/adr/0007-esphome-generation.md`。

---

## 二、Skill 类型支持矩阵

### 2.1 五类 Skill

| 类型 | 数量 | 运行时形态 | 示例 | 可执行性 |
|------|-----:|------------|------|----------|
| A. 确定性检查 `check` | 73 | `validate` / hard gate | pin、flash、partition、power、stack、sdkconfig | 部分接入校验 |
| B. 故障 playbook `playbook` | 96 | `hints` + 日志分类 | build-fix、flash-failures、boot-mode、serial health | 42 条 hints |
| C. 设计/选型建议 `advisory` | 434 | `explain` + RAG | 选型、天线、电池、OTA 策略 | 只读检索 |
| D. 工程流程 `workflow` | 76 | `explain` + 模板 | bring-up、release、test-plan、PR | 只读检索 |
| E. 纯参考 `reference` | 58 | `explain` + RAG | pinout、specs、errata、器件档案 | 只读检索 |
| **合计** | **737** | — | — | — |

### 2.2 Skill 来源

| 来源 | 数量 | 说明 |
|------|-----:|------|
| `esp32-agent-skills` | 665 个技能 | 广域决策文档（含 4 个 ESPHome + 1 个 HC-SR501 PIR skill） |
| `esp32-claude-workbench` | 11 个技能 | build/crash/log/pin 等 playbook |
| `ESP32-AI-Agent-Skill` | 1 个技能 + 57 篇参考 | 单技能 + 参考文档 |
| `esp32-agent` 自研 | 3 个 skill | 串口枚举、构建环境、串口健康 |

### 2.3 自研 Skill

| Skill | 触发 | 配套命令 |
|-------|------|----------|
| `esp32-no-serial-port-enumeration-triage` | 完全无 COM、幽灵端口、BOOT+RST | `device detect` |
| `esp32-local-build-environment-readiness` | 首次编译、换机器、换 target | `doctor --build` |
| `esp32-serial-port-health-check` | 检查当前串口、下载模式、端口占用 | `device info`、`doctor --serial` |

### 2.4 提示（hints）

| 类别 | 数量 | 示例 |
|------|-----:|------|
| 端口/枚举 | 5 | `FLASH_NO_PRESENT_PORT`、`PORT_NOT_ENUMERATED`、`PORT_GHOST`、`PORT_BUSY`、`PORT_MULTIPLE` |
| 工具链/构建环境 | 15 | `TOOL_NO_IDF`、`TOOL_NO_PIO`、`TOOL_NO_DOCKER`、`BUILD_ENV_*` |
| 烧录/启动 | 8 | `FLASH_FAILED_CONNECT`、`FLASH_WRONG_BOOT_MODE`、`BOOT_DOWNLOAD_MODE` |
| 编译 | 5 | `BUILD_MISSING_HEADER`、`BUILD_UNDEFINED_REF`、`BUILD_REGION_OVERFLOW` |
| 引脚/串口 | 4 | `SPEC_PIN_REDLINE`、`CONSOLE_NO_LOG` |
| **合计** | **42** | — |

---

## 三、功能列表

### 3.1 芯片与事实

| 功能 | 入口 | 状态 | 验证 |
|------|------|:----:|:----:|
| 列出支持的芯片 | `esp32-agent chips` | 已完成 | U |
| 查看芯片事实 | `esp32-agent chip <target> [--json]` | 已完成 | U |
| 9 芯片 facts | `facts/chips/*.json` | 已完成 | U |
| board profile | `facts/boards/*.json` | 1 个（S3 DevKitC-1） | U |

### 3.2 规划与校验

| 功能 | 入口 | 状态 | 验证 |
|------|------|:----:|:----:|
| 自然语言启发式规划 | `esp32-agent plan "<text>"` | 已完成 | U |
| 引脚/电气校验 | `esp32-agent validate spec.json [--json]` | 已完成 | U |
| Flash/input-only/strapping/PSRAM/USB/UART0/ADC2 | `validate` | 已完成 | U |
| 重复分配/上拉/电流预算 | `validate` | 已完成 | U |
| board 保留引脚提示 | `validate` | 已完成 | U |
| 不支持协议检测 | `generate` / `validate` | 已完成 | U |

### 3.3 代码生成

| 功能 | 入口 | 状态 | 验证 |
|------|------|:----:|:----:|
| 原始协议生成 | `generate spec.json -o out` | 已完成 | U |
| WS2812 生成 | `generate`（`protocol_bus=ws2812`） | 已完成 | CA + CI + H |
| SSD1306/ST7789 生成 | `generate`（`devices[]`） | 已完成 | CA + CI |
| BME280/MPU6050 生成 | `generate`（`devices[]`） | 已完成 | CA + CI |
| Arduino / ESP-IDF 双框架 | `generate --framework` | 已完成 | CA + CI |
| 未知协议拒绝 | `generate` | 已完成 | U |
| 未知协议脚手架 | `generate --allow-unsupported` | 已完成 | U |
| 设备 fragment 合并 | `codegen/fragment.py` | 已完成 | U |
| 依赖写入 | `platformio.ini` / `idf_component.yml` | 已完成 | CA + CI |
| IDF `REQUIRES driver esp_lcd` | `main/CMakeLists.txt` | 已完成 | CI |

### 3.4 编译与构建

| 功能 | 入口 | 状态 | 验证 |
|------|------|:----:|:----:|
| 本机 PlatformIO 编译 | `build --framework arduino` | 代码支持 | 未验证（未安装 pio） |
| 本机 ESP-IDF 编译 | `build --framework espidf` | 代码支持 | 未验证（无本机 IDF） |
| Docker ESP-IDF 编译 | `build --framework espidf --docker` | 已完成 | **CI** |
| Docker 镜像/超时配置 | `--image` / `--timeout` | 已完成 | CI |
| 工具检测 | `esp32-agent tools` | 已完成 | U |
| Arduino CLI 编译 | 外部 `arduino-cli compile` | 已完成 | **CA** |
| 构建环境预检 | `doctor --build` | 已完成 | U |

### 3.5 设备、烧录与监视

| 功能 | 入口 | 状态 | 验证 |
|------|------|:----:|:----:|
| 串口枚举 | `device detect` | 已完成 | **H** |
| 芯片探测 | `device detect --probe` | 已完成 | **H** |
| 串口健康检查 | `device info [--probe]` | 已完成 | **H** |
| boot mode 识别 | `device info` / `doctor --serial` | 已完成 | **H** |
| PlatformIO 上传 | `flash --framework arduino` | 代码支持 | 未验证（未安装 pio） |
| ESP-IDF 烧录（idf.py） | `flash --framework espidf` | 代码支持 | 未验证（无本机 IDF） |
| esptool 烧录回退 | `flash --framework espidf` | 已完成 | **H** |
| Arduino CLI 上传 | 外部 `arduino-cli compile --upload` | 已完成 | **H** |
| 烧录确认/预演 | `--yes` / `--dry-run` | 已完成 | U + H |
| 串口监视 | `monitor --port COMx` | 已完成 | **H** |
| pio/idf monitor 回退 | `monitor --framework` | 代码支持 | 未验证（未安装） |

### 3.6 诊断与排障

| 功能 | 入口 | 状态 | 验证 |
|------|------|:----:|:----:|
| 端口/残留 COM 诊断 | `doctor` | 已完成 | **H** |
| 工具链诊断 | `doctor` | 已完成 | **H** |
| 构建环境诊断 | `doctor --build` | 已完成 | U |
| 串口诊断 | `doctor --serial` | 已完成 | **H** |
| 日志分类 | `troubleshoot --log/--text --stage` | 已完成 | U |
| 失败自动提示 | build/flash/monitor 失败 | 已完成 | H |
| 提示解释 | `explain <code-or-skill>` | 已完成 | U |
| 端口占用提示 | `device info` / hints | 已完成 | **H** |
| 下载模式提示 | `device info` / `BOOT_DOWNLOAD_MODE` | 已完成 | **H** |

### 3.7 Skill 与知识

| 功能 | 入口 | 状态 | 验证 |
|------|------|:----:|:----:|
| 技能列表 | `skills list` | 已完成 | U |
| 技能搜索 | `skills search` | 已完成 | U |
| 技能详情 | `skills show <id> [--full]` | 已完成 | U |
| 技能索引 | `skills/data/registry.json` | 731 条 | U |
| 自研 skill | 3 个 | 已完成 | U |
| 本地知识索引 | `knowledge/data/registry.json` | 17 篇 | U |
| 本地检索 | `knowledge search --source local` | 已完成 | U |
| 自动回退 | `knowledge search --source auto` | 已完成 | U |
| RAG 检索 | `knowledge search --source rag` | 已完成 | 在线测试 |
| RAG 导出脚本 | `scripts/export_to_rag.py` | 已实现，未执行 | - |
| 知识验证脚本 | `scripts/verify_knowledge.py` | 已完成 | 18/18 查询通过 |

### 3.8 测试与证据

| 功能 | 入口 | 状态 | 验证 |
|------|------|:----:|:----:|
| 单元测试 | `pytest` | 125 passed | U |
| 生成代码编译测试 | Arduino CLI / Docker | WS2812/显示/传感器/BLE 已覆盖 | CA + CI |
| 真机运行 | 手动 | WS2812 + BLE 广播已验证 | H + V |
| HIL 自动化 | 未实现 | 未开始 | - |
| 真机回归 | 未实现 | 未开始 | - |
| Evidence Store | 未实现 | 未开始 | - |
| MCP 服务 | 未实现 | 未开始 | - |

### 3.9 安全与权限

| 功能 | 状态 | 说明 |
|------|:----:|------|
| 烧录需 `--yes` | 已完成 | 无 `--yes` 拒绝执行 |
| `--dry-run` | 已完成 | 只打印命令 |
| 未知协议不生成错误代码 | 已完成 | 默认拒绝/脚手架 |
| 不自动擦除/eFuse | 已完成 | 只提示，不执行 |
| 端口独占提示 | 已完成 | probe/monitor 冲突提示 |

---

## 四、当前不支持 / 未验证

| 项目 | 状态 | 说明 |
|------|:----:|------|
| CAN / TWAI | 未支持 | 仅有参考文档 |
| DAC | 未支持 | 仅有参考文档 |
| Touch | 未支持 | 仅有参考文档 |
| 深睡 / RTC / ULP | 未支持 | 仅有参考文档 |
| LVGL 代码生成 | 未支持 | 仅有参考文档 |
| 摄像头 / 音频 | 未支持 | 仅有参考文档 |
| SD / LittleFS 代码生成 | 未支持 | 仅有参考文档 |
| PlatformIO 本机编译 | 代码支持，未验证 | 未安装 pio |
| 本机 ESP-IDF 编译 | 代码支持，未验证 | 无本机 IDF |
| P2 硬件验证 | 未验证 | 未连接 OLED/TFT/传感器 |
| 多 I2C 设备 | 有限 | BME280 i2c_bus 与 MPU6050 legacy I2C 可能冲突 |
| IDF 显示文本/位图 | 未生成 | 只初始化/打开面板 |
| HIL / 回归 / MCP | 未实现 | 后续阶段 |

---

## 五、更新记录

| 日期 | 变更 |
|------|------|
| 2026-11-21 | 初版：模块/平台、Skill 类型、功能列表、验证状态 |
| 2026-11-21 | 知识库整合：17 篇本地知识、local/auto/rag 检索、RAG 导出脚本；测试 102 |
| 2026-11-22 | 新增 ESP-IDF NimBLE GATT 示例 `examples/esp-idf/ble-gatt`（ESP32-S3-BLE，手机可搜索/连接） |
| 2026-11-22 | BLE GATT 接入 codegen（Arduino + IDF，`ble_gatt`）；测试 125；S3 真机广播验证 |
| 2026-11-22 | 新增《执行报告规范》`docs/esp32-agent-execution-report-spec.md` |
